# Left navigation sidebar and the right info panel of the main window.
import tkinter as tk

from . import theme
from .theme import (
    BG_SIDE, BG_CARD, BG_CARD2, BG_GLASS, ACCENT, BLUE, RED, YELLOW, TEAL, ORANGE,
    TEXT_PRI, TEXT_SEC, TEXT_MUT, BORDER, GLOW, emoji_font,
)
from .widgets import bind_tree, hover


class ShellMixin:
    """Mixin for PlantMonitor; expects self.username, self.f_body, self.f_small, self._nav_buttons."""

    def _build_sidebar(self, parent):
        # Logo row
        logo_row = tk.Frame(parent, bg=BG_SIDE)
        logo_row.pack(fill="x", padx=10, pady=(16,10))
        logo_inner = tk.Frame(logo_row, bg=BG_GLASS, padx=10, pady=8)
        logo_inner.pack(side="left", fill="x", expand=True)
        tk.Label(logo_inner, text="🌿", font=emoji_font(14), bg=BG_GLASS, fg=ACCENT).pack(side="left")
        tk.Label(logo_inner, text=" Plant Monitor", font=("Segoe UI",11,"bold"),
                 bg=BG_GLASS, fg=TEXT_PRI).pack(side="left")
        fs_btn = tk.Frame(logo_row, bg=BG_CARD2, cursor="hand2", padx=6, pady=6)
        fs_btn.pack(side="right", padx=(6,0))
        self._fs_btn_lbl = tk.Label(fs_btn, text="⛶", font=emoji_font(11),
                                     bg=BG_CARD2, fg=TEXT_SEC, cursor="hand2")
        self._fs_btn_lbl.pack()
        bind_tree(fs_btn, "<Button-1>", lambda e: self._toggle_fullscreen())
        hover(fs_btn, BG_CARD2, BG_CARD)

        # Section divider
        divider_row = tk.Frame(parent, bg=BG_SIDE)
        divider_row.pack(fill="x", padx=12, pady=(2,8))
        tk.Frame(divider_row, bg=BORDER, height=1).pack(fill="x")

        # Nav label
        tk.Label(parent, text="NAVIGATION", font=("Segoe UI",7,"bold"),
                 bg=BG_SIDE, fg=TEXT_MUT).pack(anchor="w", padx=16, pady=(0,4))

        for icon, label in self.NAV_ORDER:
            self._nav_btn(parent, icon, label)

        tk.Frame(parent, bg=BG_SIDE).pack(expand=True)

        # Divider
        tk.Frame(parent, bg=BORDER, height=1).pack(fill="x", padx=12, pady=4)

        # -- Theme toggle (light / dark) --
        if theme.CURRENT_MODE == "dark":
            t_icon, t_text = "☀", "Light Mode"
        else:
            t_icon, t_text = "🌙", "Dark Mode"
        self._side_action(parent, t_icon, t_text, ACCENT, TEXT_PRI, BG_CARD2, self._toggle_theme)
        self._side_action(parent, "⏻", "Sign Out", RED, RED, "#1e1a1a", self._do_logout)

        # Profile
        prof = tk.Frame(parent, bg=BG_GLASS, cursor="hand2")
        prof.pack(fill="x", padx=8, pady=(4,14))
        prof_inner = tk.Frame(prof, bg=BG_GLASS)
        prof_inner.pack(padx=12, pady=10, anchor="w", fill="x")
        avatar = tk.Label(prof_inner, text=self.username[:2].upper(),
                          font=("Segoe UI",9,"bold"), bg="#3d5a80", fg="white",
                          width=3, padx=4, pady=4)
        avatar.pack(side="left")
        info = tk.Frame(prof_inner, bg=BG_GLASS); info.pack(side="left", padx=(8,0))
        tk.Label(info, text=self.username, font=self.f_body, bg=BG_GLASS, fg=TEXT_PRI).pack(anchor="w")
        tk.Label(info, text="Plant Enthusiast", font=("Segoe UI",7), bg=BG_GLASS, fg=ACCENT).pack(anchor="w")
        bind_tree(prof, "<Button-1>", lambda e: self._show_page("Settings"))
        hover(prof, BG_GLASS, BG_CARD)

    def _side_action(self, parent, icon, text, icon_fg, text_fg, hover_bg, command):
        btn = tk.Frame(parent, bg=BG_SIDE, cursor="hand2")
        btn.pack(fill="x", padx=8, pady=(0,2))
        inner = tk.Frame(btn, bg=BG_SIDE)
        inner.pack(pady=6, padx=12, anchor="w")
        tk.Label(inner, text=icon, font=emoji_font(10), bg=BG_SIDE, fg=icon_fg).pack(side="left", padx=(0,8))
        tk.Label(inner, text=text, font=self.f_body, bg=BG_SIDE, fg=text_fg).pack(side="left")
        bind_tree(btn, "<Button-1>", lambda e: command())
        hover(btn, BG_SIDE, hover_bg)

    def _nav_btn(self, parent, icon, label):
        is_active = not self._nav_buttons
        bg_c = BG_CARD  if is_active else BG_SIDE
        fg_c = TEXT_PRI if is_active else TEXT_SEC

        row = tk.Frame(parent, bg=bg_c, cursor="hand2")
        row.pack(fill="x", padx=8, pady=1)

        bar = tk.Frame(row, bg=ACCENT if is_active else bg_c, width=3)
        bar.pack(side="left", fill="y")

        icon_lbl = tk.Label(row, text=icon, font=emoji_font(12),
                            bg=bg_c, fg=fg_c, anchor="w", pady=9, padx=8)
        icon_lbl.pack(side="left")
        lbl = tk.Label(row, text=label, font=self.f_body,
                       bg=bg_c, fg=fg_c, anchor="w", pady=9, padx=2)
        lbl.pack(fill="x")

        right_bar = tk.Frame(row, bg=GLOW if is_active else bg_c, width=3)
        right_bar.pack(side="right", fill="y")

        entry = {"row":row, "bar":bar, "lbl":lbl, "icon":icon_lbl, "right":right_bar, "label":label}
        self._nav_buttons.append(entry)

        def on_click(e, name=label):
            self._show_page(name)

        for w in (row, lbl, bar, icon_lbl, right_bar):
            w.bind("<Button-1>", on_click)
        hover(row, bg_c, BG_CARD2)

    def _build_right(self, parent):
        pad = tk.Frame(parent, bg=BG_SIDE)
        pad.pack(fill="both", expand=True, padx=12, pady=14)

        # Top accent banner
        banner = tk.Frame(pad, bg=BG_GLASS, pady=0)
        banner.pack(fill="x", pady=(0,16))
        tk.Frame(banner, bg=ACCENT, height=3).pack(fill="x")
        banner_inner = tk.Frame(banner, bg=BG_GLASS, padx=14, pady=14)
        banner_inner.pack(fill="x")
        tk.Label(banner_inner, text="Plant Monitor", font=("Segoe UI",11,"bold"),
                 bg=BG_GLASS, fg=TEXT_PRI).pack(anchor="w")
        tk.Label(banner_inner, text="AI-powered care tracking", font=("Segoe UI",7),
                 bg=BG_GLASS, fg=ACCENT).pack(anchor="w")
        tk.Label(banner_inner, text="🌿", font=emoji_font(28), bg=BG_GLASS).pack(anchor="e")

        # Quick links
        tk.Label(pad, text="QUICK ACTIONS", font=("Segoe UI",7,"bold"),
                 bg=BG_SIDE, fg=TEXT_MUT).pack(anchor="w", pady=(0,6))

        for icon_text, label, page, color in [
            ("🪴", "My Plants",      "My Plants",      ACCENT),
            ("🔬", "Detect Health",  "Detection",      BLUE),
            ("💡", "Get Recommendation", "Recommendation", YELLOW),
            ("📅", "View History",   "History",        TEAL),
        ]:
            btn = tk.Frame(pad, bg=BG_GLASS, cursor="hand2")
            btn.pack(fill="x", pady=(0,4))
            tk.Frame(btn, bg=color, width=3).pack(side="left", fill="y")
            inner = tk.Frame(btn, bg=BG_GLASS, padx=10, pady=7)
            inner.pack(side="left", fill="x", expand=True)
            tk.Label(inner, text=icon_text, font=emoji_font(11), bg=BG_GLASS).pack(side="left", padx=(0,6))
            tk.Label(inner, text=label, font=self.f_small, bg=BG_GLASS, fg=TEXT_PRI).pack(side="left")
            tk.Label(inner, text="→", font=("Segoe UI",10), bg=BG_GLASS, fg=color).pack(side="right")
            bind_tree(btn, "<Button-1>", lambda e, p=page: self._show_page(p))
            hover(btn, BG_GLASS, BG_CARD)

        tk.Frame(pad, bg=BORDER, height=1).pack(fill="x", pady=(12,12))

        # System status card
        tk.Label(pad, text="SYSTEM", font=("Segoe UI",7,"bold"),
                 bg=BG_SIDE, fg=TEXT_MUT).pack(anchor="w", pady=(0,6))
        status_card = tk.Frame(pad, bg=BG_GLASS, padx=12, pady=10)
        status_card.pack(fill="x")
        for dot_color, label in [(ACCENT,"CNN Engine Ready"),(BLUE,"Data Layer Active"),(ORANGE,"Growth API Offline")]:
            row = tk.Frame(status_card, bg=BG_GLASS); row.pack(fill="x", pady=2)
            tk.Label(row, text="⬤", font=emoji_font(8), bg=BG_GLASS, fg=dot_color).pack(side="left")
            tk.Label(row, text=f"  {label}", font=("Segoe UI",7), bg=BG_GLASS, fg=TEXT_SEC).pack(side="left")
