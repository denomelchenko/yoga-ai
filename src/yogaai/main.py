import time
import tkinter as tk
import traceback
from tkinter import filedialog, messagebox, ttk

import cv2
from PIL import Image, ImageTk

from yogaai.camera import CameraSource, validate_video_path
from yogaai.database import Database
from yogaai.history_window import HistoryWindow
from yogaai.pose_engine import PoseEngine
from yogaai.theme import (
    ACCENT,
    BG,
    BORDER,
    CARD,
    FONT_H,
    FONT_N,
    FONT_S,
    FONT_TITLE,
    GREEN,
    MUTED,
    RED,
    SURFACE,
    TEXT,
    score_color,
)
from yogaai.voice import VoiceCoach
from yogaai.yoga_poses import YOGA_POSES, short_name

FRAME_DELAY_MS = 30
MIN_SESSION_S = 3
CAMERA_COUNT = 3

IDLE_TIP = "Wybierz pozę i zacznij trening"


class YogaApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("YogaAI - cyfrowy trener")
        self.root.configure(bg=BG)
        self.root.geometry("1200x720")
        self.root.minsize(1000, 700)

        self.db = Database()
        self.engine = PoseEngine()
        self.voice = VoiceCoach()
        self.camera = CameraSource()

        self.training_active = False
        self.session_start = 0.0
        self.session_scores: list[int] = []
        self.active_pose = None
        self._camera_id = 0
        self._video_path = None
        self._last_tip = None
        self._photo_ref = None  # Tk drops the image if nothing holds a reference
        self._angle_rows = {}

        self._build_ui()
        self._start_camera()

        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self._update_camera()

    def _build_ui(self):
        header = tk.Frame(self.root, bg=BG, pady=8)
        header.pack(fill=tk.X, padx=16)
        tk.Label(header, text="YogaAI", font=FONT_TITLE,
                 bg=BG, fg=ACCENT).pack(side=tk.LEFT)
        tk.Label(header, text="Cyfrowy trener pozy", font=FONT_N,
                 bg=BG, fg=MUTED).pack(side=tk.LEFT, padx=10)

        body = tk.Frame(self.root, bg=BG)
        body.pack(fill=tk.BOTH, expand=True, padx=16, pady=(0, 12))

        # packed first so the side panel keeps its width when the window shrinks
        panel = tk.Frame(body, bg=SURFACE, width=310)
        panel.pack(side=tk.RIGHT, fill=tk.Y)
        panel.pack_propagate(False)
        self._build_side_panel(panel)

        left = tk.Frame(body, bg=BG, width=550, height=400)
        left.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        left.pack_propagate(False)

        score_bar = tk.Frame(left, bg=BG, pady=6)
        score_bar.pack(fill=tk.X, padx=(0, 12))
        tk.Label(score_bar, text="Wynik:", font=FONT_N, bg=BG, fg=MUTED).pack(side=tk.LEFT)
        self.score_var = tk.StringVar(value="-")
        self.score_lbl = tk.Label(score_bar, textvariable=self.score_var,
                                  font=FONT_TITLE, bg=BG, fg=ACCENT)
        self.score_lbl.pack(side=tk.LEFT, padx=8)
        self.tip_lbl = tk.Label(score_bar, text=IDLE_TIP, font=FONT_N, bg=BG, fg=TEXT,
                                wraplength=400, justify=tk.LEFT)
        self.tip_lbl.pack(side=tk.LEFT, padx=12)

        self.camera_label = tk.Label(left, bg="#000000", fg=MUTED, font=FONT_N)
        self.camera_label.pack(fill=tk.BOTH, expand=True, padx=(0, 12))

    def _build_side_panel(self, parent):
        # packed first: Tk shrinks whatever was packed last when space runs out
        footer = tk.Frame(parent, bg=SURFACE)
        footer.pack(side=tk.BOTTOM, fill=tk.X, padx=14, pady=(0, 10))
        footer.columnconfigure((0, 1), weight=1, uniform="footer")
        self.voice_btn = self._button(footer, "Głos: włączony", self._toggle_voice,
                                      bg=GREEN, fg="#000")
        footer_buttons = (
            self._button(footer, "Historia", self._show_history),
            self._button(footer, "Zmień kamerę", self._switch_camera),
            self._button(footer, "Wybierz wideo", self._select_video),
            self.voice_btn,
        )
        for index, button in enumerate(footer_buttons):
            button.configure(font=FONT_S)
            button.grid(row=index // 2, column=index % 2, sticky="ew", padx=2, pady=2)

        self._heading(parent, "Poza")
        pose_names = list(YOGA_POSES)
        self.pose_var = tk.StringVar(value=pose_names[0])
        self.pose_menu = ttk.Combobox(parent, textvariable=self.pose_var,
                                      values=pose_names, state="readonly",
                                      font=FONT_N, width=30)
        self.pose_menu.pack(padx=14, pady=(0, 6))
        self.pose_menu.bind("<<ComboboxSelected>>", self._on_pose_changed)

        self.desc_lbl = tk.Label(parent, font=FONT_S, bg=SURFACE, fg=MUTED,
                                 wraplength=260, justify=tk.LEFT)
        self.desc_lbl.pack(padx=14, pady=(0, 6))

        self._separator(parent)
        self._heading(parent, "Sesja")
        self.timer_lbl = tk.Label(parent, text="00:00", font=("Segoe UI", 28, "bold"),
                                  bg=SURFACE, fg=GREEN)
        self.timer_lbl.pack()
        self.hold_lbl = tk.Label(parent, font=FONT_S, bg=SURFACE, fg=MUTED)
        self.hold_lbl.pack()

        buttons = tk.Frame(parent, bg=SURFACE, pady=6)
        buttons.pack(fill=tk.X, padx=14)
        self.start_btn = self._button(buttons, "Start", self._start_session,
                                      font=FONT_H, bg=GREEN, fg="#000")
        self.start_btn.pack(fill=tk.X, pady=(0, 4))
        self.stop_btn = self._button(buttons, "Stop", self._stop_session,
                                     font=FONT_H, bg=RED, fg="#fff", state=tk.DISABLED)
        self.stop_btn.pack(fill=tk.X)

        self._separator(parent)
        self._heading(parent, "Kąty stawów")
        self.angles_frame = tk.Frame(parent, bg=SURFACE)
        self.angles_frame.pack(fill=tk.X, padx=14)

        self._on_pose_changed()

    @staticmethod
    def _heading(parent, text):
        tk.Label(parent, text=text, font=FONT_H, bg=SURFACE, fg=ACCENT,
                 pady=4).pack(fill=tk.X, padx=14)

    @staticmethod
    def _separator(parent):
        tk.Frame(parent, bg=BORDER, height=1).pack(fill=tk.X, padx=10, pady=4)

    @staticmethod
    def _button(parent, text, command, **options):
        style = {"font": FONT_N, "bg": CARD, "fg": TEXT, "relief": tk.FLAT,
                 "cursor": "hand2", "pady": 4}
        style.update(options)
        return tk.Button(parent, text=text, command=command, **style)

    def _show_placeholder(self, text):
        self._photo_ref = None
        self.camera_label.configure(image="", text=text)

    def _start_camera(self, camera_id: int = 0) -> bool:
        self._video_path = None
        self._camera_id = camera_id
        opened = self.camera.open(camera_id)
        self._show_placeholder("Łączenie z kamerą..." if opened else "Brak obrazu z kamery")
        return opened

    def _update_camera(self):
        try:
            if self.camera.is_opened():
                ok, frame = self.camera.read()
                if ok:
                    self._process_and_show(frame)
                elif self._video_path:
                    self.camera.rewind()

            if self.training_active:
                minutes, seconds = divmod(int(time.time() - self.session_start), 60)
                self.timer_lbl.configure(text=f"{minutes:02d}:{seconds:02d}")
        except Exception:
            traceback.print_exc()
        finally:
            # an exception must never stop the loop, or the preview freezes
            self.root.after(FRAME_DELAY_MS, self._update_camera)

    def _process_and_show(self, frame):
        if self.training_active and self.active_pose:
            try:
                result = self.engine.process_frame(frame)
                frame = result["frame"]
                self._update_ui_from_result(result)
            except Exception as e:
                self.tip_lbl.configure(text=f"Błąd przetwarzania: {type(e).__name__}")
                traceback.print_exc()

        height, width = frame.shape[:2]
        # winfo reports 1 until the widget has been laid out
        max_width = self.camera_label.winfo_width()
        max_height = self.camera_label.winfo_height()
        if max_width <= 1 or max_height <= 1:
            max_width, max_height = 750, 520
        scale = min(max_width / width, max_height / height, 1.0)
        size = (max(1, int(width * scale)), max(1, int(height * scale)))

        image = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        self._photo_ref = ImageTk.PhotoImage(image.resize(size, Image.LANCZOS))
        self.camera_label.configure(image=self._photo_ref, text="")

    def _update_ui_from_result(self, result: dict):
        score = result.get("score")
        tip = result.get("tip", "")

        if score is None:
            self._reset_score()
        else:
            self.score_var.set(f"{score}%")
            self.score_lbl.configure(fg=score_color(score))
            self.session_scores.append(score)
            if tip != self._last_tip:
                self.voice.say(tip)
                self._last_tip = tip

        self.tip_lbl.configure(text=tip or "Stań przed kamerą")
        self._update_angles(result.get("joint_angles", {}))

    def _reset_score(self):
        self.score_var.set("-")
        self.score_lbl.configure(fg=MUTED)

    def _update_angles(self, joints: dict):
        # rebuild only when the set of joints changes, otherwise the panel flickers
        if list(joints) != list(self._angle_rows):
            self._clear_angles()
            for joint in joints:
                row = tk.Frame(self.angles_frame, bg=SURFACE, pady=1)
                row.pack(fill=tk.X)
                tk.Label(row, text=joint, font=FONT_S, bg=SURFACE, fg=TEXT).pack(side=tk.LEFT)
                value = tk.Label(row, font=("Segoe UI", 10, "bold"), bg=SURFACE)
                value.pack(side=tk.RIGHT)
                self._angle_rows[joint] = value

        for joint, data in joints.items():
            self._angle_rows[joint].configure(
                text=f"{data['angle']}°", fg=GREEN if data["ok"] else RED)

    def _clear_angles(self):
        for row in self.angles_frame.winfo_children():
            row.destroy()
        self._angle_rows = {}

    def _on_pose_changed(self, *_):
        name = self.pose_var.get()
        pose = YOGA_POSES[name]

        details = [pose["description"]]
        if pose.get("difficulty"):
            details.append(f"\nTrudność: {pose['difficulty']}")
        if pose.get("camera_note"):
            details.append(f"Kamera: {pose['camera_note']}")

        self.desc_lbl.configure(text="\n".join(details))
        self.hold_lbl.configure(text=f"Cel: {pose['hold_seconds']} s")
        self.engine.set_pose(name)
        self.active_pose = name
        self._last_tip = None
        self.voice.clear_queue()

    def _start_session(self):
        if not self.camera.is_opened():
            messagebox.showerror("YogaAI", "Kamera nie jest dostępna!")
            return

        self.training_active = True
        self.session_start = time.time()
        self.session_scores = []
        self._last_tip = None

        # switching pose mid-session would mix scores from two poses
        self.pose_menu.configure(state=tk.DISABLED)
        self.start_btn.configure(state=tk.DISABLED)
        self.stop_btn.configure(state=tk.NORMAL)
        self.voice.say(f"Zaczynamy! {short_name(self.active_pose)}")

    def _save_session(self):
        """Store the running session. Returns (duration, average, best) or None."""
        duration = int(time.time() - self.session_start)
        if duration < MIN_SESSION_S or not self.session_scores:
            return None

        best = max(self.session_scores)
        average = int(sum(self.session_scores) / len(self.session_scores))
        notes = f"{len(self.session_scores)} klatek, najlepszy: {best}%"
        self.db.save_session(self.active_pose, duration, self.session_scores, notes=notes)
        return duration, average, best

    def _stop_session(self):
        if not self.training_active:
            return
        self.training_active = False

        saved = self._save_session()
        if saved:
            duration, average, best = saved
            self.voice.say(f"Koniec treningu! Twój wynik: {average} procent")
            messagebox.showinfo(
                "Sesja zakończona",
                f"Poza: {self.active_pose}\n"
                f"Czas: {duration // 60}m {duration % 60}s\n"
                f"Średni wynik: {average}%\n"
                f"Najlepszy wynik: {best}%\n\n"
                "Zapisano do historii.",
            )
        else:
            messagebox.showinfo(
                "YogaAI",
                "Nie zapisano: sesja była za krótka albo nie wykryto sylwetki.",
            )

        self.pose_menu.configure(state="readonly")
        self.start_btn.configure(state=tk.NORMAL)
        self.stop_btn.configure(state=tk.DISABLED)
        self.timer_lbl.configure(text="00:00")
        self._reset_score()
        self.tip_lbl.configure(text=IDLE_TIP)
        self._clear_angles()

    def _show_history(self):
        if not self.db.session_count():
            messagebox.showinfo("Historia", "Brak zapisanych sesji.\nZacznij trening!")
            return
        HistoryWindow(self.root, self.db)

    def _select_video(self):
        path = filedialog.askopenfilename(
            title="Wybierz wideo",
            filetypes=[("Pliki wideo", "*.mp4 *.avi *.mov *.mkv *.webm"),
                       ("Wszystkie pliki", "*.*")],
        )
        if not path:
            return
        if validate_video_path(path) is None:
            messagebox.showerror(
                "YogaAI",
                f"Nie można otworzyć pliku:\n{path}\n\n"
                "Plik jest uszkodzony, za duży lub nie istnieje.",
            )
            return

        self._show_placeholder("Ładowanie wideo...")
        if self.camera.open(path):
            self._video_path = path
        else:
            self._start_camera(self._camera_id)
            messagebox.showerror("YogaAI", "Nie można otworzyć pliku wideo!")

    def _switch_camera(self):
        current = self._camera_id
        was_video = self._video_path is not None
        # try every other index; the current one comes last as the way back
        for step in range(1, CAMERA_COUNT + 1):
            candidate = (current + step) % CAMERA_COUNT
            if self._start_camera(candidate):
                if candidate == current and not was_video:
                    messagebox.showinfo("Kamera", "Nie znaleziono innej kamery.")
                else:
                    messagebox.showinfo("Kamera", f"Przełączono na kamerę #{candidate}")
                return
        messagebox.showwarning("Kamera", "Brak dostępnej kamery.")

    def _toggle_voice(self):
        if self.voice.enabled:
            self.voice.disable()
            self.voice_btn.configure(text="Głos: wyłączony", bg=RED, fg="#fff")
        else:
            self.voice.enable()
            self.voice_btn.configure(text="Głos: włączony", bg=GREEN, fg="#000")

    def _on_close(self):
        if self.training_active:
            self.training_active = False
            self._save_session()
        self.voice.stop()
        self.engine.release()
        self.camera.release()
        self.db.close()
        self.root.destroy()


def main():
    root = tk.Tk()
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure("TCombobox", fieldbackground=CARD, background=CARD,
                    foreground=TEXT, arrowcolor=TEXT)
    style.map("TCombobox",
              fieldbackground=[("disabled", CARD), ("readonly", CARD)],
              foreground=[("disabled", MUTED), ("readonly", TEXT)])
    YogaApp(root)
    root.mainloop()
