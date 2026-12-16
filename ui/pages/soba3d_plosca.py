"""Stranska plošča strani "3D Room": čas dneva, jakost svetlobe, kamera in detekcija."""

import tkinter as tk

from . import theme
from .theme import (
    BG_MAIN, BG_CARD, BG_GLASS, ACCENT, TEAL, TEXT_PRI, TEXT_SEC, TEXT_MUT,
)
from .widgets import bind_tree


class StranskaPlosca:
    """Mixin za Soba3DPage."""

    def _zgradi_stransko_plosco(self, starsevski):
        plosca = tk.Frame(starsevski, bg=BG_MAIN, width=250)
        plosca.pack(side="right", fill="y", padx=(14, 0))
        plosca.pack_propagate(False)

        # Kartica: zdravje rastline
        self._section_header(plosca, "Plant health", ACCENT)
        kartica = self._card(plosca)
        kartica.pack(fill="x")

        gumb = tk.Frame(kartica, bg=ACCENT, cursor="hand2", padx=10, pady=8)
        gumb.pack(fill="x")
        tk.Label(gumb, text="📷  Upload photo & detect", font=self.f_label,
                 bg=ACCENT, fg=theme.ON_ACCENT).pack()
        bind_tree(gumb, "<Button-1>", lambda e: self._izberi_sliko())

        self.lbl_status = tk.Label(kartica, text="No detection yet", font=("Segoe UI", 12, "bold"),
                                   bg=BG_CARD, fg=TEXT_SEC, anchor="w")
        self.lbl_status.pack(fill="x", pady=(12, 0))
        self.lbl_zanesljivost = tk.Label(kartica, text="", font=self.f_body, bg=BG_CARD, fg=TEXT_SEC, anchor="w")
        self.lbl_zanesljivost.pack(fill="x")
        self.lbl_povzetek = tk.Label(kartica, text="The plant's leaves and the badge above it "
                                                   "change with the detection result.",
                                     font=self.f_small, bg=BG_CARD, fg=TEXT_MUT,
                                     wraplength=210, justify="left", anchor="w")
        self.lbl_povzetek.pack(fill="x", pady=(6, 0))

        # Kartica: dan in noč (slovenski čas)
        tk.Frame(plosca, bg=BG_MAIN, height=12).pack()
        self._section_header(plosca, "Day & night", TEAL)
        kartica_cas = self._card(plosca)
        kartica_cas.pack(fill="x")
        vrsta_ure = tk.Frame(kartica_cas, bg=BG_CARD)
        vrsta_ure.pack(fill="x")
        self.lbl_ura = tk.Label(vrsta_ure, text="--:--", font=("Segoe UI", 20, "bold"), bg=BG_CARD, fg=TEXT_PRI)
        self.lbl_ura.pack(side="left")
        self.lbl_sonce = tk.Label(vrsta_ure, text="", font=self.f_small, bg=BG_CARD, fg=TEXT_SEC, justify="left")
        self.lbl_sonce.pack(side="left", padx=(10, 0))

        vrsta_nacinov = tk.Frame(kartica_cas, bg=BG_CARD)
        vrsta_nacinov.pack(fill="x", pady=(8, 4))
        self._gumbi_nacina = {}
        for nacin, besedilo in (("zivo", "Live (SI)"), ("pospeseno", "Time-lapse")):
            gumb = tk.Label(vrsta_nacinov, text=besedilo, font=self.f_label, bg=BG_GLASS, fg=TEXT_SEC,
                            padx=8, pady=5, cursor="hand2")
            gumb.pack(side="left", expand=True, fill="x", padx=(0, 4))
            gumb.bind("<Button-1>", lambda e, n=nacin: self._nastavi_nacin(n))
            self._gumbi_nacina[nacin] = gumb

        self.drsnik_ure = tk.Scale(kartica_cas, from_=0, to=24, resolution=0.25, orient="horizontal",
                                   showvalue=False, bg=TEAL, fg=TEXT_SEC, troughcolor=BG_GLASS,
                                   highlightthickness=0, bd=0, sliderrelief="flat", activebackground=ACCENT,
                                   width=10, sliderlength=18)
        self.drsnik_ure.pack(fill="x")
        # Samo dejanja uporabnika (command bi se sprožil tudi ob programskem set())
        for dogodek in ("<B1-Motion>", "<ButtonRelease-1>"):
            self.drsnik_ure.bind(dogodek, lambda e: self.after_idle(self._ob_drsniku))
        tk.Label(kartica_cas, text="Drag the slider to pick an hour.", font=self.f_small,
                 bg=BG_CARD, fg=TEXT_MUT, anchor="w").pack(fill="x")

        # Ročna jakost svetlobe: sonce in svetila v sobi (0–200 %)
        self.lbl_jakost_sonca = self._drsnik_jakosti(kartica_cas, "Sunlight", lambda v: self._nastavi_jakost(sonce=v))
        self.lbl_jakost_luci = self._drsnik_jakosti(kartica_cas, "Room lamps", lambda v: self._nastavi_jakost(luci=v))

        # Kartica: pogled
        tk.Frame(plosca, bg=BG_MAIN, height=12).pack()
        self._section_header(plosca, "View", TEAL)
        kartica_pogled = self._card(plosca)
        kartica_pogled.pack(fill="x")
        vrsta_pogled = tk.Frame(kartica_pogled, bg=BG_CARD)
        vrsta_pogled.pack(fill="x")
        self.gumb_vrtenje = tk.Label(vrsta_pogled, text="⟳ Auto-rotate", font=self.f_label, bg=BG_GLASS,
                                     fg=TEXT_SEC, padx=8, pady=5, cursor="hand2")
        self.gumb_vrtenje.pack(side="left", expand=True, fill="x", padx=(0, 4))
        self.gumb_vrtenje.bind("<Button-1>", lambda e: self._preklopi_vrtenje())
        gumb_kamera = tk.Label(vrsta_pogled, text="Reset", font=self.f_label, bg=BG_GLASS, fg=TEAL,
                               padx=8, pady=5, cursor="hand2")
        gumb_kamera.pack(side="left", expand=True, fill="x")
        gumb_kamera.bind("<Button-1>", lambda e: self._ponastavi_pogled())

        # Približevanje z gumbi (deluje tudi brez kolesca)
        vrsta_zoom = tk.Frame(kartica_pogled, bg=BG_CARD)
        vrsta_zoom.pack(fill="x", pady=(8, 0))
        for besedilo, koraki in (("−  Zoom out", -2), ("+  Zoom in", 2)):
            gumb = tk.Label(vrsta_zoom, text=besedilo, font=self.f_label, bg=BG_GLASS, fg=TEXT_SEC,
                            padx=6, pady=5, cursor="hand2")
            gumb.pack(side="left", expand=True, fill="x", padx=(0, 4))
            gumb.bind("<Button-1>", lambda e, k=koraki: self._ob_kolescku(k))

        tk.Label(kartica_pogled, text="Drag: rotate · Shift/right-drag: pan · Scroll or +/−: zoom",
                 font=self.f_small, bg=BG_CARD, fg=TEXT_MUT, wraplength=210, justify="left",
                 anchor="w").pack(fill="x", pady=(8, 0))
        self.lbl_modeli = tk.Label(kartica_pogled, text="", font=self.f_small, bg=BG_CARD,
                                   fg=TEXT_MUT, wraplength=210, justify="left", anchor="w")
        self.lbl_modeli.pack(fill="x", pady=(6, 0))

    # ------------------------------------------------------------ pomožni gradniki
    def _drsnik_jakosti(self, starsevski, ime, ukaz):
        """Napis z odstotkom in drsnik 0–200 % za jakost svetlobe."""
        napis = tk.Label(starsevski, text=f"{ime}: 100 %", font=self.f_small, bg=BG_CARD,
                         fg=TEXT_SEC, anchor="w")
        napis.pack(fill="x", pady=(8, 0))
        drsnik = tk.Scale(starsevski, from_=0, to=200, resolution=5, orient="horizontal", showvalue=False,
                          bg=ACCENT, fg=TEXT_SEC, troughcolor=BG_GLASS, highlightthickness=0, bd=0,
                          sliderrelief="flat", activebackground=TEAL, width=10, sliderlength=18,
                          command=lambda v: (napis.config(text=f"{ime}: {int(float(v))} %"), ukaz(float(v) / 100)))
        drsnik.set(100)
        drsnik.pack(fill="x")
        return napis

    def _nastavi_jakost(self, sonce=None, luci=None):
        if self.scena:
            self.scena.cikel.nastavi_jakost(sonce=sonce, luci=luci)
        else:
            # Scena še ni ustvarjena: vrednost shranimo in uporabimo ob nastanku
            self._cakajoca_jakost = getattr(self, "_cakajoca_jakost", {})
            if sonce is not None:
                self._cakajoca_jakost["sonce"] = sonce
            if luci is not None:
                self._cakajoca_jakost["luci"] = luci

    # ------------------------------------------------------------ dan in noč, pogled
    def _nastavi_nacin(self, nacin):
        if self.scena:
            self.scena.cikel.nastavi_nacin(nacin)
        self._oznaci_nacin()

    def _oznaci_nacin(self):
        trenutni = self.scena.cikel.nacin if self.scena else "zivo"
        for nacin, gumb in self._gumbi_nacina.items():
            izbran = nacin == trenutni
            gumb.config(bg=TEAL if izbran else BG_GLASS, fg=theme.ON_ACCENT if izbran else TEXT_SEC)

    def _ob_drsniku(self):
        if not self.scena:
            return
        self.scena.cikel.nastavi_uro(float(self.drsnik_ure.get()))
        self._oznaci_nacin()

    def _posodobi_uro(self):
        cikel = self.scena.cikel
        ura, opis = cikel.opis()
        if self.lbl_ura.cget("text") != ura:
            self.lbl_ura.config(text=ura)
            self.lbl_sonce.config(text=f"{opis}\nMaribor, Slovenia")
            if cikel.nacin != "rocno":
                cas = cikel.simuliran_cas
                self.drsnik_ure.set(cas.hour + cas.minute / 60)

    def _preklopi_vrtenje(self):
        if not self.scena:
            return
        orbita = self.scena.orbita
        orbita.samodejno_vrtenje = not orbita.samodejno_vrtenje
        self.gumb_vrtenje.config(bg=TEAL if orbita.samodejno_vrtenje else BG_GLASS,
                                 fg=theme.ON_ACCENT if orbita.samodejno_vrtenje else TEXT_SEC)

    def _ponastavi_pogled(self):
        if self.scena:
            self.scena.ponastavi_kamero()

    # ------------------------------------------------------------ miška (kot v Blenderju)
