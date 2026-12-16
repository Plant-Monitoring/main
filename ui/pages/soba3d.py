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
    BG_MAIN, BG_CARD, BG_GLASS, TEAL, RED, ACCENT, TEXT_PRI, TEXT_SEC, TEXT_MUT, BORDER2,
    emoji_font,
)
from .widgets import BasePage
from soba3d.stanje import stanje
from .soba3d_plosca import StranskaPlosca
from .soba3d_miska import UpravljanjeMiske

INTERVAL_ZANKE_MS = 33  # ~30 slik na sekundo, kadar se kaj spreminja


class Soba3DPage(StranskaPlosca, UpravljanjeMiske, BasePage):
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

        self.pogled.bind("<ButtonPress-1>",   self._on_mouse_down)
        self.pogled.bind("<ButtonRelease-1>", self._on_mouse_up)

    # ------------------------------------------------------------ stranska plošča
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

    def _on_mouse_down(self, event):
        self._drag_start = (event.x, event.y)

    def _on_mouse_up(self, event):
        if not hasattr(self, "_drag_start") or self._drag_start is None:
            return
        dx = event.x - self._drag_start[0]
        dy = event.y - self._drag_start[1]
        self._drag_start = None
        if (dx*dx + dy*dy) ** 0.5 > 5:
            return  # bio je drag (rotacija), ne klik
        if self.scena is None:
            return

        # Skaliranje: koordinate widgeta → koordinate slike scene
        img_w = self.scena.sirina
        img_h = self.scena.visina
        w_lbl = self.pogled.winfo_width() or img_w
        h_lbl = self.pogled.winfo_height() or img_h
        sx = int(event.x * img_w / w_lbl)
        sy = int(event.y * img_h / h_lbl)

        result = self.scena.klik_na_ekran(sx, sy)
        if result:
            self._show_plant_details(result)

    def _show_plant_details(self, info):
        """Toplevel sa detaljima izabrane biljke."""
        import tkinter as tk
        win = tk.Toplevel(self)
        win.title(info["name"])
        win.configure(bg=BG_MAIN)
        win.geometry("320x280")
        tk.Label(win, text=info["name"], font=("Segoe UI",14,"bold"),
            bg=BG_MAIN, fg=TEXT_PRI).pack(pady=(16,4))
        tk.Label(win, text=f"Poklapanje: {info['score_pct']}%",
            font=("Segoe UI",10), bg=BG_MAIN, fg=ACCENT).pack()
        try:
            from database.plants import df_plants
            row = df_plants[df_plants["name"] == info["name"]].iloc[0]
            for line in (
                f"Voda: {int(row['water'])}/10",
                f"Svetlo: {int(row['sunlight'])}/10",
                f"Temp: {int(row['temperature'])}°C",
                f"Prostor: {row['space']}",
                f"Sigurno za ljubimce: {'Da' if row['pet_safe'] else 'Ne'}",
            ):
                tk.Label(win, text=line, font=("Segoe UI",9),
                    bg=BG_MAIN, fg=TEXT_SEC).pack(anchor="w", padx=20)
        except Exception as ex:
            tk.Label(win, text=f"(nema detalja: {ex})", font=("Segoe UI",9),
                bg=BG_MAIN, fg=TEXT_MUT).pack()
        tk.Button(win, text="Zatvori", command=win.destroy,
              bg=BG_CARD, fg=TEXT_PRI, relief="flat",
              font=("Segoe UI",9,"bold")).pack(pady=16)

def _v_tk_sliko(slika):
    from PIL import ImageTk
    return ImageTk.PhotoImage(slika)
