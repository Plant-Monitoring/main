import os
import datetime
import tkinter as tk
from tkinter import messagebox, filedialog

import numpy as np

from .theme import (
    BG_MAIN, BG_CARD, BG_CARD2, BG_GLASS, ACCENT, ACCENT2, BLUE, BLUE2, ORANGE,
    TEXT_PRI, TEXT_SEC, TEXT_MUT, ON_ACCENT,
)
from .widgets import bind_tree, hover, BasePage, scroll_area, bar_card, stripe_banner
from .storage import _load_history_db, _save_history_db, _prune_old_entries
from .plant_height_section import PlantHeightSection
from . import charts
from models.serial_sensor import SerialSensor


class DashboardPage(PlantHeightSection, BasePage):
    def _build(self):
        self._chart_canvas = None
        self._data = []

        # Live STM32 reading
        self._sensor = None
        self._sensor_job = None
        self._sensor_drawn = 0
        self._unit_var = tk.StringVar(value="lx")
        self.bind("<Destroy>", self._on_destroy)

        self._file_label_var = tk.StringVar(value="")
        self.avg_var = tk.StringVar(value="—")
        self.max_var = tk.StringVar(value="—")
        self.min_var = tk.StringVar(value="—")

        _, pad = scroll_area(self)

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
        tk.Label(hero_text, text="Upload a light data file (.bin or .npz) or read the STM32 sensor live.",
                 font=self.f_small, bg=BG_GLASS, fg=TEXT_SEC).pack(anchor="w", pady=(2,0))
        file_btn = tk.Frame(hero, bg=ACCENT, cursor="hand2", padx=16, pady=0)
        file_btn.pack(side="right", fill="y")
        tk.Label(file_btn, text="📂", font=("Segoe UI",12), bg=ACCENT, fg=ON_ACCENT).pack()
        tk.Label(file_btn, text="ADD FILE", font=("Segoe UI",8,"bold"), bg=ACCENT, fg=ON_ACCENT).pack()
        bind_tree(file_btn, "<Button-1>", lambda e: self._load_file())
        hover(file_btn, ACCENT, ACCENT2)

        live_btn = tk.Frame(hero, bg=BLUE, cursor="hand2", padx=16, pady=0)
        live_btn.pack(side="right", fill="y", padx=(0,8))
        tk.Label(live_btn, text="📡", font=("Segoe UI",12), bg=BLUE, fg=ON_ACCENT).pack()
        self._live_lbl = tk.Label(live_btn, text="LIVE SENSOR", font=("Segoe UI",8,"bold"),
                                  bg=BLUE, fg=ON_ACCENT)
        self._live_lbl.pack()
        bind_tree(live_btn, "<Button-1>", lambda e: self._toggle_sensor())
        hover(live_btn, BLUE, BLUE2)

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
            tk.Label(val_row, textvariable=self._unit_var, font=("Segoe UI",9), bg=BG_CARD,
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
        tk.Label(chart_header, textvariable=self._unit_var, font=("Segoe UI",8),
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
        self._stop_sensor()
        self._unit_var.set("lx")
        self._data = data
        fname = os.path.basename(path)
        self._file_label_var.set(f"  Loaded: {fname}  ({len(data):,} values)")

        self._save_to_history(fname, path, data)
        self._update_stats()
        self._draw_chart()

    def _save_to_history(self, name, path, values, unit="lx"):
        history = _load_history_db()
        history.append({
            "timestamp": datetime.datetime.now().isoformat(),
            "filename":  name,
            "path":      path,
            "unit":      unit,
            "values":    values[:2000],  # cap stored values
        })
        _save_history_db(_prune_old_entries(history, days=10))
        # Refresh history page if it exists
        if "History" in self.app._pages:
            self.app._pages["History"].refresh()

    # Live STM32 reading
    def _toggle_sensor(self):
        if self._sensor:
            self._stop_sensor()
            return
        self._sensor = SerialSensor().start()
        self._sensor_drawn = 0
        self._live_lbl.config(text="STOP")
        self._poll_sensor()

    def _poll_sensor(self):
        sensor = self._sensor
        text = sensor.status
        if sensor.count:
            text += f"  ·  {sensor.count} readings"
        self._file_label_var.set(f"  STM32: {text}")
        if sensor.count != self._sensor_drawn:
            self._sensor_drawn = sensor.count
            self._data = list(sensor.values.copy())[-300:]
            self._unit_var.set(sensor.unit)
            self._update_stats()
            self._draw_chart()
        self._sensor_job = self.after(1000, self._poll_sensor)

    def _stop_sensor(self):
        """Stop reading and keep the recording in the history."""
        sensor, self._sensor = self._sensor, None
        if sensor is None:
            return
        sensor.stop()
        self.after_cancel(self._sensor_job)
        self._live_lbl.config(text="LIVE SENSOR")
        values = list(sensor.values.copy())
        if values:
            self._file_label_var.set(f"  STM32: stopped  ·  {sensor.count} readings")
            self._save_to_history("STM32 live", "", values, sensor.unit)
        else:
            self._file_label_var.set("")

    def _on_destroy(self, event):
        if event.widget is self and self._sensor:
            self._sensor.stop()
            self.after_cancel(self._sensor_job)
            self._sensor = None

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
        self._placeholder_frame.pack_forget()
        self._chart_canvas = charts.light_chart(
            self.chart_frame, self._data, self._unit_var.get(), self._chart_canvas)
