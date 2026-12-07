from nicegui import ui

BG = "#0b1015"
CARD = "#111921"
LINE = "#1f2b37"
TEXT = "#e6edf3"
MUTED = "#8b9bab"
GREEN = "#3ddc84"
BLUE = "#4ea1ff"
YELLOW = "#ffc93c"
ORANGE = "#ffb02e"
RED = "#ff4d4f"
PURPLE = "#a78bfa"

CSS = f"""
<style>
  body {{ background:{BG}; color:{TEXT}; font-family: Inter, "Segoe UI", system-ui, sans-serif; }}
  .pm-card {{ background:{CARD}; border:1px solid {LINE}; border-radius:14px; padding:14px 16px; }}
  .pm-title {{ font-size:13px; font-weight:600; letter-spacing:.2px; color:{TEXT}; }}
  .pm-sub {{ font-size:11px; color:{MUTED}; }}
  .pm-big {{ font-size:26px; font-weight:700; line-height:1.1; }}
  .pm-chip {{ background:rgba(13,18,24,.82); border:1px solid {LINE}; border-radius:10px; padding:6px 10px;
             backdrop-filter: blur(6px); }}
  .pm-chip .v {{ font-size:15px; font-weight:600; }}
  .pm-chip .k {{ font-size:10px; color:{MUTED}; }}
  .pm-bar {{ height:8px; border-radius:6px; background:#1b2631; overflow:hidden; }}
  .pm-bar > div {{ height:100%; border-radius:6px; transition: width .4s; }}
  .pm-warn {{ background:rgba(255,77,79,.12); border:1px solid rgba(255,77,79,.45); color:#ff8a8b;
             border-radius:10px; padding:6px 10px; font-size:12px; }}
  .pm-ok {{ background:rgba(61,220,132,.1); border:1px solid rgba(61,220,132,.4); color:{GREEN};
           border-radius:10px; padding:6px 10px; font-size:12px; }}
  .q-field__native, .q-field__label, .q-item__label {{ color:{TEXT} !important; }}
  .q-slider__track-container {{ opacity:.9; }}
</style>
"""


def apply() -> None:
    ui.dark_mode(True)
    ui.colors(primary=GREEN, secondary=BLUE, accent=PURPLE, positive=GREEN, negative=RED, warning=ORANGE)
    ui.add_head_html(CSS)
    ui.query("body").style(f"background:{BG}")


def card(title: str, sub: str | None = None, classes: str = ""):
    c = ui.element("div").classes(f"pm-card {classes}")
    with c:
        with ui.row().classes("w-full items-center justify-between no-wrap"):
            ui.label(title).classes("pm-title")
            if sub:
                ui.label(sub).classes("pm-sub")
    return c


def bar(color: str):
    with ui.element("div").classes("pm-bar w-full") as outer:
        inner = ui.element("div").style(f"width:0%;background:{color}")
    return outer, inner


def echart_base() -> dict:
    return {
        "backgroundColor": "transparent",
        "textStyle": {"color": MUTED, "fontFamily": "Inter, Segoe UI, sans-serif"},
        "grid": {"left": 40, "right": 12, "top": 28, "bottom": 26},
        "tooltip": {"trigger": "axis", "backgroundColor": CARD, "borderColor": LINE, "textStyle": {"color": TEXT}},
    }
