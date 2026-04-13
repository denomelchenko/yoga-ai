# main.py
# Główna aplikacja YogaAI — GUI (tkinter) + kamera (OpenCV) + wszystko razem.
# Uruchom: python main.py

import tkinter as tk
from tkinter import ttk, messagebox
import cv2
from PIL import Image, ImageTk
import threading
import time
import os

import database as db
from pose_engine import PoseEngine
from voice import VoiceCoach
from yoga_poses import YOGA_POSES

# ── Kolory UI ─────────────────────────────────────────────────────────────────
BG        = "#0f1117"   # prawie czarny
SURFACE   = "#1a1d27"   # ciemny panel
CARD      = "#22263a"   # karta
ACCENT    = "#7c6af7"   # fiolet
GREEN     = "#22c55e"
RED       = "#ef4444"
YELLOW    = "#facc15"
TEXT      = "#e2e8f0"
MUTED     = "#64748b"
FONT_H    = ("Segoe UI", 14, "bold")
FONT_N    = ("Segoe UI", 11)
FONT_S    = ("Segoe UI", 9)


class YogaApp:
    """
    Główna klasa aplikacji.
    Odpowiada za:
    - budowę okna tkinter
    - pętlę kamery (wywoływaną przez root.after co 30ms)
    - komunikację między modułami
    """

    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("🧘 YogaAI — Cyfrowy Trener")
        self.root.configure(bg=BG)
        self.root.geometry("1200x720")
        self.root.minsize(1000, 650)

        # Inicjalizacja modułów
        db.init_db()
        self.engine = PoseEngine()
        self.voice = VoiceCoach()

        # Stan aplikacji
        self.cap = None                  # obiekt kamery OpenCV
        self.training_active = False     # czy sesja jest aktywna
        self.session_start = 0.0        # czas startu sesji
        self.session_scores: list[int] = []
        self.active_pose = None
        self._photo_ref = None           # referencja do PhotoImage (zapobiega GC)
        self._camera_id = 0              # indeks kamery (0 = domyślna)

        # Buduj UI
        self._build_ui()
        self._start_camera()

        # Graceful shutdown
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

        # Pętla kamery — tkinter.after zamiast pętli while (nie blokuje GUI)
        self._update_camera()

    # ──────────────────────────────────────────────────────────────────
    # Budowa interfejsu
    # ──────────────────────────────────────────────────────────────────

    def _build_ui(self):
        """Tworzy wszystkie widżety."""

        # ── Pasek górny ──────────────────────────────────────────────
        top = tk.Frame(self.root, bg=BG, pady=8)
        top.pack(fill=tk.X, padx=16)
        tk.Label(top, text="🧘 YogaAI", font=("Segoe UI", 20, "bold"),
                 bg=BG, fg=ACCENT).pack(side=tk.LEFT)
        tk.Label(top, text="Cyfrowy Trener Pozy", font=FONT_N,
                 bg=BG, fg=MUTED).pack(side=tk.LEFT, padx=10)

        # ── Główny układ: kamera (lewo) + panel (prawo) ──────────────
        body = tk.Frame(self.root, bg=BG)
        body.pack(fill=tk.BOTH, expand=True, padx=16, pady=(0, 12))

        # Lewa kolumna — kamera
        left = tk.Frame(body, bg=BG)
        left.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # Canvas kamery — stały rozmiar
        self.camera_label = tk.Label(left, bg="#000000",
                                     text="Ładowanie kamery...",
                                     fg=MUTED, font=FONT_N)
        self.camera_label.pack(fill=tk.BOTH, expand=True, padx=(0, 12))

        # Pasek wyniku pod kamerą
        score_bar = tk.Frame(left, bg=BG, pady=6)
        score_bar.pack(fill='x', padx=(0, 12))
        tk.Label(score_bar, text="Score:", font=FONT_N, bg=BG, fg=MUTED).pack(side='left')
        self.score_var = tk.StringVar(value="—")
        self.score_lbl = tk.Label(score_bar, textvariable=self.score_var,
                                  font=("Segoe UI", 20, "bold"), bg=BG, fg=ACCENT)
        self.score_lbl.pack(side='left', padx=8)
        self.tip_lbl = tk.Label(score_bar, text="Wybierz pozę i zacznij trening",
                                font=FONT_N, bg=BG, fg=TEXT, wraplength=400, justify='left')
        self.tip_lbl.pack(side='left', padx=12)

        # Prawa kolumna — kontrolki
        right = tk.Frame(body, bg=SURFACE, width=310)
        right.pack(side='right', fill='y')
        right.pack_propagate(False)

        self._build_right_panel(right)

    def _build_right_panel(self, parent):
        """Prawy panel z kontrolkami."""

        def section(txt):
            tk.Label(parent, text=txt, font=FONT_H, bg=SURFACE, fg=ACCENT,
                     pady=6).pack(fill=tk.X, padx=14)

        # ── Wybór pozy ────────────────────────────────────────────────
        section("📌 Wybierz pozę")
        self.pose_var = tk.StringVar()
        pose_names = list(YOGA_POSES.keys())
        self.pose_var.set(pose_names[0])

        pose_menu = ttk.Combobox(parent, textvariable=self.pose_var,
                                 values=pose_names, state="readonly",
                                 font=FONT_N, width=30)
        pose_menu.pack(padx=14, pady=(0, 6))
        pose_menu.bind("<<ComboboxSelected>>", self._on_pose_changed)

        # Opis pozy
        self.desc_lbl = tk.Label(parent, text="", font=FONT_S, bg=SURFACE,
                                 fg=MUTED, wraplength=260, justify=tk.LEFT)
        self.desc_lbl.pack(padx=14, pady=(0, 8))
        self._on_pose_changed()  # ustaw opis startowy

        # ── Timer treningu ────────────────────────────────────────────
        sep(parent, SURFACE)
        section("⏱ Sesja")
        self.timer_lbl = tk.Label(parent, text="00:00", font=("Segoe UI", 32, "bold"),
                                  bg=SURFACE, fg=GREEN)
        self.timer_lbl.pack()

        hold_info = YOGA_POSES[pose_names[0]]["hold_seconds"]
        self.hold_lbl = tk.Label(parent, text=f"Cel: {hold_info}s",
                                 font=FONT_S, bg=SURFACE, fg=MUTED)
        self.hold_lbl.pack()

        # ── Przyciski START / STOP ─────────────────────────────────────
        btn_frame = tk.Frame(parent, bg=SURFACE, pady=10)
        btn_frame.pack(fill=tk.X, padx=14)

        self.start_btn = tk.Button(btn_frame, text="▶ START",
                                   font=FONT_H, bg=GREEN, fg="#000",
                                   relief=tk.FLAT, cursor="hand2",
                                   command=self._start_session, pady=8)
        self.start_btn.pack(fill=tk.X, pady=(0, 4))

        self.stop_btn = tk.Button(btn_frame, text="■ STOP",
                                  font=FONT_H, bg=RED, fg="#fff",
                                  relief=tk.FLAT, cursor="hand2",
                                  command=self._stop_session, pady=8,
                                  state=tk.DISABLED)
        self.stop_btn.pack(fill=tk.X)

        # ── Kąty stawów ────────────────────────────────────────────────
        sep(parent, SURFACE)
        section("📐 Kąty stawów")
        self.angles_frame = tk.Frame(parent, bg=SURFACE)
        self.angles_frame.pack(fill=tk.X, padx=14)

        # ── Historia / Statystyki ──────────────────────────────────────
        sep(parent, SURFACE)
        hist_btn = tk.Button(parent, text="📊 Historia treningów",
                             font=FONT_N, bg=CARD, fg=TEXT,
                             relief=tk.FLAT, cursor="hand2",
                             command=self._show_history, pady=6)
        hist_btn.pack(fill=tk.X, padx=14, pady=4)

        cam_btn = tk.Button(parent, text="📷 Zmień kamerę",
                            font=FONT_N, bg=CARD, fg=TEXT,
                            relief=tk.FLAT, cursor="hand2",
                            command=self._switch_camera, pady=6)
        cam_btn.pack(fill=tk.X, padx=14, pady=(0, 12))

    # ──────────────────────────────────────────────────────────────────
    # Kamera
    # ──────────────────────────────────────────────────────────────────

    def _start_camera(self, cam_id: int = 0):
        """Otwiera kamerę OpenCV."""
        if self.cap:
            self.cap.release()
        self.cap = cv2.VideoCapture(cam_id)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 800)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 600)
        self._camera_id = cam_id

    def _update_camera(self):
        """
        Wywoływana co 30ms przez tkinter.after.
        Pobiera klatkę → MediaPipe → aktualizuje widżety.
        """
        if self.cap and self.cap.isOpened():
            ret, frame = self.cap.read()
            if ret:
                frame = cv2.flip(frame, 1)  # lustrzane odbicie

                # Jeśli aktywna sesja — przekaż przez silnik
                if self.training_active and self.active_pose:
                    result = self.engine.process_frame(frame)
                    frame = result["frame"]
                    self._update_ui_from_result(result)
                else:
                    # Tylko szkielet, bez analizy
                    result = self.engine.process_frame(frame)
                    frame = result["frame"]

                # Konwertuj BGR→RGB→PIL→tkinter
                h, w = frame.shape[:2]
                max_w = self.camera_label.winfo_width() or 750
                max_h = self.camera_label.winfo_height() or 520
                scale = min(max_w / w, max_h / h, 1.0)
                nw, nh = int(w * scale), int(h * scale)
                frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                img = Image.fromarray(frame_rgb).resize((nw, nh), Image.LANCZOS)
                photo = ImageTk.PhotoImage(img)
                self.camera_label.configure(image=photo, text="")
                self._photo_ref = photo  # zapobiegaj GC

                # Timer
                if self.training_active:
                    elapsed = int(time.time() - self.session_start)
                    m, s = divmod(elapsed, 60)
                    self.timer_lbl.configure(text=f"{m:02d}:{s:02d}")

        self.root.after(30, self._update_camera)   # 30ms ≈ 33 FPS

    def _update_ui_from_result(self, result: dict):
        """Aktualizuje prawą kolumnę na podstawie wyniku analizy pozy."""
        score = result.get("score")
        tip = result.get("tip", "")

        # Score i kolor
        if score is not None:
            self.score_var.set(f"{score}%")
            color = GREEN if score >= 80 else (YELLOW if score >= 50 else RED)
            self.score_lbl.configure(fg=color)
            self.session_scores.append(score)
            self.voice.say(tip)
        else:
            self.score_var.set("—")
            self.score_lbl.configure(fg=MUTED)

        self.tip_lbl.configure(text=tip or "Stań przed kamerą")

        # Kąty stawów — odśwież widżety
        for w in self.angles_frame.winfo_children():
            w.destroy()

        for joint, data in result.get("joint_angles", {}).items():
            row = tk.Frame(self.angles_frame, bg=SURFACE, pady=2)
            row.pack(fill=tk.X)
            ok_icon = "✅" if data["ok"] else "❌"
            color = GREEN if data["ok"] else RED
            tk.Label(row, text=ok_icon, font=FONT_S, bg=SURFACE).pack(side=tk.LEFT)
            tk.Label(row, text=joint, font=FONT_S, bg=SURFACE, fg=TEXT).pack(side=tk.LEFT, padx=4)
            tk.Label(row, text=f"{data['angle']}°", font=("Segoe UI", 10, "bold"),
                     bg=SURFACE, fg=color).pack(side=tk.RIGHT)

    # ──────────────────────────────────────────────────────────────────
    # Sesja treningowa
    # ──────────────────────────────────────────────────────────────────

    def _on_pose_changed(self, *_):
        name = self.pose_var.get()
        desc = YOGA_POSES[name]["description"]
        hold = YOGA_POSES[name]["hold_seconds"]
        self.desc_lbl.configure(text=desc)
        if hasattr(self, "hold_lbl"):
            self.hold_lbl.configure(text=f"Cel: {hold}s")
        self.engine.set_pose(name)
        self.active_pose = name

    def _start_session(self):
        if not self.active_pose:
            messagebox.showwarning("YogaAI", "Najpierw wybierz pozę!")
            return
        if not (self.cap and self.cap.isOpened()):
            messagebox.showerror("YogaAI", "Kamera nie jest dostępna!")
            return

        self.training_active = True
        self.session_start = time.time()
        self.session_scores = []
        self.engine.set_pose(self.active_pose)

        self.start_btn.configure(state=tk.DISABLED)
        self.stop_btn.configure(state=tk.NORMAL)
        self.voice.say(f"Zaczynamy! {self.active_pose.split(' ', 1)[-1]}")

    def _stop_session(self):
        if not self.training_active:
            return

        self.training_active = False
        duration = int(time.time() - self.session_start)

        if duration >= 3 and self.session_scores:
            db.save_session(self.active_pose, duration, self.session_scores)
            avg = int(sum(self.session_scores) / len(self.session_scores))
            self.voice.say(f"Koniec treningu! Twój wynik: {avg} procent")
            messagebox.showinfo(
                "Sesja zakończona 🎉",
                f"Poza: {self.active_pose}\n"
                f"Czas: {duration // 60}m {duration % 60}s\n"
                f"Średni score: {avg}%\n"
                f"Najlepszy score: {max(self.session_scores)}%\n\n"
                f"Zapisano do historii!"
            )
        else:
            messagebox.showinfo("YogaAI", "Sesja trwała za krótko — nie zapisano.")

        self.start_btn.configure(state=tk.NORMAL)
        self.stop_btn.configure(state=tk.DISABLED)
        self.timer_lbl.configure(text="00:00")
        self.score_var.set("—")
        self.tip_lbl.configure(text="Wybierz pozę i zacznij trening")

        for w in self.angles_frame.winfo_children():
            w.destroy()

    # ──────────────────────────────────────────────────────────────────
    # Historia treningów
    # ──────────────────────────────────────────────────────────────────

    def _show_history(self):
        """Otwiera nowe okno z historią treningów i wykresem."""
        history = db.get_history(30)
        if not history:
            messagebox.showinfo("Historia", "Brak zapisanych sesji.\nZacznij trening!")
            return

        win = tk.Toplevel(self.root)
        win.title("📊 Historia Treningów")
        win.configure(bg=BG)
        win.geometry("800x560")

        tk.Label(win, text="Historia Treningów", font=("Segoe UI", 16, "bold"),
                 bg=BG, fg=ACCENT).pack(pady=10)

        # Tabela
        cols = ("Data", "Poza", "Czas", "Śr. Score", "Max Score")
        tree = ttk.Treeview(win, columns=cols, show="headings", height=12)
        for c in cols:
            tree.heading(c, text=c)
            tree.column(c, width=140, anchor=tk.CENTER)

        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Treeview", background=CARD, foreground=TEXT,
                        rowheight=26, fieldbackground=CARD)
        style.configure("Treeview.Heading", background=SURFACE, foreground=ACCENT)

        for row in history:
            d = row["duration_s"]
            duration_str = f"{d // 60}m {d % 60}s"
            pose_short = row["pose_name"].split(" ", 1)[-1][:22]
            tree.insert("", tk.END, values=(
                row["date"], pose_short, duration_str,
                f"{row['avg_score']}%", f"{row['max_score']}%"
            ))

        tree.pack(fill=tk.BOTH, expand=True, padx=16, pady=(0, 10))

        # Wykres słupkowy — ostatnie 10 sesji
        try:
            import matplotlib
            matplotlib.use("Agg")
            import matplotlib.pyplot as plt
            from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

            recent = list(reversed(history[:10]))
            labels = [r["date"].split(" ")[0][-5:] + "\n" + r["pose_name"].split()[0] for r in recent]
            avg_scores = [r["avg_score"] for r in recent]
            colors = [GREEN if s >= 80 else (YELLOW if s >= 50 else RED) for s in avg_scores]

            fig, ax = plt.subplots(figsize=(7.5, 2.4))
            fig.patch.set_facecolor(BG)
            ax.set_facecolor(SURFACE)
            bars = ax.bar(labels, avg_scores, color=colors, edgecolor="none")
            ax.set_ylim(0, 105)
            ax.set_ylabel("Score %", color=TEXT, fontsize=9)
            ax.tick_params(colors=TEXT, labelsize=8)
            for spine in ax.spines.values():
                spine.set_edgecolor(CARD)
            ax.set_title("Ostatnie sesje — średni score", color=ACCENT, fontsize=10)

            canvas = FigureCanvasTkAgg(fig, master=win)
            canvas.draw()
            canvas.get_tk_widget().pack(fill=tk.X, padx=16, pady=(0, 10))
            plt.close(fig)
        except ImportError:
            tk.Label(win, text="Zainstaluj matplotlib aby zobaczyć wykresy",
                     font=FONT_S, bg=BG, fg=MUTED).pack()

    # ──────────────────────────────────────────────────────────────────
    # Narzędzia
    # ──────────────────────────────────────────────────────────────────

    def _switch_camera(self):
        new_id = (self._camera_id + 1) % 3
        self._start_camera(new_id)
        messagebox.showinfo("Kamera", f"Przełączono na kamerę #{new_id}")

    def _on_close(self):
        """Sprzątaj przy zamknięciu okna."""
        self.training_active = False
        self.voice.stop()
        self.engine.release()
        if self.cap:
            self.cap.release()
        self.root.destroy()


# ── Pomocnik UI ───────────────────────────────────────────────────────────────

def sep(parent, bg):
    """Pozioma linia separatora."""
    tk.Frame(parent, bg="#2d3250", height=1).pack(fill=tk.X, padx=10, pady=4)


# ── Uruchomienie ──────────────────────────────────────────────────────────────

if __name__ == "__main__":
    root = tk.Tk()

    # Styl ttk
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure("TCombobox",
                    fieldbackground=CARD, background=CARD,
                    foreground=TEXT, selectbackground=ACCENT)

    app = YogaApp(root)
    root.mainloop()
