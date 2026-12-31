# Shared Tkinter building blocks used by all pages.
# Colours are read from this module's globals, which apply_mode() keeps in sync with the theme.
import sys
import tkinter as tk

from .theme import (
    BG_MAIN, BG_CARD, BG_GLASS, ACCENT, ACCENT2, TEXT_PRI, TEXT_SEC, BORDER, BORDER2, ON_ACCENT,
)

F_LABEL = ("Segoe UI", 9, "bold")
F_SMALL = ("Segoe UI", 8)


def bind_tree(widget, event, callback):
    widget.bind(event, callback)
    for child in widget.winfo_children():
        bind_tree(child, event, callback)


def hover(widget, bg_normal, bg_hover):
    def paint(color):
        for w in [widget] + widget.winfo_children():
            try: w.configure(bg=color)
            except Exception: pass
    on_enter = lambda e: paint(bg_hover)
    on_leave = lambda e: paint(bg_normal)
    for w in [widget] + widget.winfo_children():
        w.bind("<Enter>", on_enter)
        w.bind("<Leave>", on_leave)


def clear(frame):
    for w in frame.winfo_children():
        w.destroy()


def button(parent, text, command, bg, hover_bg=None, fg=None, font=F_LABEL, label_pady=None, **frame_kw):
    """Flat button (Frame + Label). The caller packs the returned frame."""
    btn = tk.Frame(parent, bg=bg, cursor="hand2", **frame_kw)
    label_kw = {} if label_pady is None else {"pady": label_pady}
    tk.Label(btn, text=text, font=font, bg=bg, fg=fg or ON_ACCENT, **label_kw).pack()
    bind_tree(btn, "<Button-1>", lambda e: command())
    if hover_bg:
        hover(btn, bg, hover_bg)
    return btn


def enable_mousewheel(root):
    """Scroll the canvas under the pointer; wheel events differ on each OS."""
    def on_wheel(event):
        if event.num in (4, 5):                 # Linux / X11
            steps = -1 if event.num == 4 else 1
        elif sys.platform == "darwin":          # macOS: small deltas
            steps = -event.delta
        else:                                   # Windows: multiples of 120
            steps = -int(event.delta / 120)
        widget = root.winfo_containing(event.x_root, event.y_root)
        while widget is not None:
            if isinstance(widget, tk.Canvas) and widget.cget("yscrollcommand"):
                if widget.yview() != (0.0, 1.0):
                    widget.yview_scroll(steps, "units")
                return
            widget = widget.master
    for sequence in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
        root.bind_all(sequence, on_wheel)


def scroll_area(parent, bg=None):
    """Vertically scrollable frame. Returns (canvas, inner frame)."""
    bg = bg or BG_MAIN
    canvas = tk.Canvas(parent, bg=bg, highlightthickness=0)
    sb = tk.Scrollbar(parent, orient="vertical", command=canvas.yview)
    canvas.configure(yscrollcommand=sb.set)
    sb.pack(side="right", fill="y")
    canvas.pack(side="left", fill="both", expand=True)
    inner = tk.Frame(canvas, bg=bg)
    win_id = canvas.create_window((0, 0), window=inner, anchor="nw")
    inner.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
    canvas.bind("<Configure>", lambda e: canvas.itemconfig(win_id, width=e.width))
    return canvas, inner


def bar_card(parent, color, padx=16, pady=12, inner_pack=None):
    """Card with a 3 px coloured top bar. Returns (card, inner); the caller packs the card."""
    card = tk.Frame(parent, bg=BG_CARD, padx=0, pady=0)
    tk.Frame(card, bg=color, height=3).pack(fill="x")
    inner = tk.Frame(card, bg=BG_CARD, padx=padx, pady=pady)
    inner.pack(**({"fill": "both"} if inner_pack is None else inner_pack))
    return card, inner


def side_panel(parent, color, width, padx=18, pady=16):
    """Fixed-width left column with a coloured top bar. Returns the padded inner frame."""
    left = tk.Frame(parent, bg=BG_CARD, width=width, padx=0, pady=0)
    left.pack(side="left", fill="y", padx=(0,14))
    left.pack_propagate(False)
    tk.Frame(left, bg=color, height=3).pack(fill="x")
    inner = tk.Frame(left, bg=BG_CARD, padx=padx, pady=pady)
    inner.pack(fill="both", expand=True)
    return inner


def message_card(parent, color, pady=40, bar_gap=20):
    """Centered placeholder card (empty / loading / error states)."""
    container = tk.Frame(parent, bg=BG_CARD, padx=20, pady=pady)
    container.pack(fill="both", expand=True)
    tk.Frame(container, bg=color, height=3).pack(fill="x", pady=(0,bar_gap))
    return container


def bar_entry(parent, color, entry_pack, **entry_kw):
    """Entry with a coloured bar on its left. Returns (box, entry); the caller packs the box."""
    box = tk.Frame(parent, bg=BG_GLASS)
    tk.Frame(box, bg=color, width=3).pack(side="left", fill="y")
    entry = tk.Entry(box, bg=BG_GLASS, fg=TEXT_PRI, insertbackground=color,
                     relief="flat", font=("Segoe UI",9), **entry_kw)
    entry.pack(side="left", **entry_pack)
    return box, entry


def segmented(parent, options, var, padx, pady, gap):
    """Row of toggle buttons where exactly one is active; the choice is written to var."""
    buttons = {}

    def paint(active_key):
        for k, (b, l) in buttons.items():
            active = (k == active_key)
            b.configure(bg=ACCENT if active else BG_GLASS)
            l.configure(bg=ACCENT if active else BG_GLASS, fg=ON_ACCENT if active else TEXT_SEC)

    def select(e, v):
        var.set(v)
        paint(v)

    for val, label in options:
        is_active = (val == var.get())
        btn = tk.Frame(parent, bg=ACCENT if is_active else BG_GLASS, cursor="hand2", padx=padx, pady=pady)
        btn.pack(side="left", padx=(0,gap))
        lbl = tk.Label(btn, text=label, font=F_SMALL,
                       bg=ACCENT if is_active else BG_GLASS, fg=ON_ACCENT if is_active else TEXT_SEC)
        lbl.pack()
        buttons[val] = (btn, lbl)
        bind_tree(btn, "<Button-1>", lambda e, v=val: select(e, v))
    return buttons


def accent_header(parent, text, color, pady, font=("Segoe UI",12,"bold"), line=False):
    """Section title with a small coloured bar on the left (optionally followed by a rule)."""
    row = tk.Frame(parent, bg=BG_MAIN)
    row.pack(fill="x", pady=pady)
    tk.Frame(row, bg=color, width=4, height=16).pack(side="left")
    tk.Label(row, text=f"  {text}", font=font, bg=BG_MAIN, fg=TEXT_PRI).pack(side="left")
    if line:
        tk.Frame(row, bg=BORDER, height=1).pack(side="left", fill="x", expand=True, pady=8)
    return row


# GreenSlider
class GreenSlider(tk.Frame):
    def __init__(self, parent, from_, to, variable, resolution=0.5, length=260, **kw):
        super().__init__(parent, bg=BG_CARD, height=24)
        self._from=from_; self._to=to; self._var=variable; self._res=resolution; self._len=length; self._drag=False
        self._canvas = tk.Canvas(self, bg=BG_CARD, height=24, width=length, highlightthickness=0)
        self._canvas.pack(fill="x", expand=True)
        self._canvas.bind("<Configure>",       self._redraw)
        self._canvas.bind("<ButtonPress-1>",   self._on_press)
        self._canvas.bind("<B1-Motion>",       self._on_drag)
        self._canvas.bind("<ButtonRelease-1>", self._on_release)
        self._var.trace_add("write", lambda *a: self._redraw())
        self._redraw()

    def _x_for_val(self, val, w):
        ratio = (val-self._from)/(self._to-self._from)
        return int(10 + ratio*(w-20))

    def _val_for_x(self, x, w):
        ratio = max(0.0, min(1.0, (x-10)/(w-20)))
        snapped = round((self._from + ratio*(self._to-self._from))/self._res)*self._res
        return max(self._from, min(self._to, snapped))

    def _redraw(self, *_):
        c=self._canvas; w=c.winfo_width() or self._len
        c.delete("all")
        c.create_rectangle(10, 10, w-10, 14, fill=BG_GLASS, outline=BORDER2)
        tx=self._x_for_val(self._var.get(), w)
        c.create_rectangle(10, 10, tx, 14, fill=ACCENT, outline="")
        steps=8
        for i in range(1, steps):
            sx = int(10 + i*(tx-10)/steps)
            c.create_oval(sx-1, 11, sx+1, 13, fill=ACCENT2, outline="")
        c.create_oval(tx-10, 2, tx+10, 22, fill=ACCENT, outline=ACCENT2, width=2)
        c.create_oval(tx-5,  7, tx+5,  17, fill=BG_MAIN, outline="")

    def _on_press(self, event):  self._drag=True;  self._update(event.x)
    def _on_drag(self, event):
        if self._drag: self._update(event.x)
    def _on_release(self, event): self._drag=False; self._update(event.x)
    def _update(self, x):
        w=self._canvas.winfo_width() or self._len
        self._var.set(round(self._val_for_x(x,w), 2))


# BasePage
class BasePage(tk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, bg=BG_MAIN)
        self.app = app
        self.f_title = ("Segoe UI", 12, "bold")
        self.f_body  = ("Segoe UI", 9)
        self.f_small = F_SMALL
        self.f_label = F_LABEL
        self._build()

    def _section_header(self, parent, text, color=None):
        color = color or ACCENT
        row = tk.Frame(parent, bg=BG_MAIN)
        row.pack(fill="x", pady=(0,10))
        tk.Frame(row, bg=color, width=4, height=18).pack(side="left")
        tk.Label(row, text=text, font=self.f_title, bg=BG_MAIN, fg=TEXT_PRI, padx=8).pack(side="left")
        tk.Frame(row, bg=BORDER, height=1).pack(side="left", fill="x", expand=True, pady=9)

    def _card(self, parent, padx=16, pady=12, **kw):
        f = tk.Frame(parent, bg=BG_CARD, padx=padx, pady=pady, **kw)
        tk.Frame(f, bg=BORDER2, height=1).pack(fill="x", pady=(0,8))
        return f

    def _build(self): pass


def stripe_banner(parent, color, padx=24, pady=20, **kw):
    """Glass banner with a 4 px coloured stripe on the left. The caller packs it."""
    banner = tk.Frame(parent, bg=BG_GLASS, padx=padx, pady=pady, **kw)
    tk.Frame(banner, bg=color, width=4).pack(side="left", fill="y", padx=(0,16))
    return banner
