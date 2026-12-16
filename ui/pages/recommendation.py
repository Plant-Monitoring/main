import tkinter as tk
from tkinter import filedialog, messagebox
import os
from soba3d.stanje import stanje

from .theme import (
    BG_MAIN, BG_CARD, BG_CARD2, BG_GLASS, ACCENT, ACCENT2, BLUE, RED, YELLOW, TEXT_PRI,
    TEXT_SEC, TEXT_MUT, BORDER, ON_ACCENT,
)
from .widgets import (
    GreenSlider, BasePage, button, scroll_area, bar_card, side_panel, message_card, bar_entry, segmented, clear,
)
from database.plants import df_plants as _df_plants, PANDAS_OK
from models.recommendation import recommend_plants, analyze_environment_file

PLANT_EMOJIS = {
    "Monstera":"🌿","Snake plant":"🪴","Peace lily":"*","Spider plant":"*",
    "Aloe vera":"*","Fiddle leaf fig":"*","Pothos":"*","ZZ plant":"*",
    "Boston fern":"🌿","English ivy":"*","Lavender":"*","Rosemary":"🌱",
    "Basil":"🌿","Orchid":"*","Cactus":"*","Succulent":"*",
    "Rubber plant":"🌳","Dracaena":"*","Philodendron":"*","Calathea":"*",
    "Jade plant":"*","Chinese money plant":"*","Bird of paradise":"*",
    "Anthurium":"*","Peperomia":"*","Prayer plant":"*","Tradescantia":"*",
    "String of pearls":"*","String of hearts":"*","Hoya":"*",
    "Parlour palm":"*","Areca palm":"*","Money tree":"*","African violet":"*",
    "Bromeliad":"*","Air plant":"*","Yucca":"*","Bird's nest fern":"*",
    "Maidenhair fern":"🌿","Dieffenbachia":"🌿","Mint":"🍃","Thyme":"🌿",
    "Sage":"🌿","Parsley":"🌿","Chives":"🌿","Lemon balm":"*","Sunflower":"*",
    "Marigold":"*","Geranium":"*","Begonia":"*","Rose":"*","Pansy":"*",
    "Primrose":"*","Cyclamen":"*","Cast iron plant":"🪴","Nerve plant":"🌿",
    "Umbrella plant":"*","Weeping fig":"🌿","Croton":"*","Bamboo palm":"*",
}


class RecommendationSystemPage(BasePage):
    def _build(self):
        outer = tk.Frame(self, bg=BG_MAIN)
        outer.pack(fill="both", expand=True, padx=22, pady=18)

        tk.Label(outer, text="Plant Recommendation", font=("Segoe UI",16,"bold"),
                 bg=BG_MAIN, fg=TEXT_PRI).pack(anchor="w")
        icon_lbl = tk.Label(outer, text="💡", font=("Segoe UI",16), bg=BG_MAIN)
        icon_lbl.pack(anchor="w")
        tk.Label(outer, text="Find the perfect plant using fuzzy matching across care requirements.",
                 font=self.f_small, bg=BG_MAIN, fg=TEXT_SEC).pack(anchor="w", pady=(0,16))

        if not PANDAS_OK:
            tk.Label(outer, text="pandas is required.\nRun: pip install pandas",
                     font=self.f_body, bg=BG_MAIN, fg=RED).pack(pady=40); return

        cols = tk.Frame(outer, bg=BG_MAIN)
        cols.pack(fill="both", expand=True)

        left_inner = side_panel(cols, ACCENT, 330)

        tk.Label(left_inner, text="Your Preferences", font=self.f_title,
                 bg=BG_CARD, fg=TEXT_PRI).pack(anchor="w", pady=(0,14))

        def slider_row(parent, label, from_, to, resolution, default):
            row = tk.Frame(parent, bg=BG_CARD)
            row.pack(fill="x", pady=(0,12))
            header = tk.Frame(row, bg=BG_CARD); header.pack(fill="x")
            tk.Label(header, text=label, font=self.f_small, bg=BG_CARD, fg=TEXT_SEC).pack(side="left")
            val_var = tk.DoubleVar(value=default)
            val_lbl = tk.Label(header, textvariable=val_var, font=("Segoe UI",9,"bold"),
                               bg=BG_CARD, fg=ACCENT, width=5)
            val_lbl.pack(side="right")
            scale_frame = tk.Frame(row, bg=BG_CARD); scale_frame.pack(fill="x", pady=(4,0))
            scale = GreenSlider(scale_frame, from_=from_, to=to,
                                variable=val_var, resolution=resolution, length=260)
            scale.pack(fill="x")
            minmax = tk.Frame(row, bg=BG_CARD); minmax.pack(fill="x")
            tk.Label(minmax, text=str(from_), font=("Segoe UI",7), bg=BG_CARD, fg=TEXT_MUT).pack(side="left")
            tk.Label(minmax, text=str(to),   font=("Segoe UI",7), bg=BG_CARD, fg=TEXT_MUT).pack(side="right")
            return val_var

        self._water_var    = slider_row(left_inner, "Water needs (1–10)", 1, 10, 0.5, 5)
        self._sunlight_var = slider_row(left_inner, "Sunlight (1–10)",    1, 10, 0.5, 6)
        self._temp_var     = slider_row(left_inner, "Temperature (°C)",  10, 40, 0.5, 22)

        # ----- File import for light / temperature (overrides sliders) -----
        file_frame = tk.Frame(left_inner, bg=BG_CARD)
        file_frame.pack(fill="x", pady=(4, 0))
        tk.Label(file_frame, text="Or load from light data file:",
                 font=self.f_small, bg=BG_CARD, fg=TEXT_SEC).pack(anchor="w")
        btn_row = tk.Frame(file_frame, bg=BG_CARD); btn_row.pack(fill="x", pady=(4,0))
        button(btn_row, "📂 Choose File", self._load_light_file, ACCENT, ACCENT2,
               padx=12, pady=5).pack(side="left")
        self._file_info_var = tk.StringVar(value="")
        tk.Label(btn_row, textvariable=self._file_info_var,
                 font=("Segoe UI",8), bg=BG_CARD, fg=TEXT_MUT,
                 wraplength=200, justify="left").pack(side="left", padx=(8,0))
        # ------------------------------------------------------------------

        tk.Frame(left_inner, bg=BORDER, height=1).pack(fill="x", pady=(8,10))

        # Space selector
        space_row_outer = tk.Frame(left_inner, bg=BG_CARD)
        space_row_outer.pack(fill="x", pady=(0,10))
        tk.Label(space_row_outer, text="Space", font=self.f_small, bg=BG_CARD, fg=TEXT_SEC).pack(anchor="w", pady=(0,6))
        self._space_var = tk.StringVar(value="any")
        space_btn_row   = tk.Frame(space_row_outer, bg=BG_CARD)
        space_btn_row.pack(fill="x")
        segmented(space_btn_row, [("any","Any"),("flat","Flat"),("garden","Garden")],
                  self._space_var, padx=14, pady=5, gap=6)

        # Toggles
        toggles_row = tk.Frame(left_inner, bg=BG_CARD)
        toggles_row.pack(fill="x", pady=(0,10))
        self._pet_var = tk.BooleanVar(value=False)
        self._allergy_var = tk.BooleanVar(value=False)

        def toggle_row_widget(parent, label, var):
            row = tk.Frame(parent, bg=BG_CARD); row.pack(fill="x", pady=(0,6))
            tk.Label(row, text=label, font=self.f_small, bg=BG_CARD, fg=TEXT_SEC).pack(side="left")
            lbl = tk.Label(row, text="  OFF", font=self.f_small, bg=BG_GLASS,
                           fg=TEXT_MUT, padx=10, pady=4, cursor="hand2")
            lbl.pack(side="right")
            def toggle(e, v=var, l=lbl):
                v.set(not v.get())
                l.config(text="ON  " if v.get() else "  OFF",
                         fg=ACCENT if v.get() else TEXT_MUT,
                         bg=BG_CARD2 if v.get() else BG_GLASS)
            lbl.bind("<Button-1>", toggle)

        toggle_row_widget(toggles_row, "Pet safe only",       self._pet_var)
        toggle_row_widget(toggles_row, "No pollen allergies", self._allergy_var)

        tk.Frame(left_inner, bg=BORDER, height=1).pack(fill="x", pady=(4,10))

        tk.Label(left_inner, text="Existing plants (comma separated)",
                 font=self.f_small, bg=BG_CARD, fg=TEXT_SEC).pack(anchor="w", pady=(0,4))
        self._existing_var = tk.StringVar()
        existing_frame, _ = bar_entry(left_inner, ACCENT,
                                      {"fill": "x", "expand": True, "ipady": 7, "padx": (8,8)},
                                      textvariable=self._existing_var)
        existing_frame.pack(fill="x")

        button(left_inner, "Find Plants", self._run_search, ACCENT, ACCENT2,
               font=("Segoe UI",10,"bold"), label_pady=10).pack(fill="x", pady=(14,0))

        right = tk.Frame(cols, bg=BG_MAIN)
        right.pack(side="left", fill="both", expand=True)
        tk.Label(right, text="Top Matches", font=self.f_title,
                 bg=BG_MAIN, fg=TEXT_PRI).pack(anchor="w", pady=(0,10))
        self._results_frame = tk.Frame(right, bg=BG_MAIN)
        self._results_frame.pack(fill="both", expand=True)
        self._show_finder_empty()

    def _load_light_file(self):
        """Let the user pick a .bin or .npz file and update sunlight / temp sliders."""
        path = filedialog.askopenfilename(
            title="Select Light Data File",
            filetypes=[("Binary/NumPy files", "*.bin *.npz"), ("All files", "*.*")]
        )
        if not path:
            return
        try:
            env = analyze_environment_file(path)
            # Update sliders – values will be clamped to their ranges automatically
            self._sunlight_var.set(env["sunlight"])
            if env["temp"] is not None:
                self._temp_var.set(env["temp"])
            # Show what was loaded
            temp_str = f"{env['temp']}°C" if env["temp"] is not None else "—"
            self._file_info_var.set(
                f"✔ {os.path.basename(path)}\nLight: {env['sunlight']:.1f}  Temp: {temp_str}"
            )
        except Exception as e:
            messagebox.showerror("File Error", f"Could not read file:\n{e}")

    def _show_finder_empty(self):
        clear(self._results_frame)
        container = message_card(self._results_frame, ACCENT)
        tk.Label(container, text="🌱", font=("Segoe UI",40), bg=BG_CARD).pack(pady=(0,8))
        tk.Label(container, text="Set your preferences and click Find Plants.",
                 font=self.f_body, bg=BG_CARD, fg=TEXT_SEC, justify="center").pack()

    def _run_search(self):
        clear(self._results_frame)
        user_prefs = {
            "water":    self._water_var.get(),
            "sunlight": self._sunlight_var.get(),
            "temp":     self._temp_var.get(),
            "pet_safe": True if self._pet_var.get() else None,
            "space":    self._space_var.get() if self._space_var.get() != "any" else None,
            "allergy_concern": True if self._allergy_var.get() else None,
        }
        raw = self._existing_var.get().strip()
        user_prefs["existing_plants"] = [p.strip() for p in raw.split(",") if p.strip()] if raw else []

        try: results = recommend_plants(user_prefs, top_n=5)
        except Exception as ex:
            tk.Label(self._results_frame, text=f"Error: {ex}", font=self.f_body, bg=BG_MAIN, fg=RED).pack(pady=20); return

        # Pošalji rezultate u 3D sobu — polica sa top 5 biljaka
        try:
            stanje.oddaj("priporocila", {"items": results, "prefs": user_prefs})
        except Exception as ex:
            print(f"[recommendation] 3D soba nije dostupna: {ex}")
            
        if not results:
            container = tk.Frame(self._results_frame, bg=BG_CARD, padx=20, pady=30)
            container.pack(fill="both", expand=True)
            tk.Label(container, text="No plants matched your criteria.",
                     font=self.f_body, bg=BG_CARD, fg=TEXT_SEC).pack(pady=20)
            return

        medal_colors = [ACCENT, BLUE, YELLOW, TEXT_SEC, TEXT_SEC]

        _, scroll_frame = scroll_area(self._results_frame, BG_MAIN)

        for rank, (name, score) in enumerate(results, 1):
            pct   = int(score*100)
            emoji = PLANT_EMOJIS.get(name, "🌱")
            mc    = medal_colors[rank-1]

            card, inner = bar_card(scroll_frame, mc)
            card.pack(fill="x", pady=(0,10))

            top = tk.Frame(inner, bg=BG_CARD); top.pack(fill="x")
            left_info = tk.Frame(top, bg=BG_CARD); left_info.pack(side="left", fill="both", expand=True)

            rank_row = tk.Frame(left_info, bg=BG_CARD); rank_row.pack(anchor="w")
            tk.Label(rank_row, text=f" {rank} ", font=("Segoe UI",9,"bold"),
                     bg=mc, fg=ON_ACCENT, padx=4, pady=1).pack(side="left", padx=(0,6))
            tk.Label(rank_row, text=emoji, font=("Segoe UI",13), bg=BG_CARD).pack(side="left", padx=(0,4))
            tk.Label(rank_row, text=name, font=self.f_title, bg=BG_CARD, fg=TEXT_PRI).pack(side="left")

            score_lbl = tk.Label(top, text=f"{pct}%", font=("Segoe UI",20,"bold"),
                                 bg=BG_CARD, fg=mc)
            score_lbl.pack(side="right", padx=(12,0))

            bar_row = tk.Frame(inner, bg=BG_CARD); bar_row.pack(fill="x", pady=(8,4))
            bar_bg  = tk.Frame(bar_row, bg=BG_GLASS, height=6); bar_bg.pack(fill="x")
            bar_bg.update_idletasks()
            bw = bar_bg.winfo_width() or 300
            tk.Frame(bar_bg, bg=mc, width=max(4, int(bw*score)), height=6).place(x=0,y=0)

            try:
                plant_row = _df_plants[_df_plants["name"]==name].iloc[0]
                tags = []
                if plant_row["pet_safe"]:        tags.append(("Pet safe", ACCENT))
                if not plant_row["pollen_allergies"]: tags.append(("Low pollen", BLUE))
                tags.append((f"Water {int(plant_row['water'])}/10",    TEXT_SEC))
                tags.append((f"Light {int(plant_row['sunlight'])}/10", TEXT_SEC))
                tags.append((f"{int(plant_row['temperature'])}C",      TEXT_SEC))
                tags.append((plant_row["space"].capitalize(),          TEXT_MUT))
                tag_row = tk.Frame(inner, bg=BG_CARD); tag_row.pack(anchor="w", pady=(2,0))
                for tag_text, tag_color in tags:
                    tk.Label(tag_row, text=tag_text, font=("Segoe UI",7),
                             bg=BG_GLASS, fg=tag_color, padx=6, pady=2).pack(side="left", padx=(0,4))
            except: pass