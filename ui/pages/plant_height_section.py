# Dashboard section: estimate plant height from a photo (colour or edge model).
import os
import threading
import tkinter as tk
from tkinter import messagebox, filedialog

import matplotlib.pyplot as plt

from .theme import BG_CARD, BG_GLASS, ACCENT, BLUE, BLUE2, RED, PURPLE, TEAL, TEXT_PRI, TEXT_SEC
from .widgets import button, bar_entry
from . import charts
from models.plant_height import measure_plant_height_color, measure_plant_height_edge


class PlantHeightSection:
    """Mixin for DashboardPage; all state lives in self._ph_* attributes."""

    def _build_plant_height(self, parent):
        self._ph_image_path = None
        self._ph_file_var   = tk.StringVar(value="No image selected")
        self._ph_result_var = tk.StringVar(value="")
        self._ph_pot_var    = tk.StringVar(value="9.0")
        self._ph_fig        = None
        self._ph_fig_canvas = None

        ph_outer = tk.Frame(parent, bg=BG_CARD, padx=0, pady=0)
        ph_outer.pack(fill="x", padx=22, pady=(14,0))
        tk.Frame(ph_outer, bg=TEAL, height=3).pack(fill="x")

        head = tk.Frame(ph_outer, bg=BG_CARD, padx=16, pady=10)
        head.pack(fill="x")
        tk.Label(head, text="Plant Height", font=self.f_title, bg=BG_CARD, fg=TEXT_PRI).pack(side="left")
        tk.Label(head, text="📏", font=("Segoe UI",12), bg=BG_CARD).pack(side="left", padx=(6,0))
        tk.Label(head, text="cm", font=("Segoe UI",8), bg=BG_GLASS, fg=TEAL, padx=8, pady=3).pack(side="right")

        body = tk.Frame(ph_outer, bg=BG_CARD, padx=16, pady=0)
        body.pack(fill="x", pady=(0,14))
        tk.Label(body, text="Upload a plant photo, then estimate its height with one of the two models.",
                 font=self.f_small, bg=BG_CARD, fg=TEXT_SEC).pack(anchor="w", pady=(0,10))

        # Row 1: upload + filename + pot height
        row1 = tk.Frame(body, bg=BG_CARD); row1.pack(fill="x")
        button(row1, "📷  Upload Photo", self._ph_upload, BLUE, BLUE2, padx=14, pady=7).pack(side="left")
        tk.Label(row1, textvariable=self._ph_file_var, font=self.f_small,
                 bg=BG_CARD, fg=TEXT_SEC).pack(side="left", padx=(12,0))

        pot_frame = tk.Frame(row1, bg=BG_CARD); pot_frame.pack(side="right")
        tk.Label(pot_frame, text="Pot height (cm):", font=self.f_small,
                 bg=BG_CARD, fg=TEXT_SEC).pack(side="left", padx=(0,6))
        pot_box, _ = bar_entry(pot_frame, TEAL, {"ipady": 5, "padx": (6,6)},
                               textvariable=self._ph_pot_var, width=6)
        pot_box.pack(side="left")

        # Row 2: model choice buttons
        row2 = tk.Frame(body, bg=BG_CARD); row2.pack(fill="x", pady=(10,0))
        tk.Label(row2, text="Choose a model:", font=self.f_small, bg=BG_CARD, fg=TEXT_SEC).pack(side="left", padx=(0,8))
        button(row2, "Model 1 · Colour", lambda: self._ph_measure("color"), TEAL, "#1fb3a0",
               padx=14, pady=6).pack(side="left", padx=(0,8))
        button(row2, "Model 2 · Edge", lambda: self._ph_measure("edge"), PURPLE, "#8b6ee8",
               padx=14, pady=6).pack(side="left")

        # Result text and the annotated image (filled in after a measurement)
        self._ph_result_lbl = tk.Label(body, textvariable=self._ph_result_var,
                                        font=("Segoe UI",13,"bold"), bg=BG_CARD, fg=TEAL,
                                        wraplength=720, justify="left")
        self._ph_result_lbl.pack(anchor="w", pady=(12,0))
        self._ph_image_frame = tk.Frame(body, bg=BG_CARD)
        self._ph_image_frame.pack(fill="x", pady=(10,0))

    def _ph_upload(self):
        path = filedialog.askopenfilename(
            title="Select Plant Photo",
            filetypes=[("Image files","*.jpg *.jpeg *.png *.webp *.bmp"),("All files","*.*")])
        if not path: return
        self._ph_image_path = path
        self._ph_file_var.set(f"  {os.path.basename(path)}")
        self._ph_result_var.set("")

    def _ph_measure(self, method):
        if not self._ph_image_path:
            messagebox.showwarning("No Photo", "Please upload a plant photo first."); return
        if not os.path.exists(self._ph_image_path):
            messagebox.showerror("File Missing", "The selected photo no longer exists."); return
        try:
            pot_cm = float(self._ph_pot_var.get())
            if pot_cm <= 0: raise ValueError
        except ValueError:
            messagebox.showerror("Invalid Pot Height", "Pot height must be a positive number."); return

        label = "Colour model" if method == "color" else "Edge model"
        measure = measure_plant_height_color if method == "color" else measure_plant_height_edge
        self._ph_result_lbl.config(fg=TEAL)
        self._ph_result_var.set(f"Measuring with the {label}…")

        def _run():
            try:
                result = measure(self._ph_image_path, pot_height_cm=pot_cm)
                self.after(0, lambda: self._ph_show(result, label))
            except Exception as ex:
                self.after(0, lambda e=ex: self._ph_error(str(e)))
        threading.Thread(target=_run, daemon=True).start()

    def _ph_clear_image(self):
        if self._ph_fig_canvas is not None:
            try: self._ph_fig_canvas.get_tk_widget().destroy()
            except Exception: pass
            self._ph_fig_canvas = None
        if self._ph_fig is not None:
            try: plt.close(self._ph_fig)
            except Exception: pass
            self._ph_fig = None

    def _ph_show(self, result, label):
        self._ph_result_lbl.config(fg=ACCENT)
        self._ph_result_var.set(f"🌱  Estimated height: {result.get('height_cm', 0.0):.2f} cm    ({label})")
        self._ph_clear_image()
        if result.get("image") is not None:
            self._ph_fig, self._ph_fig_canvas = charts.height_chart(self._ph_image_frame, result, label)

    def _ph_error(self, msg):
        self._ph_clear_image()
        self._ph_result_lbl.config(fg=RED)
        self._ph_result_var.set(f"⚠  {msg}")
