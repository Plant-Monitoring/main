# Matplotlib charts embedded in the Tkinter pages.
import matplotlib
matplotlib.use("TkAgg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from .theme import BG_CARD, ACCENT, BLUE, RED, TEAL, TEXT_PRI, TEXT_SEC, TEXT_MUT, BORDER

LINE_COLORS = {"cyan": "#22d3ee", "lime": "#22c55e", "orange": "#fb923c", "red": "#f43f5e"}


def _embed(fig, master, **pack):
    canvas = FigureCanvasTkAgg(fig, master=master)
    canvas.draw()
    canvas.get_tk_widget().pack(**pack)
    return canvas


def _style(ax, labelsize=7, grid_alpha=0.4, **tick_kw):
    ax.tick_params(colors=TEXT_SEC, labelsize=labelsize, **tick_kw)
    ax.grid(color=TEXT_MUT, linestyle="-", linewidth=0.3, alpha=grid_alpha)
    for spine in ax.spines.values():
        spine.set_edgecolor(BORDER)


def _ylim(data):
    return max(max(data)*1.1, 1100)


def light_chart(master, data, unit="lx", canvas=None):
    """Dashboard chart: light intensity line plot plus binned bar chart.

    Pass the previous canvas to redraw it in place (live updates without flicker).
    """
    x = list(range(len(data)))
    fig = canvas.figure if canvas else plt.figure(figsize=(7, 4.4))
    fig.clear()
    axes = fig.subplots(2, 1, gridspec_kw={"height_ratios":[3,1],"hspace":0.05})
    fig.patch.set_facecolor(BG_CARD)

    ax = axes[0]
    ax.set_facecolor(BG_CARD)
    ax.fill_between(x, data, alpha=0.18, color=BLUE)
    ax.fill_between(x, data, alpha=0.06, color=ACCENT)
    ax.plot(x, data, color=BLUE, linewidth=1.8, zorder=3)
    if len(data) <= 200:
        ax.scatter(x, data, color=BLUE, s=18, zorder=4, alpha=0.7)
    if unit == "lx":   # the thresholds are in lux
        ax.axhline(y=300, color=RED,    linestyle="--", linewidth=1, alpha=0.7)
        ax.axhline(y=800, color=ACCENT, linestyle="--", linewidth=1, alpha=0.7)
        ax.text(len(data)*0.98, 310, "LOW",     color=RED,    fontsize=7, ha="right")
        ax.text(len(data)*0.98, 810, "OPTIMAL", color=ACCENT, fontsize=7, ha="right")
    ax.set_xlim(0, max(len(data)-1,1)); ax.set_ylim(0, _ylim(data))
    _style(ax, labelbottom=False)
    ax.set_title("Light Intensity", color=TEXT_PRI, fontsize=10, pad=8, loc="left")

    ax2 = axes[1]
    ax2.set_facecolor(BG_CARD)
    bin_size = max(1, len(data)//min(80, len(data)))
    bin_x = list(range(0, len(data), bin_size))
    bin_y = [sum(data[i:i+bin_size])/len(data[i:i+bin_size]) for i in bin_x]
    colors = [ACCENT if v >= 300 else RED for v in bin_y] if unit == "lx" else BLUE
    ax2.bar(bin_x, bin_y, width=bin_size*0.8, color=colors, alpha=0.7, zorder=2)
    ax2.set_xlim(0, max(len(data)-1,1))
    ax2.set_ylim(0, _ylim(data))
    _style(ax2, labelsize=6, grid_alpha=0.3)
    ax2.set_xlabel("Sample index", color=TEXT_SEC, fontsize=7)

    fig.tight_layout(pad=1.0)
    if canvas:
        canvas.draw()
        return canvas
    return _embed(fig, master, fill="both", expand=True)


def history_chart(master, data, title, unit="lx"):
    """History page chart for one stored file."""
    x = list(range(len(data)))
    fig, ax = plt.subplots(figsize=(6.8, 3.4))
    fig.patch.set_facecolor(BG_CARD)
    ax.set_facecolor(BG_CARD)
    ax.fill_between(x, data, alpha=0.16, color=TEAL)
    ax.plot(x, data, color=TEAL, linewidth=1.8, zorder=3)
    if len(data) <= 200:
        ax.scatter(x, data, color=TEAL, s=16, zorder=4, alpha=0.7)
    if unit == "lx":   # the thresholds are in lux
        ax.axhline(y=300, color=RED,    linestyle="--", linewidth=0.9, alpha=0.7)
        ax.axhline(y=800, color=ACCENT, linestyle="--", linewidth=0.9, alpha=0.7)
    ax.set_xlim(0, max(len(data)-1,1))
    ax.set_ylim(0, _ylim(data))
    _style(ax)
    ax.set_title(title, color=TEXT_PRI, fontsize=9, pad=8, loc="left")
    ax.set_xlabel("Sample index", color=TEXT_SEC, fontsize=7)
    ax.set_ylabel("lux" if unit == "lx" else unit, color=TEXT_SEC, fontsize=7)
    fig.tight_layout(pad=1.0)
    return _embed(fig, master, fill="both", expand=True)


def height_chart(master, result, label):
    """Plant photo with the detected rows/columns and the measured span. Returns (fig, canvas)."""
    img = result["image"]
    horizontal = result.get("orientation", "horizontal") == "horizontal"
    span   = result.get("span")
    height = result.get("height_cm", 0.0)

    H, W = img.shape[0], img.shape[1]
    fig, ax = plt.subplots(figsize=(5.6, 4.4))
    fig.patch.set_facecolor(BG_CARD)
    ax.imshow(img)

    for pos, color, text in result.get("lines", []):
        c = LINE_COLORS.get(color, "#ffffff")
        if horizontal:
            ax.axhline(pos, color=c, lw=1.6)
            ax.text(W * 0.01, pos - 4, text, color=c, fontsize=7, va="bottom")
        else:
            ax.axvline(pos, color=c, lw=1.6)
            ax.text(pos + 4, H * 0.02, text, color=c, fontsize=7, rotation=90, va="top")

    if span:
        a, b = span
        arrow = dict(arrowstyle="<->", color="#ffffff", lw=1.4)
        if horizontal:
            ax.annotate("", xy=(W * 0.92, max(a, b)), xytext=(W * 0.92, min(a, b)), arrowprops=arrow)
            ax.text(W * 0.94, (a + b) / 2, f"{height:.1f} cm", color="#ffffff", fontsize=9, va="center")
        else:
            ax.annotate("", xy=(max(a, b), H * 0.92), xytext=(min(a, b), H * 0.92), arrowprops=arrow)
            ax.text((a + b) / 2, H * 0.96, f"{height:.1f} cm", color="#ffffff", fontsize=9, ha="center")

    ax.set_title(f"{label}: {height:.2f} cm", color=TEXT_PRI, fontsize=10, loc="left")
    ax.axis("off")
    fig.tight_layout(pad=0.6)
    return fig, _embed(fig, master, fill="x")
