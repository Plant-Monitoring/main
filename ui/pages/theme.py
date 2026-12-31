import os
import json
import tkinter.font as tkfont

# Colour palettes (dark/light) and switching between them.
APP_DIR   = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # .../ui
# Where the JSON files are kept (a volume in Docker)
DATA_DIR  = os.environ.get("PLANT_DATA_DIR") or APP_DIR
_THEME_DB = os.path.join(DATA_DIR, "theme_data.json")

# Colour tokens that make up a palette
_COLOR_KEYS = [
    "BG_MAIN", "BG_SIDE", "BG_CARD", "BG_CARD2", "BG_GLASS",
    "ACCENT", "ACCENT2", "BLUE", "BLUE2", "RED", "YELLOW", "PURPLE", "TEAL", "ORANGE",
    "TEXT_PRI", "TEXT_SEC", "TEXT_MUT", "BORDER", "BORDER2", "GLOW", "ON_ACCENT",
]

# Dark palette (the original look)
DARK = {
    "BG_MAIN":   "#080b12",
    "BG_SIDE":   "#0d1117",
    "BG_CARD":   "#111520",
    "BG_CARD2":  "#161b2a",
    "BG_GLASS":  "#1a2035",
    "ACCENT":    "#00e5a0",
    "ACCENT2":   "#00b37e",
    "BLUE":      "#38bdf8",
    "BLUE2":     "#0ea5e9",
    "RED":       "#f43f5e",
    "YELLOW":    "#fbbf24",
    "PURPLE":    "#a78bfa",
    "TEAL":      "#2dd4bf",
    "ORANGE":    "#fb923c",
    "TEXT_PRI":  "#f0f4ff",
    "TEXT_SEC":  "#8b95a8",
    "TEXT_MUT":  "#3a4259",
    "BORDER":    "#1e2638",
    "BORDER2":   "#253047",
    "GLOW":      "#0d2b22",
    "ON_ACCENT": "#080b12",   # dark text on bright buttons
}

# Light palette (gray background)
LIGHT = {
    "BG_MAIN":   "#e5e7eb",   # gray page background
    "BG_SIDE":   "#d1d5db",   # slightly darker sidebar
    "BG_CARD":   "#f8fafc",   # near-white cards
    "BG_CARD2":  "#e9edf2",   # hover
    "BG_GLASS":  "#eef1f5",   # subtle panel
    "ACCENT":    "#059669",
    "ACCENT2":   "#047857",
    "BLUE":      "#2563eb",
    "BLUE2":     "#1d4ed8",
    "RED":       "#dc2626",
    "YELLOW":    "#d97706",
    "PURPLE":    "#7c3aed",
    "TEAL":      "#0d9488",
    "ORANGE":    "#ea580c",
    "TEXT_PRI":  "#0f172a",   # dark text
    "TEXT_SEC":  "#475569",
    "TEXT_MUT":  "#94a3b8",
    "BORDER":    "#cbd5e1",
    "BORDER2":   "#b6c2d1",
    "GLOW":      "#bbf7d0",
    "ON_ACCENT": "#ffffff",   # white text on saturated buttons
}

THEMES = {"dark": DARK, "light": LIGHT}


def _load_mode():
    try:
        with open(_THEME_DB, "r", encoding="utf-8") as f:
            return json.load(f).get("mode", "dark")
    except Exception:
        return "dark"

def _save_mode(mode):
    try:
        with open(_THEME_DB, "w", encoding="utf-8") as f:
            json.dump({"mode": mode}, f)
    except Exception:
        pass


CURRENT_MODE = _load_mode()
if CURRENT_MODE not in THEMES:
    CURRENT_MODE = "dark"

# Expose the active palette as module-level names (BG_MAIN, ACCENT, ...)
# Static definitions so static analysers (Pylance) know these names exist.
# These are overwritten at runtime by globals().update() below and by apply_mode().
BG_MAIN   = DARK["BG_MAIN"]
BG_SIDE   = DARK["BG_SIDE"]
BG_CARD   = DARK["BG_CARD"]
BG_CARD2  = DARK["BG_CARD2"]
BG_GLASS  = DARK["BG_GLASS"]
ACCENT    = DARK["ACCENT"]
ACCENT2   = DARK["ACCENT2"]
BLUE      = DARK["BLUE"]
BLUE2     = DARK["BLUE2"]
RED       = DARK["RED"]
YELLOW    = DARK["YELLOW"]
PURPLE    = DARK["PURPLE"]
TEAL      = DARK["TEAL"]
ORANGE    = DARK["ORANGE"]
TEXT_PRI  = DARK["TEXT_PRI"]
TEXT_SEC  = DARK["TEXT_SEC"]
TEXT_MUT  = DARK["TEXT_MUT"]
BORDER    = DARK["BORDER"]
BORDER2   = DARK["BORDER2"]
GLOW      = DARK["GLOW"]
ON_ACCENT = DARK["ON_ACCENT"]

# Apply the persisted palette (overwrites the defaults above with the saved mode)
globals().update(THEMES[CURRENT_MODE])


def apply_mode(mode):
    """Switch palette and push new colour values into every module that uses them."""
    import sys
    global CURRENT_MODE
    if mode not in THEMES:
        mode = "dark"
    CURRENT_MODE = mode
    _save_mode(mode)
    palette = THEMES[mode]
    globals().update(palette)
    for mod_name, module in list(sys.modules.items()):
        if module is None:
            continue
        if mod_name == "__main__" or mod_name == "main" or mod_name.startswith("pages"):
            for k, v in palette.items():
                if hasattr(module, k):
                    setattr(module, k, v)


_EMOJI_FAMILY = None

def emoji_font(size=12, weight="normal"):
    global _EMOJI_FAMILY
    if _EMOJI_FAMILY is None:
        prefer = ["Symbola", "Noto Emoji", "Noto Color Emoji",
                  "Segoe UI Emoji", "Apple Color Emoji", "DejaVu Sans"]
        try:
            avail = set(tkfont.families())
        except Exception:
            avail = set()
        _EMOJI_FAMILY = next((f for f in prefer if f in avail), "DejaVu Sans")
    if weight and weight != "normal":
        return (_EMOJI_FAMILY, size, weight)
    return (_EMOJI_FAMILY, size)

__all__ = _COLOR_KEYS + ["THEMES", "CURRENT_MODE", "apply_mode", "emoji_font"]
