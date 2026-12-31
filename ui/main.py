import os
import sys

# Make the project root (parent of ui/) importable so `database` and `models` resolve.
_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _PROJECT_ROOT not in sys.path:
    sys.path.insert(0, _PROJECT_ROOT)

import tkinter as tk
from tkinter import messagebox
import matplotlib
matplotlib.use("TkAgg")
import matplotlib.pyplot as plt

# Shared theme (colours + helpers)
from pages import theme
from pages.theme import BG_MAIN, BG_SIDE, BG_CARD, ACCENT, TEXT_PRI, TEXT_SEC, GLOW

# Pages
from pages.auth import AuthWindow
from pages.dashboard import DashboardPage
from pages.my_plants import MyPlantsPage
from pages.history import HistoryPage
from pages.detection import DetectionPage
from pages.recommendation import RecommendationSystemPage
from pages.growth import GrowthPage
from pages.settings import SettingsPage
from pages.soba3d import Soba3DPage
from pages.sidebar import ShellMixin
from pages.widgets import enable_mousewheel

# Navigation
NAV_ORDER = [
    ("📊", "Dashboard"),
    ("🪴", "My Plants"),
    ("📅", "History"),
    ("🔬", "Detection"),
    ("💡", "Recommendation"),
    ("📈", "Growth"),
    ("⚙", "Settings"),
    ("🏠", "3D Room"),
]
PAGE_CLASSES = {
    "Dashboard":      DashboardPage,
    "My Plants":      MyPlantsPage,
    "History":        HistoryPage,
    "Detection":      DetectionPage,
    "Recommendation": RecommendationSystemPage,
    "Growth":         GrowthPage,
    "Settings":       SettingsPage,
    "3D Room":        Soba3DPage,
}


# Main app window
class PlantMonitor(ShellMixin, tk.Tk):
    NAV_ORDER = NAV_ORDER

    def __init__(self, username="Anastasija"):
        super().__init__()
        self.username = username
        self.title("Plant Monitor")
        self.geometry("1150x700")
        self.configure(bg=BG_MAIN)
        self.resizable(True, True)
        self._is_fullscreen = False
        if os.environ.get("PLANT_MAXIMIZED") == "1":   # fill the virtual screen in Docker
            self.attributes("-zoomed", True)

        self.f_title = ("Segoe UI",13,"bold")
        self.f_body  = ("Segoe UI",9)
        self.f_small = ("Segoe UI",8)
        self.f_label = ("Segoe UI",9,"bold")

        self._nav_buttons  = []
        self._pages        = {}
        self._current_page = None

        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.bind("<F11>", lambda e: self._toggle_fullscreen())
        enable_mousewheel(self)

        self._build_shell()
        self._register_pages()
        self._show_page("Dashboard")

    def _on_close(self):
        plt.close("all"); self.destroy(); os._exit(0)

    def _toggle_fullscreen(self, event=None):
        self._is_fullscreen = not self._is_fullscreen
        self.attributes("-fullscreen", self._is_fullscreen)
        self._fs_btn_lbl.config(text="⊡" if self._is_fullscreen else "⛶")

    def _build_shell(self):
        self.sidebar = tk.Frame(self, bg=BG_SIDE, width=220)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)
        self._build_sidebar(self.sidebar)
        self.content_area = tk.Frame(self, bg=BG_MAIN)
        self.content_area.pack(side="left", fill="both", expand=True)
        right = tk.Frame(self, bg=BG_SIDE, width=230)
        right.pack(side="right", fill="y")
        right.pack_propagate(False)
        self._build_right(right)

    def _register_pages(self):
        for name, cls in PAGE_CLASSES.items():
            page = cls(self.content_area, self)
            page.place(relx=0, rely=0, relwidth=1, relheight=1)
            self._pages[name] = page

    def _show_page(self, name):
        self._current_page_name = name
        if self._current_page: self._current_page.lower()
        page = self._pages.get(name)
        if page:
            page.lift()
            self._current_page = page
        for entry in self._nav_buttons:
            match = entry["label"] == name
            entry["row"].configure(bg=BG_CARD if match else BG_SIDE)
            entry["bar"].configure(bg=ACCENT  if match else BG_SIDE)
            entry["right"].configure(bg=GLOW  if match else BG_SIDE)
            entry["lbl"].configure(bg=BG_CARD if match else BG_SIDE,
                                   fg=TEXT_PRI if match else TEXT_SEC)
            entry["icon"].configure(bg=BG_CARD if match else BG_SIDE,
                                    fg=TEXT_PRI if match else TEXT_SEC)

    def _toggle_theme(self):
        new_mode = "light" if theme.CURRENT_MODE == "dark" else "dark"
        theme.apply_mode(new_mode)
        self._rebuild_theme()

    def _rebuild_theme(self):
        current = getattr(self, "_current_page_name", "Dashboard")
        plt.close("all")
        for w in self.winfo_children():
            w.destroy()
        self.configure(bg=theme.BG_MAIN)
        self._nav_buttons = []
        self._pages = {}
        self._current_page = None
        self._build_shell()
        self._register_pages()
        self._show_page(current)

    def _do_logout(self):
        if messagebox.askyesno("Sign Out", "Are you sure you want to sign out?"):
            plt.close("all")
            self.destroy()
            auth = AuthWindow()
            auth.mainloop()
            if auth.logged_in_user:
                app = PlantMonitor(auth.logged_in_user)
                app.mainloop()

# Entry point
if __name__ == "__main__":
    auth = AuthWindow()
    auth.mainloop()
    if auth.logged_in_user:
        app = PlantMonitor(auth.logged_in_user)
        app.mainloop()