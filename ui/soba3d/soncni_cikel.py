"""Dan in noč po slovenskem času: položaj sonca, svetloba, barva neba in sončni žarki.

Položaj sonca izračunamo astronomsko (poenostavljen algoritem NOAA) za Maribor
in trenutni čas v časovnem pasu Europe/Ljubljana. Iz višine in azimuta sonca
dobimo smer sončne luči v sobi.

Orientacija sobe (y je navzgor):
    -x = jug (okno na levi steni gleda proti jugu)
    +x = sever,  +z = vzhod,  -z = zahod
Zjutraj sonce sije z vzhoda (spredaj), opoldne skozi okno, zvečer z zahoda.

Načini:
    "zivo"        – pravi trenutni čas (Slovenija)
    "pospeseno"   – časovni zamik: 24 ur v 60 sekundah
    "rocno"       – uro izbere uporabnik z drsnikom
"""

import math
from datetime import datetime, timedelta, timezone

import numpy as np
import pygfx as gfx

from .nalagalnik import najdi_del
from .okolje import OKNO, LEVA_STENA_X, SIRINA_SOBE, GLOBINA_SOBE

try:
    from zoneinfo import ZoneInfo
    CASOVNI_PAS = ZoneInfo("Europe/Ljubljana")
except Exception:  # npr. Windows brez paketa tzdata
    CASOVNI_PAS = None

# Maribor
ZEMLJEPISNA_SIRINA = 46.5547
ZEMLJEPISNA_DOLZINA = 15.6459

POSPESEK = 24 * 60  # 24 ur v 60 sekundah
INTERVAL_ZIVO = 20.0  # v živem načinu osvežimo sonce vsakih 20 s

# Barve neba v oknu
NEBO_NOC = "#1C2647"
NEBO_MRAK = "#F0A46E"
NEBO_DAN = "#CFE2EA"


# ---------------------------------------------------------------- astronomija
def zdaj_v_sloveniji():
    if CASOVNI_PAS is not None:
        return datetime.now(CASOVNI_PAS)
    return datetime.now().astimezone()


def polozaj_sonca(cas, sirina=ZEMLJEPISNA_SIRINA, dolzina=ZEMLJEPISNA_DOLZINA):
    """Vrne (visina, azimut) sonca v stopinjah. Azimut: 0 = sever, 90 = vzhod."""
    utc = cas.astimezone(timezone.utc)
    dan_v_letu = utc.timetuple().tm_yday
    ura = utc.hour + utc.minute / 60 + utc.second / 3600

    # Delni del leta (radiani)
    g = 2 * math.pi / 365 * (dan_v_letu - 1 + (ura - 12) / 24)

    # Časovna enačba (minute) in deklinacija sonca (radiani)
    casovna_enacba = 229.18 * (0.000075 + 0.001868 * math.cos(g) - 0.032077 * math.sin(g)
                               - 0.014615 * math.cos(2 * g) - 0.040849 * math.sin(2 * g))
    deklinacija = (0.006918 - 0.399912 * math.cos(g) + 0.070257 * math.sin(g)
                   - 0.006758 * math.cos(2 * g) + 0.000907 * math.sin(2 * g)
                   - 0.002697 * math.cos(3 * g) + 0.00148 * math.sin(3 * g))

    # Pravi sončni čas in urni kot
    pravi_cas = ura * 60 + casovna_enacba + 4 * dolzina
    urni_kot = math.radians(pravi_cas / 4 - 180)

    lat = math.radians(sirina)
    cos_zenit = (math.sin(lat) * math.sin(deklinacija)
                 + math.cos(lat) * math.cos(deklinacija) * math.cos(urni_kot))
    visina = 90 - math.degrees(math.acos(max(-1.0, min(1.0, cos_zenit))))

    azimut = math.degrees(math.atan2(
        -math.sin(urni_kot),
        math.tan(deklinacija) * math.cos(lat) - math.sin(lat) * math.cos(urni_kot),
    )) % 360
    return visina, azimut


def smer_sonca_v_sobi(visina, azimut):
    """Enotski vektor od sobe proti soncu v koordinatah scene."""
    v, a = math.radians(visina), math.radians(azimut)
    vzhod = math.cos(v) * math.sin(a)
    sever = math.cos(v) * math.cos(a)
    gor = math.sin(v)
    return np.array([sever, gor, vzhod])  # x = sever, y = gor, z = vzhod


# ---------------------------------------------------------------- pomožne
def _gladko(a, b_, x):
    t = min(max((x - a) / (b_ - a), 0.0), 1.0)
    return t * t * (3 - 2 * t)


def _rgb(barva):
    c = gfx.Color(barva)
    return np.array([c.r, c.g, c.b])


def _mesaj(a, b_, t):
    return tuple(_rgb(a) * (1 - t) + _rgb(b_) * t)


def barva_neba(visina):
    if visina < -6:
        return NEBO_NOC
    if visina < 4:
        return _mesaj(NEBO_NOC, NEBO_MRAK, _gladko(-6, 4, visina))
    return _mesaj(NEBO_MRAK, NEBO_DAN, _gladko(4, 18, visina))


# ---------------------------------------------------------------- cikel
class SoncniCikel:
    def __init__(self, scena3d):
        self.s = scena3d
        self.nacin = "zivo"
        self.simuliran_cas = zdaj_v_sloveniji()
        self._do_osvezitve = 0.0
        self.visina = 0.0
        self.azimut = 0.0
        # Ročna nastavitev jakosti (1.0 = 100 %), drsnika na strani 3D Room
        self.jakost_sonca = 1.0
        self.jakost_luci = 1.0

        steklo = najdi_del(scena3d.soba, "Steklo")
        self.steklo_mat = steklo.material if steklo else None
        self._ustvari_zarke()
        self.posodobi(0.0, vsili=True)

    # ------------------------------------------------ nastavitve časa
    def nastavi_nacin(self, nacin):
        self.nacin = nacin
        if nacin == "zivo":
            self.simuliran_cas = zdaj_v_sloveniji()
        self.posodobi(0.0, vsili=True)

    def nastavi_uro(self, ura):
        """Ročna nastavitev ure (0–24) za današnji dan."""
        self.nacin = "rocno"
        polnoc = zdaj_v_sloveniji().replace(hour=0, minute=0, second=0, microsecond=0)
        self.simuliran_cas = polnoc + timedelta(hours=float(ura))
        self.posodobi(0.0, vsili=True)

    def nastavi_jakost(self, sonce=None, luci=None):
        """Ročna jakost sončne svetlobe in svetil v sobi (0.0–2.0)."""
        if sonce is not None:
            self.jakost_sonca = float(sonce)
        if luci is not None:
            self.jakost_luci = float(luci)
        self._uporabi_svetlobo()
        self.s.potrebuje_izris = True

    def tece(self):
        """Ali se scena zaradi časa nenehno spreminja (potrebno sprotno izrisovanje)."""
        return self.nacin == "pospeseno"

    # ------------------------------------------------ korak
    def posodobi(self, dt, vsili=False):
        if self.nacin == "zivo":
            self._do_osvezitve -= dt
            if self._do_osvezitve > 0 and not vsili:
                return False
            self._do_osvezitve = INTERVAL_ZIVO
            self.simuliran_cas = zdaj_v_sloveniji()
        elif self.nacin == "pospeseno":
            self.simuliran_cas += timedelta(seconds=dt * POSPESEK)
        elif not vsili:
            return False

        self.visina, self.azimut = polozaj_sonca(self.simuliran_cas)
        self._uporabi_svetlobo()
        self.s.potrebuje_izris = True
        return True

    # ------------------------------------------------ svetloba
    def _uporabi_svetlobo(self):
        s = self.s
        smer = smer_sonca_v_sobi(self.visina, self.azimut)
        dan = _gladko(-4, 10, self.visina)      # 0 = noč, 1 = dan
        noc = 1 - _gladko(-8, 2, self.visina)   # 1 = prava noč

        # Sonce: pozicija luči v smeri sonca od središča sobe
        cilj = np.array([0.3, 0.0, -0.4])
        s.sonce.target.local.position = tuple(cilj)
        s.sonce.local.position = tuple(cilj + smer * 30)
        nizko = 1 - _gladko(5, 30, self.visina)  # nizko sonce je bolj oranžno
        s.sonce.color = _mesaj("#FFF4E2", "#FFB26A", nizko)
        s.sonce.intensity = 4.6 * dan * self.jakost_sonca
        s.sonce.visible = dan > 0.001 and self.jakost_sonca > 0.001

        # Luna in ambientna luč
        s.luna.intensity = 0.45 * noc
        s.ambientna.color = _mesaj("#6F82B4", "#FFF1E0", dan)
        s.ambientna.intensity = 0.2 + 0.34 * dan * min(self.jakost_sonca, 1.5)
        s.polnilna.intensity = (0.06 + 0.29 * dan) * min(self.jakost_sonca, 1.5)

        # Svetila se ponoči prižgejo
        s.luc_svetilke.intensity = (0.6 + 3.4 * noc) * self.jakost_luci
        for luc in s.luci_stenske:
            luc.intensity = (0.4 + 1.2 * noc) * self.jakost_luci

        # Nebo (ozadje, sonce, luna, zvezde) in barva neba v oknu
        s.nebo.posodobi(smer, self.visina)
        if self.steklo_mat is not None:
            self.steklo_mat.color = barva_neba(self.visina)

        self._posodobi_zarke(smer, dan * min(self.jakost_sonca, 1.5))

    # ------------------------------------------------ sončni žarki
    def _ustvari_zarke(self):
        """Prosojen "snop" svetlobe od okna do tal (aditivno mešanje)."""
        pozicije = np.zeros((8, 3), np.float32)
        indeksi = []
        for i in range(4):
            j = (i + 1) % 4
            indeksi += [[i, j, 4 + j], [i, 4 + j, 4 + i]]
        # Barve oglišč: pri oknu svetlejše, pri tleh temnejše -> žarek proti tlom zbledi
        barve_oglisc = np.array([[1.0, 0.8, 0.5, 1.0]] * 4 + [[0.06, 0.045, 0.03, 1.0]] * 4, np.float32)
        self.geo_zarkov = gfx.Geometry(positions=pozicije, colors=barve_oglisc,
                                       indices=np.array(indeksi, np.int32))
        self.mat_zarkov = gfx.MeshBasicMaterial(
            color_mode="vertex", opacity=0.0, alpha_mode="add", depth_write=False, side="both",
        )
        self.zarki = gfx.Mesh(self.geo_zarkov, self.mat_zarkov, name="SoncniZarki")
        self.s.scena.add(self.zarki)

    def _posodobi_zarke(self, smer, dan):
        x_okna = LEVA_STENA_X + 0.01
        y0, y1, z0, z1 = OKNO["y_min"], OKNO["y_max"], OKNO["z_min"], OKNO["z_max"]
        okno = np.array([[x_okna, y0, z0], [x_okna, y0, z1], [x_okna, y1, z1], [x_okna, y1, z0]])
        svetloba = -smer  # smer potovanja svetlobe

        # Žarki obstajajo, ko sonce sije na južno okno in je nad obzorjem
        if smer[0] >= -0.05 or svetloba[1] >= -0.02 or dan < 0.01:
            self.zarki.visible = False
            return

        tla = []
        meja_x = SIRINA_SOBE / 2
        meja_z = GLOBINA_SOBE / 2
        for tocka in okno:
            omejitve = [(tocka[1] - 0.01) / -svetloba[1]]          # do tal
            omejitve.append((meja_x - tocka[0]) / svetloba[0])     # do desnega roba sobe
            if svetloba[2] < -1e-6:                                # do zadnje stene
                omejitve.append((-meja_z - tocka[2]) / svetloba[2])
            elif svetloba[2] > 1e-6:                               # do sprednjega roba
                omejitve.append((meja_z - tocka[2]) / svetloba[2])
            tla.append(tocka + svetloba * min(omejitve))
        self.geo_zarkov.positions.data[:] = np.vstack([okno, np.array(tla)]).astype(np.float32)
        self.geo_zarkov.positions.update_full()

        # Žarki so najbolj vidni pri nizkem soncu
        self.mat_zarkov.opacity = 0.22 * dan * (0.6 + 0.4 * (1 - _gladko(10, 40, self.visina)))
        self.zarki.visible = True

    # ------------------------------------------------ za prikaz na strani
    def opis(self):
        cas = self.simuliran_cas
        if self.visina > 0:
            stanje = f"Sun {self.visina:.0f}° high"
        elif self.visina > -6:
            stanje = "Twilight"
        else:
            stanje = "Night"
        return cas.strftime("%H:%M"), stanje
