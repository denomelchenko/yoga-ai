BG = "#0f1117"
SURFACE = "#1a1d27"
CARD = "#22263a"
BORDER = "#2d3250"
ACCENT = "#7c6af7"
GREEN = "#22c55e"
RED = "#ef4444"
YELLOW = "#facc15"
TEXT = "#e2e8f0"
MUTED = "#64748b"

FONT_TITLE = ("Segoe UI", 20, "bold")
FONT_H = ("Segoe UI", 14, "bold")
FONT_N = ("Segoe UI", 11)
FONT_S = ("Segoe UI", 9)


def score_color(score):
    if score >= 80:
        return GREEN
    if score >= 50:
        return YELLOW
    return RED
