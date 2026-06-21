"""YogaAI — uruchom z katalogu src: python -m yogaai"""

import tkinter as tk
from tkinter import ttk
from yogaai.main import YogaApp, BG, CARD, TEXT, ACCENT

if __name__ == "__main__":
    root = tk.Tk()
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure(
        "TCombobox",
        fieldbackground=CARD,
        background=CARD,
        foreground=TEXT,
        selectbackground=ACCENT,
    )
    app = YogaApp(root)
    root.mainloop()
