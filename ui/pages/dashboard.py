import os
import datetime
import tkinter as tk
from tkinter import messagebox, filedialog

import numpy as np
import matplotlib.pyplot as plt

from .theme import (
    BG_MAIN, BG_CARD, BG_CARD2, BG_GLASS, ACCENT, ACCENT2, BLUE, ORANGE,
    TEXT_PRI, TEXT_SEC, TEXT_MUT, ON_ACCENT,
)
from .widgets import bind_tree, hover, BasePage, scroll_area, bar_card, stripe_banner
from .storage import _load_history_db, _save_history_db, _prune_old_entries
from .plant_height_section import PlantHeightSection
from . import charts


class DashboardPage(PlantHeightSection, BasePage):
    def _build(self):
        self._chart_canvas = None
        self._data = []
        self._file_label_var = tk.StringVar(value="")
        self.avg_var = tk.StringVar(value="—")
        self.max_var = tk.StringVar(value="—")
        self.min_var = tk.StringVar(value="—")

        outer_canvas, pad = scroll_area(self, wheel=True)
        pad.bind("<MouseWheel>", lambda e: outer_canvas.yview_scroll(-1*(e.delta//120),"units"))

        self._build_hero(pad)
        self._file_name_lbl = tk.Label(pad, textvariable=self._file_label_var,
                                        font=self.f_small, bg=BG_MAIN, fg=ACCENT)
        self._file_name_lbl.pack(anchor="e", padx=22, pady=(4,0))
        self._build_stats(pad)
        self._build_chart_card(pad)
        self._build_plant_height(pad)
        self._build_add_teaser(pad)

    def _build_hero(self, pad):
        hero = stripe_banner(pad, ACCENT)
        hero.pack(fill="x", padx=22, pady=(18,0))
        hero_text = tk.Frame(hero, bg=BG_GLASS)
        hero_text.pack(side="left", fill="both", expand=True)
        tk.Label(hero_text, text=f"Good day, {self.app.username}",
                 font=("Segoe UI", 18, "bold"), bg=BG_GLASS, fg=TEXT_PRI).pack(anchor="w")
        tk.Label(hero_text, text="Upload a light data file (.bin or .npz) to visualise your plant's readings.",
                 font=self.f_small, bg=BG_GLASS, fg=TEXT_SEC).pack(anchor="w", pady=(2,0))
        file_btn = tk.Frame(hero, bg=ACCENT, cursor="hand2", padx=16, pady=0)
        file_btn.pack(side="right", fill="y")
        tk.Label(file_btn, text="📂", font=("Segoe UI",12), bg=ACCENT, fg=ON_ACCENT).pack()
        tk.Label(file_btn, text="ADD FILE", font=("Segoe UI",8,"bold"), bg=ACCENT, fg=ON_ACCENT).pack()
        bind_tree(file_btn, "<Button-1>", lambda e: self._load_file())
        hover(file_btn, ACCENT, ACCENT2)

    def _build_stats(self, pad):
        stats_row = tk.Frame(pad, bg=BG_MAIN)
        stats_row.pack(fill="x", padx=22, pady=(14,0))
        for tag, var, color, desc in [
            ("AVG", self.avg_var, BLUE,   "Average intensity"),
            ("MAX", self.max_var, ACCENT, "Peak reading"),
            ("MIN", self.min_var, ORANGE, "Lowest reading"),
        ]:
            sc, inner = bar_card(stats_row, color)
            sc.pack(side="left", padx=(0,10), fill="x", expand=True)
            tk.Label(inner, text=tag, font=("Segoe UI",7,"bold"), bg=BG_CARD, fg=color).pack(anchor="w")
            val_row = tk.Frame(inner, bg=BG_CARD)
            val_row.pack(anchor="w", pady=(2,0))
            tk.Label(val_row, textvariable=var, font=("Segoe UI",26,"bold"),
                     bg=BG_CARD, fg=TEXT_PRI).pack(side="left")
            tk.Label(val_row, text="lx", font=("Segoe UI",9), bg=BG_CARD,
                     fg=TEXT_SEC).pack(side="left", padx=(4,0), pady=(8,0))
            tk.Label(inner, text=desc, font=("Segoe UI",7), bg=BG_CARD, fg=TEXT_MUT).pack(anchor="w")

    def _build_chart_card(self, pad):
        chart_outer = tk.Frame(pad, bg=BG_CARD, padx=0, pady=0)
        chart_outer.pack(fill="x", padx=22, pady=(14,0))
        tk.Frame(chart_outer, bg=BLUE, height=3).pack(fill="x")
        chart_header = tk.Frame(chart_outer, bg=BG_CARD, padx=16, pady=10)
        chart_header.pack(fill="x")
        tk.Label(chart_header, text="Light Intensity Over Time", font=self.f_title,
                 bg=BG_CARD, fg=TEXT_PRI).pack(side="left")
        tk.Label(chart_header, text="lux", font=("Segoe UI",8),
                 bg=BG_GLASS, fg=BLUE, padx=8, pady=3).pack(side="right")

        self._placeholder_frame = tk.Frame(chart_outer, bg=BG_CARD, height=220)
        self._placeholder_frame.pack(fill="x")
        self._placeholder_frame.pack_propagate(False)
        tk.Label(self._placeholder_frame,
                 text="No data loaded\n\nClick  ADD FILE  above to load a .bin or .npz file",
                 font=self.f_body, bg=BG_CARD, fg=TEXT_MUT, justify="center").place(relx=0.5, rely=0.5, anchor="center")

        self.chart_frame = tk.Frame(chart_outer, bg=BG_CARD)
        self.chart_frame.pack(fill="both", expand=True)

    def _build_add_teaser(self, pad):
        add_card = stripe_banner(pad, ACCENT, pady=18, cursor="hand2")
        add_card.pack(fill="x", padx=22, pady=(14,22))
        txt = tk.Frame(add_card, bg=BG_GLASS)
        txt.pack(side="left", fill="both", expand=True)
        tk.Label(txt, text="Expand your collection", font=("Segoe UI",11,"bold"),
                 bg=BG_GLASS, fg=TEXT_PRI).pack(anchor="w")
        tk.Label(txt, text="Navigate to My Plants to add and monitor new plants.",
                 font=self.f_small, bg=BG_GLASS, fg=TEXT_SEC).pack(anchor="w")
        tk.Label(add_card, text="→", font=("Segoe UI",20), bg=BG_GLASS, fg=ACCENT).pack(side="right")
        bind_tree(add_card, "<Button-1>", lambda e: self.app._show_page("My Plants"))
        hover(add_card, BG_GLASS, BG_CARD2)

    # Light-data file handling
    def _load_file(self):
        path = filedialog.askopenfilename(
            title="Open Light Data File",
            filetypes=[("Binary/NumPy files", "*.bin *.npz"), ("All files", "*.*")]
        )
        if not path: return
        data = []
        ext = os.path.splitext(path)[1].lower()
        try:
            if ext == ".npz":
                loaded = np.load(path, allow_pickle=True)
                for key in loaded.files:
                    arr = loaded[key].flatten()
                    data.extend([float(v) for v in arr if np.isfinite(v)])
            elif ext == ".bin":
                raw = np.fromfile(path, dtype=np.float32)
                data = [float(v) for v in raw if np.isfinite(v)]
            else:
                messagebox.showerror("Unsupported Format", "Please select a .bin or .npz file.")
                return
        except Exception as ex:
            messagebox.showerror("File Error", f"Unable to read file:\n{ex}"); return
        if not data:
            messagebox.showwarning("No Data", "No numeric values were found in the file."); return
        self._data = data
        fname = os.path.basename(path)
        self._file_label_var.set(f"  Loaded: {fname}  ({len(data):,} values)")

        # Save to history
        entry = {
            "timestamp": datetime.datetime.now().isoformat(),
            "filename":  fname,
            "path":      path,
            "values":    data[:2000],  # cap stored values
        }
        history = _load_history_db()
        history.append(entry)
        history = _prune_old_entries(history, days=10)
        _save_history_db(history)

        self._update_stats()
        self._draw_chart()
        # Refresh history page if it exists
        if hasattr(self.app, "_pages") and "History" in self.app._pages:
            self.app._pages["History"].refresh()

    def _update_stats(self):
        d = self._data
        if not d: return
        self.avg_var.set(f"{sum(d)/len(d):.0f}")
        self.max_var.set(f"{max(d):.0f}")
        self.min_var.set(f"{min(d):.0f}")

    def refresh(self):
        if not self._data:
            self.avg_var.set("—"); self.max_var.set("—"); self.min_var.set("—")

    def _draw_chart(self):
        if self._chart_canvas:
            self._chart_canvas.get_tk_widget().destroy()
            plt.close("all")
        self._placeholder_frame.pack_forget()
        self._chart_canvas = charts.light_chart(self.chart_frame, self._data)
