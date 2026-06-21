"""
YogaAI — Cyfrowy Trener Pozy
Punkt startowy aplikacji.

Uruchomienie:
    python run.py
"""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from yogaai.main import YogaApp

import tkinter as tk
from tkinter import ttk

if __name__ == "__main__":
    from yogaai.main import BG, CARD, TEXT, ACCENT

    root = tk.Tk()
    style = ttk.Style(root)
    style.configure(
        "YogaAI.TCombobox",
        fieldbackground=CARD,
        background=CARD,
        foreground=TEXT,
        selectbackground=ACCENT,
    )
    app = YogaApp(root)
    root.mainloop()
