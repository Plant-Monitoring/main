"""Stran "3D Room": interaktivna 3D vizualizacija sobe z rastlino (pygfx).

Stran prikaže sceno iz paketa soba3d v Tkinter oznaki (Label). Scena se
ustvari šele, ko uporabnik prvič odpre stran (hitrejši zagon aplikacije).

Povezave z ostalimi deli:
  * Detection: rezultat /api/detect pride prek stanje.oddaj("detekcija", ...)
    – z gumba na tej strani ali s strani Detection.
  * Interakcija (kamera, izbiranje objektov): miškine dogodke vežite na
    self.pogled; po vsaki spremembi kamere nastavite self.scena.potrebuje_izris = True.
  * MQTT: podatke iz druge niti pošiljajte s stanje.oddaj_iz_niti(...);
    zanka te strani jih obdela v glavni niti.
"""

import os
import threading
import tkinter as tk
from tkinter import filedialog

from . import theme
from .theme import (
    BG_MAIN, BG_CARD, BG_GLASS, ACCENT, TEAL, RED, TEXT_PRI, TEXT_SEC, TEXT_MUT,
    BORDER2, bind_tree, emoji_font, BasePage,
)
from soba3d.stanje import stanje

INTERVAL_ZANKE_MS = 33  # ~30 slik na sekundo, kadar se kaj spreminja


class Soba3DPage(BasePage):
    def _build(self):
        self.scena = None
        self.prikaz_detekcije = None
        self._napaka_3d = None
        self._fotografija = None   # referenca na sliko, da je Tkinter ne pobriše
        self._zeljena_velikost = None
        self._aktivna = True

        zunanji = tk.Frame(self, bg=BG_MAIN)
        zunanji.pack(fill="both", expand=True, padx=22, pady=18)

        # Glava strani
        glava = tk.Frame(zunanji, bg=BG_GLASS, padx=20, pady=14)
        glava.pack(fill="x")
        tk.Frame(glava, bg=TEAL, width=4).pack(side="left", fill="y", padx=(0, 14))
        besedilo = tk.Frame(glava, bg=BG_GLASS)
        besedilo.pack(side="left")
        tk.Label(besedilo, text="3D Room", font=("Segoe UI", 16, "bold"),
                 bg=BG_GLASS, fg=TEXT_PRI).pack(anchor="w")
        tk.Label(besedilo, text="Interactive 3D visualisation of your plant's room (pygfx)",
                 font=self.f_small, bg=BG_GLASS, fg=TEXT_SEC).pack(anchor="w")
        tk.Label(glava, text="🏠", font=emoji_font(22), bg=BG_GLASS, fg=TEAL).pack(side="right")

        telo = tk.Frame(zunanji, bg=BG_MAIN)
        telo.pack(fill="both", expand=True, pady=(14, 0))

        # Desna plošča (detekcija in informacije)
        self._zgradi_stransko_plosco(telo)

        # Pogled v 3D sceno
        okvir_pogleda = tk.Frame(telo, bg=BG_CARD, highlightthickness=1, highlightbackground=BORDER2)
        okvir_pogleda.pack(side="left", fill="both", expand=True)
        okvir_pogleda.pack_propagate(False)
        self.pogled = tk.Label(okvir_pogleda, bg=BG_CARD, fg=TEXT_SEC, font=self.f_body,
                               text="Loading 3D room…")
        self.pogled.pack(fill="both", expand=True)
        okvir_pogleda.bind("<Configure>", self._ob_spremembi_velikosti)
        self._vezi_misko()

        self.odjava_detekcije = stanje.poslusaj("detekcija", self._posodobi_plosco)
        self.odjava_napake = stanje.poslusaj("napaka_detekcije", self._ob_napaki_detekcije)
        self.bind("<Destroy>", self._ob_unicenju)
        self.after(INTERVAL_ZANKE_MS, self._zanka)

    # ------------------------------------------------------------ stranska plošča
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
    def _vezi_misko(self):
        p = self.pogled
        p.config(cursor="fleur")
        for gumb in (1, 2, 3):
            p.bind(f"<ButtonPress-{gumb}>", self._ob_pritisku)
            p.bind(f"<B{gumb}-Motion>", lambda e, g=gumb: self._ob_vlecenju(e, g))
        p.bind("<MouseWheel>", lambda e: self._ob_kolescku(1 if e.delta > 0 else -1))
        p.bind("<Button-4>", lambda e: self._ob_kolescku(1))
        p.bind("<Button-5>", lambda e: self._ob_kolescku(-1))
        p.bind("<Double-Button-1>", lambda e: self._ponastavi_pogled())
        # Tk 9 na macOS pošilja drsenje z dvema prstoma na sledilni ploščici kot <TouchpadScroll>
        try:
            p.bind("<TouchpadScroll>", self._ob_sledilni_ploscici)
        except tk.TclError:
            pass  # Tk 8.6 tega dogodka ne pozna; tam deluje <MouseWheel>

    def _ob_sledilni_ploscici(self, dogodek):
        try:
            _, dy = self.tk.call("tk::PreciseScrollDeltas", dogodek.delta)
        except tk.TclError:
            return
        if dy:
            self._ob_kolescku(float(dy) / 40.0)

    def _ob_pritisku(self, dogodek):
        self._zadnja_miska = (dogodek.x, dogodek.y)

    def _ob_vlecenju(self, dogodek, gumb):
        if not self.scena or not hasattr(self, "_zadnja_miska"):
            return
        dx = dogodek.x - self._zadnja_miska[0]
        dy = dogodek.y - self._zadnja_miska[1]
        self._zadnja_miska = (dogodek.x, dogodek.y)
        shift = bool(dogodek.state & 0x0001)
        # Levi ali srednji gumb vrti (Blender: srednji), Shift ali desni gumb premika
        if gumb == 3 or shift:
            self.scena.premakni(dx, dy)
        else:
            self.scena.zavrti(dx, dy)

    def _ob_kolescku(self, koraki):
        if self.scena:
            self.scena.priblizaj(koraki)

    def _posodobi_plosco(self, rezultat):
        if not rezultat:
            return
        from soba3d.detekcija3d import BARVE_ZNACKE
        status = rezultat.get("status", "Unknown")
        self.lbl_status.config(text=status, fg=BARVE_ZNACKE.get(status, TEXT_PRI))
        self.lbl_zanesljivost.config(text=f"Confidence: {rezultat.get('confidence', 0)}%   "
                                          f"Urgency: {rezultat.get('urgency', '-')}")
        self.lbl_povzetek.config(text=rezultat.get("summary", ""), fg=TEXT_SEC)

    def _posodobi_opis_modelov(self):
        opisi = [f"{ime} ({'.glb' if vir == 'glb' else 'built-in'})" for ime, (_, vir) in self.scena.modeli.items()]
        self.lbl_modeli.config(text="Models: " + ", ".join(opisi) + f"\nGPU: {self.scena.opis_naprave()}")

    # ------------------------------------------------------------ detekcija
    def _izberi_sliko(self):
        pot = filedialog.askopenfilename(
            title="Select plant image",
            filetypes=[("Images", "*.png *.jpg *.jpeg *.bmp *.webp"), ("All files", "*.*")],
        )
        if not pot or not os.path.exists(pot):
            return
        self.lbl_status.config(text="Analysing…", fg=TEXT_SEC)
        self.lbl_zanesljivost.config(text=os.path.basename(pot))
        threading.Thread(target=self._zaznaj, args=(pot,), daemon=True).start()

    def _zaznaj(self, pot):
        """Teče v ločeni niti: najprej API, nato lokalni model (kot na strani Detection)."""
        from models.detection import api_detect, analyze_plant_image_cnn

        def ob_rezultatu(rezultat, napaka):
            if rezultat:
                stanje.oddaj_iz_niti("detekcija", rezultat)
            else:
                stanje.oddaj_iz_niti("napaka_detekcije", str(napaka))

        rezultat = api_detect(pot)
        if rezultat:
            ob_rezultatu(rezultat, None)
        else:
            analyze_plant_image_cnn(pot, ob_rezultatu)

    # ------------------------------------------------------------ 3D scena
    def _ustvari_sceno(self):
        try:
            from soba3d.scena import Scena3D
            from soba3d.detekcija3d import PrikazDetekcije
            sirina, visina = self._zeljena_velikost or (900, 560)
            self.scena = Scena3D(sirina, visina, temni_nacin=theme.CURRENT_MODE == "dark")
            self.prikaz_detekcije = PrikazDetekcije(self.scena)
            self._posodobi_opis_modelov()
            self._oznaci_nacin()
            cakajoca = getattr(self, "_cakajoca_jakost", {})
            if cakajoca:
                self.scena.cikel.nastavi_jakost(**cakajoca)
        except Exception as napaka:
            self._napaka_3d = str(napaka)
            self.pogled.config(
                text=f"3D room is not available:\n{napaka}\n\n"
                     "Install:  pip install pygfx rendercanvas gltflib tzdata",
                fg=RED)

    def _ob_napaki_detekcije(self, napaka):
        self.lbl_status.config(text="Detection failed", fg=RED)
        self.lbl_povzetek.config(text=napaka or "", fg=TEXT_MUT)

    def _ob_spremembi_velikosti(self, dogodek):
        self._zeljena_velikost = (dogodek.width - 2, dogodek.height - 2)

    def _je_vidna(self):
        return getattr(self.app, "_current_page", None) is self

    def _zanka(self):
        """Glavna zanka strani: dogodki iz niti, animacije in izris."""
        if not self._aktivna:
            return
        stanje.obdelaj_cakajoce()

        if self._je_vidna() and self._napaka_3d is None:
            if self.scena is None:
                self._ustvari_sceno()
            if self.scena is not None:
                if self._zeljena_velikost:
                    self.scena.spremeni_velikost(*self._zeljena_velikost)
                if self.scena.posodobi():
                    self._posodobi_uro()
                    self._fotografija = _v_tk_sliko(self.scena.izrisi_v_sliko())
                    self.pogled.config(image=self._fotografija, text="")
                    # Pri počasnem izrisu Tkinter sicer ne utegne osvežiti gumbov in napisov
                    self.update_idletasks()

        self.after(INTERVAL_ZANKE_MS, self._zanka)

    def _ob_unicenju(self, dogodek):
        # Ob menjavi teme se strani zgradijo na novo – staro zanko ustavimo
        if dogodek.widget is self:
            self._aktivna = False
            self.odjava_detekcije()
            self.odjava_napake()
            if self.prikaz_detekcije:
                self.prikaz_detekcije.sprosti()


def _v_tk_sliko(slika):
    from PIL import ImageTk
    return ImageTk.PhotoImage(slika)
