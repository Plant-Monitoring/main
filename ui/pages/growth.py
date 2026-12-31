import json
import threading
import tkinter as tk
from tkinter import messagebox

from .theme import (
    BG_MAIN, BG_CARD, BG_GLASS, ACCENT, RED, YELLOW, TEAL, TEXT_PRI, TEXT_SEC, TEXT_MUT,
    BORDER,
)
from models.detection import API_URL
from .widgets import (
    BasePage, button, bar_card, side_panel, message_card, bar_entry, segmented, clear,
)

# Colours the model can return (index -> name). Mirrors models/growth.COLORS.
# Used for the colour selector and for labelling the predicted colour.
COLORS = ["green", "yellow", "brown", "pale", "black"]


class GrowthPage(BasePage):
    FIELDS = [
        ("days_passed",        "Days passed"),
        ("avg_direct_light",   "Avg direct light (hrs)"),
        ("avg_indirect_light", "Avg indirect light (hrs)"),
        ("avg_nighttime",      "Avg nighttime (hrs)"),
        ("avg_temp",           "Avg temperature (C)"),
        ("min_temp",           "Min temperature (C)"),
        ("max_temp",           "Max temperature (C)"),
        ("times_watered",      "Times watered"),
        ("initial_height",     "Initial height (cm)"),
    ]
    COLORS = COLORS

    def _build(self):
        self._entries   = {}
        self._color_var = tk.StringVar(value="green")

        outer = tk.Frame(self, bg=BG_MAIN)
        outer.pack(fill="both", expand=True, padx=22, pady=18)

        tk.Label(outer, text="Growth Prediction", font=("Segoe UI",16,"bold"),
                 bg=BG_MAIN, fg=TEXT_PRI).pack(anchor="w")
        tk.Label(outer, text="📈", font=("Segoe UI",16), bg=BG_MAIN).pack(anchor="w")
        tk.Label(outer, text="Enter plant conditions and predict height growth using the AI model.",
                 font=self.f_small, bg=BG_MAIN, fg=TEXT_SEC).pack(anchor="w", pady=(0,16))

        cols = tk.Frame(outer, bg=BG_MAIN)
        cols.pack(fill="both", expand=True)

        left_inner = side_panel(cols, TEAL, 370)

        tk.Label(left_inner, text="Plant Conditions", font=self.f_title,
                 bg=BG_CARD, fg=TEXT_PRI).pack(anchor="w", pady=(0,12))

        for key, label in self.FIELDS:
            row = tk.Frame(left_inner, bg=BG_CARD); row.pack(fill="x", pady=(0,8))
            tk.Label(row, text=label, font=self.f_small, bg=BG_CARD,
                     fg=TEXT_SEC, width=22, anchor="w").pack(side="left")
            ef, entry = bar_entry(row, TEAL, {"ipady": 6, "padx": (6,6)}, width=10)
            ef.pack(side="left", padx=(6,0), fill="x", expand=True)
            self._entries[key] = entry

        tk.Frame(left_inner, bg=BORDER, height=1).pack(fill="x", pady=(4,10))
        tk.Label(left_inner, text="Plant colour (before)", font=self.f_small,
                 bg=BG_CARD, fg=TEXT_SEC).pack(anchor="w", pady=(0,6))
        color_row = tk.Frame(left_inner, bg=BG_CARD); color_row.pack(fill="x", pady=(0,12))
        segmented(color_row, [(c, c.capitalize()) for c in self.COLORS], self._color_var,
                  padx=10, pady=4, gap=4)

        api_row = tk.Frame(left_inner, bg=BG_CARD); api_row.pack(fill="x", pady=(0,10))
        tk.Label(api_row, text="API URL", font=self.f_small, bg=BG_CARD, fg=TEXT_SEC).pack(anchor="w", pady=(0,4))
        self._api_url_var = tk.StringVar(value=f"{API_URL}/growth")
        api_frame, _ = bar_entry(api_row, TEAL, {"fill": "x", "expand": True, "ipady": 6, "padx": (6,6)},
                                 textvariable=self._api_url_var)
        api_frame.pack(fill="x")

        button(left_inner, "Predict Growth", self._run_prediction, TEAL, "#1fb3a0",
               font=("Segoe UI",10,"bold"), label_pady=10).pack(fill="x", pady=(14,0))

        right = tk.Frame(cols, bg=BG_MAIN)
        right.pack(side="left", fill="both", expand=True)
        tk.Label(right, text="Prediction Result", font=self.f_title,
                 bg=BG_MAIN, fg=TEXT_PRI).pack(anchor="w", pady=(0,10))
        self._result_frame = tk.Frame(right, bg=BG_MAIN)
        self._result_frame.pack(fill="both", expand=True)
        self._show_empty()

    def _show_empty(self):
        clear(self._result_frame)
        container = message_card(self._result_frame, TEAL)
        tk.Label(container, text="📈", font=("Segoe UI",40), bg=BG_CARD).pack(pady=(0,8))
        tk.Label(container, text="Fill in the plant conditions and click Predict Growth.",
                 font=self.f_body, bg=BG_CARD, fg=TEXT_SEC, justify="center").pack()

    def _show_loading(self):
        clear(self._result_frame)
        container = message_card(self._result_frame, TEAL)
        tk.Label(container, text="Contacting growth model...",
                 font=("Segoe UI",11,"bold"), bg=BG_CARD, fg=TEXT_PRI).pack(pady=(10,8))
        self._loading_lbl = tk.Label(container, text="--  --  --",
                                      font=("Segoe UI",14), bg=BG_CARD, fg=TEAL)
        self._loading_lbl.pack(pady=(12,0))
        self._dot_idx = 0; self._animate()

    def _animate(self):
        patterns = ["--  o  o","o  --  o","o  o  --","o  --  o"]
        try:
            self._loading_lbl.config(text=patterns[self._dot_idx % len(patterns)])
            self._dot_idx += 1
            self._anim_job = self.after(400, self._animate)
        except: pass

    def _run_prediction(self):
        # Import the model lazily so the GUI works even before models/growth.py exists.

        data = {}
        for key, label in self.FIELDS:
            val = self._entries[key].get().strip()
            if not val:
                messagebox.showwarning("Missing Input", f"Please fill in: {label}"); return
            try: data[key] = float(val)
            except ValueError:
                messagebox.showerror("Invalid Input", f"'{label}' must be a number."); return
        color   = self._color_var.get()
        api_url = self._api_url_var.get().strip()
        vector = [1 if c == color else 0 for c in self.COLORS]
        payload = {**data, "color_before": vector}
        if not api_url:
            messagebox.showwarning("Missing API URL", "Please enter the growth API URL."); return
        self._show_loading()
        def _call():
            try:
                import requests as req_lib
                response = req_lib.post(api_url, json=payload, timeout=10)
                if response.status_code == 200:
                    rep = response.json()
                    self.after(0, lambda: self._show_result(rep))
                else:
                    msg = f"Server returned status {response.status_code}.\n{response.text[:200]}"
                    self.after(0, lambda m=msg: self._show_error(m))
            except Exception as ex:
                self.after(0, lambda e=ex: self._show_error(str(e)))
        threading.Thread(target=_call, daemon=True).start()

    def _show_result(self, rep):
        if hasattr(self, "_anim_job"):
            try: self.after_cancel(self._anim_job)
            except: pass
        clear(self._result_frame)
        try:
            color_name = self.COLORS[rep.get("color", 0)] if "color" in rep else "unknown"
        except (IndexError, TypeError):
            color_name = "unknown"
        guess = rep.get("guess", "N/A")

        card, inner = bar_card(self._result_frame, TEAL, padx=20, pady=20)
        card.pack(fill="x", pady=(0,10))

        tk.Label(inner, text="Prediction Complete", font=("Segoe UI",12,"bold"),
                 bg=BG_CARD, fg=TEAL).pack(anchor="w", pady=(0,12))

        height_row = tk.Frame(inner, bg=BG_GLASS, padx=16, pady=14)
        height_row.pack(fill="x", pady=(0,8))
        tk.Label(height_row, text="Predicted height growth", font=self.f_small, bg=BG_GLASS, fg=TEXT_SEC).pack(anchor="w")
        val_row = tk.Frame(height_row, bg=BG_GLASS); val_row.pack(anchor="w")
        tk.Label(val_row, text=f"{guess:.3f}", font=("Segoe UI",30,"bold"), bg=BG_GLASS, fg=TEAL).pack(side="left")
        tk.Label(val_row, text=" cm", font=("Segoe UI",12), bg=BG_GLASS, fg=TEXT_SEC).pack(side="left", pady=(10,0))

        color_row = tk.Frame(inner, bg=BG_GLASS, padx=16, pady=14)
        color_row.pack(fill="x", pady=(0,8))
        tk.Label(color_row, text="Predicted plant colour", font=self.f_small, bg=BG_GLASS, fg=TEXT_SEC).pack(anchor="w")
        color_colors = {"green":ACCENT,"yellow":YELLOW,"brown":"#a0522d","pale":TEXT_SEC,"black":"#888888"}
        tk.Label(color_row, text=color_name.capitalize(),
                 font=("Segoe UI",16,"bold"), bg=BG_GLASS,
                 fg=color_colors.get(color_name, TEXT_PRI)).pack(anchor="w")

        raw_card = tk.Frame(self._result_frame, bg=BG_CARD, padx=16, pady=12)
        raw_card.pack(fill="x")
        tk.Frame(raw_card, bg=BORDER, height=1).pack(fill="x", pady=(0,6))
        tk.Label(raw_card, text="Raw API response", font=("Segoe UI",7,"bold"),
                 bg=BG_CARD, fg=TEXT_MUT).pack(anchor="w", pady=(0,4))
        raw_txt = tk.Text(raw_card, bg=BG_GLASS, fg=TEXT_SEC, font=("Courier",8),
                          relief="flat", height=6, state="normal")
        raw_txt.insert("end", json.dumps(rep, indent=2))
        raw_txt.config(state="disabled")
        raw_txt.pack(fill="x")

        button(self._result_frame, "Predict Again", self._run_prediction, BG_GLASS, BG_CARD,
               fg=TEAL, padx=14, pady=8).pack(anchor="e", pady=(10,0))

    def _show_error(self, msg):
        if hasattr(self, "_anim_job"):
            try: self.after_cancel(self._anim_job)
            except: pass
        clear(self._result_frame)
        card, inner = bar_card(self._result_frame, RED, padx=20, pady=20)
        card.pack(fill="both", expand=True)
        tk.Label(inner, text="Prediction Failed", font=("Segoe UI",12,"bold"),
                 bg=BG_CARD, fg=RED).pack(pady=(0,8))
        tk.Label(inner, text=msg, font=self.f_body, bg=BG_CARD, fg=TEXT_SEC,
                 wraplength=400, justify="center").pack(pady=(0,12))
        button(inner, "Try Again", self._run_prediction, BG_GLASS, BG_CARD, fg=TEAL, padx=14, pady=8).pack()