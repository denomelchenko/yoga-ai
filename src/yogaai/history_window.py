import tkinter as tk
from tkinter import messagebox, ttk

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from yogaai.theme import (
    ACCENT,
    BG,
    CARD,
    FONT_N,
    FONT_S,
    MUTED,
    SURFACE,
    TEXT,
    score_color,
)
from yogaai.yoga_poses import short_name

COLUMNS = ("Data", "Poza", "Czas", "Śr. wynik", "Maks. wynik")
HISTORY_LIMIT = 30
CHART_LIMIT = 10


class HistoryWindow(tk.Toplevel):
    def __init__(self, master, db):
        super().__init__(master)
        self.db = db
        self.tree = None
        self.title("Historia treningów")
        self.configure(bg=BG)
        self.geometry("800x660")
        self._render()

    def _render(self):
        for child in self.winfo_children():
            child.destroy()

        history = self.db.get_history(HISTORY_LIMIT)

        tk.Label(self, text="Historia treningów", font=("Segoe UI", 16, "bold"),
                 bg=BG, fg=ACCENT).pack(pady=10)
        # packed from the bottom up: the table is the part that may shrink
        if history:
            self._build_chart(history[:CHART_LIMIT])
        tk.Button(self, text="Usuń zaznaczone", command=self.delete_selected,
                  bg=ACCENT, fg="#fff", font=FONT_N, relief=tk.FLAT,
                  padx=12, pady=4).pack(side=tk.BOTTOM, pady=(0, 10))
        self._build_stats()
        self._build_table(history)

    def _build_table(self, history):
        style = ttk.Style(self)
        style.configure("History.Treeview", background=CARD, foreground=TEXT,
                        rowheight=26, fieldbackground=CARD)
        style.configure("History.Treeview.Heading", background=SURFACE, foreground=ACCENT)

        self.tree = ttk.Treeview(self, columns=COLUMNS, show="headings", height=6,
                                 style="History.Treeview")
        for column in COLUMNS:
            self.tree.heading(column, text=column)
            self.tree.column(column, width=140, anchor=tk.CENTER)

        for row in history:
            minutes, seconds = divmod(row["duration_s"], 60)
            # the row id doubles as the tree item id, so deleting is unambiguous
            self.tree.insert("", tk.END, iid=str(row["id"]), values=(
                row["date"],
                short_name(row["pose_name"]),
                f"{minutes}m {seconds}s",
                f"{row['avg_score']}%",
                f"{row['max_score']}%",
            ))
        self.tree.pack(fill=tk.BOTH, expand=True, padx=16, pady=(0, 10))

    def _build_stats(self):
        stats = self.db.get_stats_by_pose()
        if not stats:
            return
        frame = tk.LabelFrame(self, text="Statystyki wg pozy", bg=BG, fg=ACCENT,
                              font=FONT_N, bd=1, relief=tk.GROOVE, labelanchor="n")
        frame.pack(side=tk.BOTTOM, fill=tk.X, padx=16, pady=(0, 6))
        for pose_name, s in list(stats.items())[:8]:
            row = tk.Frame(frame, bg=BG)
            row.pack(fill=tk.X, padx=8, pady=2)
            tk.Label(row, text=short_name(pose_name), font=FONT_S, bg=BG, fg=TEXT,
                     width=28, anchor="w").pack(side=tk.LEFT)
            summary = (f"sesji: {s['count']}  |  śr.: {int(s['avg_score'])}%  |  "
                       f"maks.: {s['best_score']}%  |  {s['total_minutes']} min")
            tk.Label(row, text=summary, font=FONT_S, bg=BG,
                     fg=MUTED).pack(side=tk.LEFT, padx=8)

    def _build_chart(self, history):
        recent = list(reversed(history))
        # positions, not labels: two sessions on one day must stay two bars
        positions = range(len(recent))
        labels = [f"{r['date'][5:10]}\n{short_name(r['pose_name'])}" for r in recent]
        scores = [r["avg_score"] for r in recent]

        figure = Figure(figsize=(7.5, 2.4), dpi=100, facecolor=BG, layout="tight")
        axes = figure.add_subplot()
        axes.set_facecolor(SURFACE)
        axes.bar(positions, scores, color=[score_color(s) for s in scores])
        axes.set_xticks(positions, labels)
        axes.set_ylim(0, 105)
        axes.set_ylabel("Wynik %", color=TEXT, fontsize=9)
        axes.set_title("Ostatnie sesje: średni wynik", color=ACCENT, fontsize=10)
        axes.tick_params(colors=TEXT, labelsize=7)
        for spine in axes.spines.values():
            spine.set_edgecolor(CARD)

        canvas = FigureCanvasTkAgg(figure, master=self)
        canvas.draw()
        canvas.get_tk_widget().pack(side=tk.BOTTOM, fill=tk.X, padx=16, pady=(0, 10))

    def delete_selected(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showinfo("Usuń", "Zaznacz sesję do usunięcia.", parent=self)
            return
        for item in selected:
            self.db.delete_session(int(item))
        self._render()
