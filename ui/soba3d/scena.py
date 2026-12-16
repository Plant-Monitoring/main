"""3D scena: izrisovalnik (pygfx/wgpu), kamera, luči in izris v sliko.

pygfx nima okna za Tkinter, zato izrisujemo v "offscreen" platno
(rendercanvas.offscreen) in vsako sliko prikažemo v Tkinter oznaki (Label).
Izrisujemo samo, kadar se je kaj spremenilo (potrebuje_izris) ali teče animacija.
"""

import time

import numpy as np
import pygfx as gfx
from PIL import Image
from rendercanvas.offscreen import RenderCanvas

from . import barve as b
from .dvorisce import ustvari_dvorisce
from .nebo import Nebo
from .okolje import ustvari_sobo
from .orbita import OrbitaKamere
from .postavitev import postavi_modele
from .prosojne_stene import nastavi_prosojno_steno
from .soncni_cikel import SoncniCikel
from .zalivalni_sistem import povezi_senzor_z_lonckom
from .polica_priporocil import PolicaPriporocil

ZACETNA_POZICIJA_KAMERE = (1.6, 5.0, 7.4)
TOCKA_POGLEDA = (0.1, 0.7, -0.5)


class Animacija:
    """Animacija, ki v danem času kliče funkcijo s t od 0 do 1."""

    def __init__(self, trajanje, funkcija):
        self.trajanje = max(trajanje, 1e-3)
        self.funkcija = funkcija
        self.pretekel_cas = 0.0

    def korak(self, dt):
        self.pretekel_cas += dt
        t = min(self.pretekel_cas / self.trajanje, 1.0)
        self.funkcija(t)
        return t < 1.0  # True, dokler animacija še teče


class Scena3D:
    def __init__(self, sirina=900, visina=560, temni_nacin=True):
        self.sirina, self.visina = sirina, visina

        # Izrisovalnik v offscreen platno
        self.platno = RenderCanvas(size=(sirina, visina), pixel_ratio=1)
        self.izrisovalnik = gfx.renderers.WgpuRenderer(self.platno)

        # Scena in nebo (barva neba, sonce, luna, zvezde se spreminjajo s časom)
        self.scena = gfx.Scene()
        self.nebo = Nebo(self.scena)

        # Soba, dvorišče, luči in modeli
        self.soba, self.sidra = ustvari_sobo()
        self.scena.add(self.soba)
        self.dvorisce = ustvari_dvorisce()
        self.scena.add(self.dvorisce)
        self._dodaj_luci()
        self.modeli = postavi_modele(self.sidra)
        self.polica_priporocil = PolicaPriporocil(self)
        povezi_senzor_z_lonckom(self)  # senzor vlage v zemlji lončka, kabli do škatle STM32

        # Kamera
        # Kamera z orbito (vrtenje, premik, približevanje kot v Blenderju)
        self.kamera = gfx.PerspectiveCamera(42, sirina / visina, depth_range=(0.05, 600))
        self.orbita = OrbitaKamere(self.kamera, ZACETNA_POZICIJA_KAMERE, TOCKA_POGLEDA)
        self.kamera_privzeta = True
        self.ponastavi_kamero()

        # Sprednja stena ob vratih je prosojna za pogled (svetloba skozi njo ne gre)
        nastavi_prosojno_steno(self.soba)

        # Dan in noč po slovenskem času
        self.cikel = SoncniCikel(self)

        self._animacije = []
        self._zadnji_cas = time.perf_counter()
        self.potrebuje_izris = True
        self.platno.request_draw(self._izrisi)

    # ------------------------------------------------------------ luči
    def _dodaj_luci(self):
        """Luči; jakost in barvo sproti nastavlja SoncniCikel glede na uro."""
        self.ambientna = gfx.AmbientLight("#FFF1E0", intensity=0.55)
        self.scena.add(self.ambientna)

        # Sonce (meče sence; skozi okno nastane lisa svetlobe na tleh)
        self.sonce = gfx.DirectionalLight("#FFF3DE", intensity=2.4, name="Sonce")
        self.sonce.cast_shadow = True
        self.sonce.shadow.camera.width = 30
        self.sonce.shadow.camera.height = 30
        self.sonce.shadow.bias = 0.0008
        self.scena.add(self.sonce)
        self.scena.add(self.sonce.target)

        # Luna: šibka modrikasta luč ponoči
        self.luna = gfx.DirectionalLight("#9FB4E6", intensity=0.0, name="Luna")
        self.luna.local.position = (-6, 7, 2)
        self.scena.add(self.luna)
        self.scena.add(self.luna.target)

        # Šibka luč s strani kamere, da so sprednje ploskve vidne
        self.polnilna = gfx.DirectionalLight("#FFFFFF", intensity=0.35, name="PolnilnaLuc")
        self.polnilna.local.position = (6, 4, 7)
        self.scena.add(self.polnilna)
        self.scena.add(self.polnilna.target)

        # Topla luč talne svetilke in stenskih svetilk (ponoči močnejše)
        # Luči v sobi mečejo sence, zato svetloba ne gre skozi stene na vrt
        self.luc_svetilke = gfx.PointLight(b.TOPLA_LUC, intensity=2.2, distance=4.5, name="LucTalneSvetilke")
        self.luc_svetilke.cast_shadow = True
        # Luč dodamo neposredno v sceno (na svetovni položaj sidra); kot otrok
        # skupine pohištva v pygfx ne meče senc pravilno
        self.luc_svetilke.local.position = tuple(self.sidra["luc_svetilke"].world.position)
        self.scena.add(self.luc_svetilke)
        self.luci_stenske = []
        for sidro in self.sidra["luci_stenske"]:
            luc = gfx.PointLight(b.TOPLA_LUC, intensity=0.0, distance=2.8, name="LucStenskeSvetilke")
            luc.cast_shadow = True
            luc.local.position = tuple(sidro.world.position)
            self.scena.add(luc)
            self.luci_stenske.append(luc)

    # ------------------------------------------------------------ kamera
    def ponastavi_kamero(self):
        """Postavi kamero v začetni pogled. Pri ozkem oknu se kamera odmakne,
        da je vidna cela soba."""
        razmerje = self.sirina / self.visina
        faktor = max(1.0, 1.25 / razmerje)
        cilj = np.array(TOCKA_POGLEDA)
        smer = np.array(ZACETNA_POZICIJA_KAMERE) - cilj
        self.orbita.nastavi(cilj + smer * faktor, cilj)
        self.kamera_privzeta = True
        self.potrebuje_izris = True
    # ------------------------------------------------------------ klik na ekran
    def klik_na_ekran(self, x, y):
        """Klik na 3D scenu (x, y u pikselima slike). Vraća dict sa podacima ili None."""
        if hasattr(self, "polica_priporocil"):
            return self.polica_priporocil.preveri_klik(x, y)
        return None

    # ------------------------------------------------------------ interakcija z miško
    def zavrti(self, dx, dy):
        self.orbita.zavrti(dx, dy)
        self.kamera_privzeta = False
        self.potrebuje_izris = True

    def premakni(self, dx, dy):
        self.orbita.premakni(dx, dy)
        self.kamera_privzeta = False
        self.potrebuje_izris = True

    def priblizaj(self, koraki):
        self.orbita.priblizaj(koraki)
        self.kamera_privzeta = False
        self.potrebuje_izris = True

    # ------------------------------------------------------------ animacije
    def dodaj_animacijo(self, trajanje, funkcija):
        self._animacije.append(Animacija(trajanje, funkcija))
        self.potrebuje_izris = True

    def posodobi(self):
        """Izvede korak vseh animacij. Vrne True, če je treba sceno ponovno izrisati."""
        zdaj = time.perf_counter()
        dt = min(zdaj - self._zadnji_cas, 0.5)
        self._zadnji_cas = zdaj
        self.cikel.posodobi(dt)
        if self.orbita.korak(dt):
            self.kamera_privzeta = False
            self.potrebuje_izris = True
        if self._animacije:
            self._animacije = [a for a in self._animacije if a.korak(dt)]
            self.potrebuje_izris = True
        return self.potrebuje_izris

    # ------------------------------------------------------------ izris
    def spremeni_velikost(self, sirina, visina):
        sirina, visina = max(int(sirina), 64), max(int(visina), 64)
        if (sirina, visina) != (self.sirina, self.visina):
            self.sirina, self.visina = sirina, visina
            self.platno.set_logical_size(sirina, visina)
            if self.kamera_privzeta:
                self.ponastavi_kamero()
            self.potrebuje_izris = True

    def _izrisi(self):
        self.izrisovalnik.render(self.scena, self.kamera)

    def izrisi_v_sliko(self):
        """Izriše sceno in vrne PIL sliko (RGB) za prikaz v Tkinter."""
        piksli = np.asarray(self.platno.draw())
        self.potrebuje_izris = False
        return Image.fromarray(piksli[:, :, :3], "RGB")

    def opis_naprave(self):
        """Ime grafične naprave (za prikaz na strani)."""
        try:
            podatki = self.izrisovalnik.device.adapter.info
            return f"{podatki.get('device', '?')} ({podatki.get('backend_type', '?')})"
        except Exception:
            return "wgpu"
