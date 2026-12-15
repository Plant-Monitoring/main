"""Okolje: dnevna soba s pohištvom v bordo, bež, črni in olivni barvi.

Soba je "prerez" – ima tla ter zadnjo in levo steno, da kamera vidi notri.
Mere so v metrih:  x od -3 do 3 (levo–desno), z od -2.5 do 2.5 (zadaj–spredaj),
tla so na y = 0, stene so visoke 2.8 m.

ustvari_sobo() vrne (soba, sidra). Sidra so skupine na pohištvu, na katere
postavitev.py obesi 3D modele (npr. rastlina je otrok klubske mizice).
"""

import math
import random

import pygfx as gfx

from . import barve as b
from .geometrija import material, kovina, kvader, valj, lezec_valj, krogla, okvir, skupina

SIRINA_SOBE = 6.0
GLOBINA_SOBE = 5.0
VISINA_STEN = 2.8
ZADNJA_STENA_Z = -GLOBINA_SOBE / 2
LEVA_STENA_X = -SIRINA_SOBE / 2

# Odprtina za okno na levi steni (okno gleda proti jugu)
OKNO = {"z_min": -1.2, "z_max": 0.0, "y_min": 1.0, "y_max": 2.3}


def ustvari_sobo():
    soba = gfx.Group(name="Soba")
    sidra = {}

    soba.add(_tla())
    soba.add(_stene())
    soba.add(_okno())
    soba.add(_knjizna_polica())
    soba.add(_kavc())
    soba.add(_slika())
    stenski = _stenski_svetilki()
    soba.add(stenski)
    sidra["luci_stenske"] = [
        otrok for svetilka in stenski.children for otrok in svetilka.children
        if otrok.name.startswith("LucStenske")
    ]

    talna_svetilka, luc_svetilke = _talna_svetilka()
    soba.add(talna_svetilka)
    sidra["luc_svetilke"] = luc_svetilke

    soba.add(_preproga())

    mizica, vrh_mizice = _klubska_mizica()
    soba.add(mizica)
    sidra["mizica"] = vrh_mizice

    pisalna, vrh_pisalne = _pisalna_miza()
    soba.add(pisalna)
    sidra["pisalna_miza"] = vrh_pisalne

    # Sidro na tleh (za modele, ki stojijo na tleh, npr. zalivalka)
    tla_sidro = skupina("Sidro_tla", (0, 0, 0))
    soba.add(tla_sidro)
    sidra["tla"] = tla_sidro

    return soba, sidra


# ---------------------------------------------------------------- tla in stene
def _tla():
    """Temen lesen pod iz desk različnih dolžin in odtenkov."""
    tla = gfx.Group(name="Tla")
    tla.add(kvader("Podlaga", SIRINA_SOBE, 0.08, GLOBINA_SOBE, material(b.LES[0]), (0, -0.04, 0), senca=False))

    nakljucno = random.Random(7)  # fiksno seme: tla so vedno enaka
    sirina_deske = 0.24
    st_vrst = int(SIRINA_SOBE / sirina_deske)
    for vrsta in range(st_vrst):
        x = LEVA_STENA_X + sirina_deske * (vrsta + 0.5)
        z = ZADNJA_STENA_Z
        while z < GLOBINA_SOBE / 2 - 0.01:
            dolzina = min(nakljucno.uniform(1.0, 2.4), GLOBINA_SOBE / 2 - z)
            barva = nakljucno.choice(b.LES)
            deska = kvader(f"Deska_{vrsta}", sirina_deske - 0.008, 0.01, dolzina - 0.008,
                           material(barva, hrapavost=0.55), (x, 0.005, z + dolzina / 2), senca=False)
            tla.add(deska)
            z += dolzina
    return tla


def _stene():
    stene = gfx.Group(name="Stene")
    stena_mat = material(b.BEZ, hrapavost=0.95)
    crna = material(b.CRNA, hrapavost=0.6)
    okras = material(b.BEZ_TEMNA, hrapavost=0.9)

    # Zadnja stena in leva stena z odprtino za okno mečeta sence,
    # zato sonce v sobo sveti samo skozi okno (premikajoča se lisa na tleh).
    stene.add(kvader("ZadnjaStena", SIRINA_SOBE + 0.1, VISINA_STEN, 0.1, stena_mat,
                     (0.05, VISINA_STEN / 2, ZADNJA_STENA_Z - 0.05)))
    x_stene = LEVA_STENA_X - 0.05
    z_min, z_max = OKNO["z_min"], OKNO["z_max"]
    y_min, y_max = OKNO["y_min"], OKNO["y_max"]
    pol_g = GLOBINA_SOBE / 2
    deli_stene = (
        ("LevaStenaSpodaj", (0, y_min), (-pol_g, pol_g)),
        ("LevaStenaZgoraj", (y_max, VISINA_STEN), (-pol_g, pol_g)),
        ("LevaStenaZadaj", (y_min, y_max), (-pol_g, z_min)),
        ("LevaStenaSpredaj", (y_min, y_max), (z_max, pol_g)),
    )
    for ime, (y0, y1), (z0, z1) in deli_stene:
        stene.add(kvader(ime, 0.1, y1 - y0, z1 - z0, stena_mat, (x_stene, (y0 + y1) / 2, (z0 + z1) / 2)))

    # Desna stena (polna)
    desni_x = SIRINA_SOBE / 2 + 0.05
    stene.add(kvader("DesnaStena", 0.1, VISINA_STEN, GLOBINA_SOBE + 0.1, stena_mat, (desni_x, VISINA_STEN / 2, -0.05)))
    stene.add(kvader("LetvicaDesno", 0.03, 0.12, GLOBINA_SOBE, crna, (SIRINA_SOBE / 2 - 0.015, 0.06, 0), senca=False))
    stene.add(kvader("RobDesno", 0.14, 0.06, GLOBINA_SOBE + 0.1, crna, (desni_x, VISINA_STEN + 0.03, 0.05), senca=False))

    # Strop: ploskev, obrnjena navzdol. Od zgoraj je nevidna (zadnja stran se ne
    # izriše), zato vidimo v sobo, vseeno pa meče senco, da sonce ne sveti
    # čez vrh sten. Iz sobe pa je viden kot bež strop.
    strop = gfx.Mesh(gfx.plane_geometry(SIRINA_SOBE + 0.2, GLOBINA_SOBE + 0.2),
                     gfx.MeshStandardMaterial(color=b.BEZ_SVETLA, roughness=0.95, side="front"), name="Strop")
    strop.local.euler_x = math.pi / 2
    strop.local.position = (0, VISINA_STEN - 0.01, 0)
    strop.cast_shadow = True
    stene.add(strop)

    # Sprednja stena: polna dela levo in desno, steklena vrata na teraso na sredini
    stene.add(_sprednja_stena(stena_mat))

    # Črne talne letvice
    stene.add(kvader("LetvicaZadaj", SIRINA_SOBE, 0.12, 0.03, crna, (0, 0.06, ZADNJA_STENA_Z + 0.015), senca=False))
    stene.add(kvader("LetvicaLevo", 0.03, 0.12, GLOBINA_SOBE, crna, (LEVA_STENA_X + 0.015, 0.06, 0), senca=False))

    # Črna vodoravna letev na zadnji steni (kot v primeru)
    stene.add(kvader("LetevZadaj", SIRINA_SOBE, 0.035, 0.025, crna, (0, 0.95, ZADNJA_STENA_Z + 0.012), senca=False))

    # Črn rob na vrhu sten
    stene.add(kvader("RobZadaj", SIRINA_SOBE + 0.2, 0.06, 0.14, crna, (0.05, VISINA_STEN + 0.03, ZADNJA_STENA_Z - 0.05), senca=False))
    stene.add(kvader("RobLevo", 0.14, 0.06, GLOBINA_SOBE + 0.1, crna, (LEVA_STENA_X - 0.05, VISINA_STEN + 0.03, 0.05), senca=False))

    # Okrasni bež okvirji (paneli) nad letvijo na zadnji steni
    # (desni del zadnje stene krasi slika nad kavčem)
    for i, x in enumerate((-0.45, 0.45)):
        panel = okvir(f"Panel_{i}", 0.7, 1.35, 0.025, 0.015, okras, senca=False)
        panel.local.position = (x, 1.8, ZADNJA_STENA_Z + 0.008)
        stene.add(panel)
    return stene


SIRINA_VRAT = 2.2  # steklena drsna vrata na sredini sprednje stene


def _sprednja_stena(stena_mat):
    """Sprednja stena: polna dela levo in desno, na sredini steklena drsna vrata do stropa."""
    z = GLOBINA_SOBE / 2
    stena = skupina("SprednjaStena", (0, 0, z + 0.05))
    crna = material(b.CRNA, hrapavost=0.45)
    pol_s, pol_v = SIRINA_SOBE / 2, SIRINA_VRAT / 2

    # Polna dela stene (mečeta senco; prosojnost za pogled ureja prosojne_stene.py)
    sirina_dela = pol_s - pol_v
    for ime, x in (("SprednjaStenaLevo", -pol_s + sirina_dela / 2), ("SprednjaStenaDesno", pol_s - sirina_dela / 2)):
        stena.add(kvader(ime, sirina_dela, VISINA_STEN, 0.1, stena_mat, (x, VISINA_STEN / 2, 0)))
    for ime, x in (("LetvicaSpredajLevo", -pol_s + sirina_dela / 2), ("LetvicaSpredajDesno", pol_s - sirina_dela / 2)):
        stena.add(kvader(ime, sirina_dela, 0.12, 0.03, crna, (x, 0.06, -0.065), senca=False))

    # Steklena vrata: prosojno steklo (ne meče senc, da sonce sveti v sobo)
    steklo_mat = gfx.MeshBasicMaterial(color="#22343A", opacity=0.08, alpha_mode="blend", depth_write=False)
    steklo = gfx.Mesh(gfx.box_geometry(SIRINA_VRAT, VISINA_STEN - 0.08, 0.015), steklo_mat, name="SteklenaPlosca")
    steklo.local.position = (0, VISINA_STEN / 2, 0)
    stena.add(steklo)

    # Okvir vrat: zgornji in spodnji profil, stebrički, ročaj
    stena.add(kvader("ProfilZgoraj", SIRINA_VRAT + 0.1, 0.08, 0.12, crna, (0, VISINA_STEN - 0.04, 0)))
    stena.add(kvader("ProfilSpodaj", SIRINA_VRAT + 0.1, 0.05, 0.12, crna, (0, 0.025, 0)))
    for i, x in enumerate((-pol_v, 0.0, pol_v)):
        stena.add(kvader(f"Stebricek_{i}", 0.06, VISINA_STEN, 0.12, crna, (x, VISINA_STEN / 2, 0)))
    stena.add(kvader("Rocaj", 0.025, 0.5, 0.04, kovina(b.ZLATA), (-0.15, 1.05, -0.08)))
    stena.add(kvader("RobSpredaj", SIRINA_SOBE + 0.2, 0.06, 0.14, crna, (0.05, VISINA_STEN + 0.03, 0)))
    return stena


# ---------------------------------------------------------------- okno
def _okno():
    """Okno na levi steni: črn okvir, svetlo steklo, bordo zavese, radiator in polica."""
    z_okna = (OKNO["z_min"] + OKNO["z_max"]) / 2
    y_okna = (OKNO["y_min"] + OKNO["y_max"]) / 2
    sirina = OKNO["z_max"] - OKNO["z_min"]
    visina = OKNO["y_max"] - OKNO["y_min"]
    x_stene = LEVA_STENA_X + 0.02

    okno = skupina("Okno", (x_stene, 0, z_okna))
    crna = material(b.CRNA, hrapavost=0.5)

    # Steklo je neosvetljeno (barva neba); ne meče senc, da sonce sveti skozenj.
    # Barvo spreminja soncni_cikel.py glede na uro (dan, mrak, noč).
    steklo = kvader("Steklo", 0.01, visina, sirina, material(b.STEKLO, osvetljen=False), (-0.03, y_okna, 0), senca=False)
    okno.add(steklo)

    okvir_okna = okvir("OkvirOkna", sirina + 0.08, visina + 0.08, 0.06, 0.05, crna)
    okvir_okna.local.position = (0.02, y_okna, 0)
    okvir_okna.local.euler_y = math.pi / 2  # iz ravnine xy v ravnino zy
    okno.add(okvir_okna)
    okno.add(kvader("Precka_navpicna", 0.04, visina, 0.035, crna, (0.02, y_okna, 0)))
    okno.add(kvader("Precka_vodoravna", 0.04, 0.035, sirina, crna, (0.02, y_okna + 0.1, 0)))

    # Okenska polica iz črnega marmorja
    okno.add(kvader("OkenskaPolica", 0.26, 0.05, sirina + 0.35, material(b.CRNA_MARMOR, hrapavost=0.25), (0.12, 0.96, 0)))

    # Črn radiator pod polico
    radiator = skupina("Radiator", (0.08, 0, 0))
    for i in range(11):
        z = -0.5 + i * 0.1
        radiator.add(kvader(f"Rebro_{i}", 0.07, 0.6, 0.06, crna, (0, 0.5, z)))
    radiator.add(kvader("RadiatorCev", 0.04, 0.04, 1.1, crna, (0, 0.22, 0)))
    okno.add(radiator)

    # Bordo zavese iz navpičnih valjev (gube) in zlat drog
    zavesa_mat = material(b.BORDO, hrapavost=0.95)
    for stran, z_zavese in (("Leva", -sirina / 2 - 0.28), ("Desna", sirina / 2 + 0.28)):
        zavesa = skupina(f"Zavesa{stran}", (0.12, 0, z_zavese))
        for i in range(5):
            zavesa.add(valj(f"Guba_{i}", 0.055, 0.05, 2.3, zavesa_mat, (0, 1.2, -0.16 + i * 0.08), segmenti=12))
        okno.add(zavesa)
    okno.add(lezec_valj("DrogZaZavese", 0.018, sirina + 1.0, kovina(b.ZLATA), (0.12, 2.42, 0)))
    for z in (-(sirina + 1.0) / 2, (sirina + 1.0) / 2):
        okno.add(krogla("DrogKonec", 0.035, kovina(b.ZLATA), (0.12, 2.42, z)))
    return okno


# ---------------------------------------------------------------- pohištvo
def _knjizna_polica():
    """Črna knjižna polica ob zadnji steni z bordo, bež in olivnimi knjigami."""
    sirina, visina, globina = 0.95, 2.0, 0.32
    polica = skupina("KnjiznaPolica", (-1.85, 0, ZADNJA_STENA_Z + globina / 2 + 0.01))
    crna = material(b.CRNA, hrapavost=0.55)

    polica.add(kvader("Hrbet", sirina, visina, 0.02, crna, (0, visina / 2, -globina / 2 + 0.01)))
    polica.add(kvader("StranLeva", 0.03, visina, globina, crna, (-sirina / 2, visina / 2, 0)))
    polica.add(kvader("StranDesna", 0.03, visina, globina, crna, (sirina / 2, visina / 2, 0)))

    barve_knjig = (b.BORDO, b.BORDO_TEMNA, b.BORDO_SVETLA, b.BEZ, b.BEZ_TEMNA, b.OLIVNA, b.CRNA)
    nakljucno = random.Random(3)
    visine_polic = [0.04, 0.44, 0.84, 1.24, 1.64, 1.98]
    for i, y in enumerate(visine_polic):
        polica.add(kvader(f"Polica_{i}", sirina, 0.03, globina, crna, (0, y, 0)))
        if i == len(visine_polic) - 1:
            break
        # Knjige na polici
        x = -sirina / 2 + 0.05
        konec = sirina / 2 - nakljucno.uniform(0.05, 0.3)
        while x < konec:
            debelina = nakljucno.uniform(0.03, 0.06)
            visina_knjige = nakljucno.uniform(0.22, 0.32)
            barva = nakljucno.choice(barve_knjig)
            polica.add(kvader(f"Knjiga_{i}", debelina, visina_knjige, 0.22, material(barva, hrapavost=0.7),
                              (x + debelina / 2, y + 0.015 + visina_knjige / 2, 0.02)))
            x += debelina + 0.004

    # Bež vaza na vrhu
    polica.add(valj("Vaza", 0.05, 0.07, 0.22, material(b.BEZ_SVETLA, hrapavost=0.4), (0.2, visina + 0.11, 0)))
    return polica


def _kavc():
    """Bordo kavč ob zadnji steni z olivnimi blazinami in zlatimi nogami."""
    sirina, globina = 2.1, 0.9
    kavc = skupina("Kavc", (1.35, 0, ZADNJA_STENA_Z + globina / 2 + 0.05))
    blago = material(b.BORDO, hrapavost=0.9)
    blago_svetlo = material(b.BORDO_SVETLA, hrapavost=0.9)

    kavc.add(kvader("Podnozje", sirina, 0.28, globina, blago, (0, 0.26, 0)))
    kavc.add(kvader("Naslonjalo", sirina, 0.6, 0.22, blago, (0, 0.62, -globina / 2 + 0.11)))
    kavc.add(kvader("RocajLevi", 0.2, 0.5, globina, blago, (-sirina / 2 + 0.1, 0.45, 0)))
    kavc.add(kvader("RocajDesni", 0.2, 0.5, globina, blago, (sirina / 2 - 0.1, 0.45, 0)))
    for i, x in enumerate((-0.42, 0.42)):
        kavc.add(kvader(f"Sedez_{i}", 0.8, 0.13, 0.62, blago_svetlo, (x, 0.465, 0.08)))
        kavc.add(kvader(f"Naslon_{i}", 0.8, 0.42, 0.14, blago_svetlo, (x, 0.74, -globina / 2 + 0.27)))

    # Olivni blazini
    for i, (x, kot) in enumerate(((-0.72, 0.25), (0.72, -0.25))):
        blazina = kvader(f"Blazina_{i}", 0.36, 0.32, 0.1, material(b.OLIVNA, hrapavost=0.95), (x, 0.7, -0.12))
        blazina.local.euler_z = kot
        kavc.add(blazina)

    # Bež knjiga na sedežu
    kavc.add(kvader("Knjiga", 0.25, 0.02, 0.18, material(b.BEZ_SVETLA), (0.5, 0.54, 0.15)))

    # Zlate noge
    for i, (x, z) in enumerate(((-1, -0.38), (1, -0.38), (-1, 0.38), (1, 0.38))):
        kavc.add(valj(f"Noga_{i}", 0.02, 0.03, 0.12, kovina(b.ZLATA), (x, 0.06, z), segmenti=12))
    return kavc


def _slika():
    """Slika nad kavčem: zlat okvir, bež platno, bordo in črni krogi."""
    sirina, visina = 1.3, 0.8
    slika = skupina("Slika", (1.35, 1.9, ZADNJA_STENA_Z + 0.03))
    slika.add(kvader("Platno", sirina, visina, 0.015, material(b.BEZ_SVETLA, hrapavost=0.9), (0, 0, 0)))
    okvir_slike = okvir("OkvirSlike", sirina + 0.08, visina + 0.08, 0.05, 0.04, kovina(b.ZLATA))
    slika.add(okvir_slike)

    krogi = ((-0.42, 0.15, 0.17), (-0.12, -0.12, 0.13), (0.2, 0.18, 0.15), (0.45, -0.15, 0.12), (-0.5, -0.25, 0.08))
    for i, (x, y, r) in enumerate(krogi):
        slika.add(lezec_valj(f"Krog_{i}", r, 0.006, material(b.BORDO, hrapavost=0.8), (x, y, 0.011), segmenti=32))
        slika.add(lezec_valj(f"Sredisce_{i}", r * 0.4, 0.006, material(b.CRNA), (x, y, 0.016), segmenti=24))
    return slika


def _stenski_svetilki():
    svetilki = gfx.Group(name="StenskiSvetilki")
    for i, x in enumerate((0.3, 2.4)):
        s = skupina(f"StenskaSvetilka_{i}", (x, 2.0, ZADNJA_STENA_Z + 0.06))
        s.add(kvader("Nosilec", 0.06, 0.1, 0.03, kovina(b.ZLATA), (0, 0, -0.03)))
        s.add(valj("Sencnik", 0.07, 0.05, 0.12, material(b.BEZ_SVETLA, osvetljen=False), (0, 0.04, 0.04), senca=False))
        s.add(skupina(f"LucStenske_{i}", (0, 0.0, 0.15)))
        svetilki.add(s)
    return svetilki


def _talna_svetilka():
    """Talna svetilka desno od kavča; vrne tudi skupino, kamor scena doda luč."""
    svetilka = skupina("TalnaSvetilka", (2.7, 0, -1.55))
    zlata = kovina(b.ZLATA)
    svetilka.add(valj("Podstavek", 0.16, 0.16, 0.03, zlata, (0, 0.015, 0)))
    svetilka.add(valj("Drog", 0.012, 0.012, 1.5, zlata, (0, 0.78, 0), segmenti=12, senca=False))
    svetilka.add(valj("Sencnik", 0.24, 0.16, 0.32, material(b.BEZ_SVETLA, osvetljen=False), (0, 1.6, 0), senca=False))
    luc = skupina("LucSvetilke", (0, 1.62, 0))  # nad drogom, v senčniku
    svetilka.add(luc)

    # Črna stranska mizica s svečo
    mizica = skupina("StranskaMizica", (-0.15, 0, 0.55))
    mizica.add(valj("Plosca", 0.22, 0.22, 0.03, material(b.CRNA_MARMOR, hrapavost=0.25), (0, 0.55, 0)))
    mizica.add(valj("Noga", 0.02, 0.02, 0.54, zlata, (0, 0.27, 0), segmenti=12))
    mizica.add(valj("Osnova", 0.14, 0.14, 0.02, zlata, (0, 0.01, 0)))
    mizica.add(valj("Sveca", 0.035, 0.035, 0.1, material(b.BEZ_SVETLA), (0, 0.615, 0), segmenti=16))
    svetilka.add(mizica)
    return svetilka, luc


def _preproga():
    """Bordo preproga s črnimi in bež robovi (ploski okvirji)."""
    sirina, globina = 2.7, 1.9
    preproga = skupina("Preproga", (0.75, 0.0, -0.15))
    preproga.add(kvader("Osnova", sirina, 0.012, globina, material(b.BORDO_TEMNA, hrapavost=1.0), (0, 0.016, 0), senca=False))

    def ploski_okvir(ime, s, g, debelina, barva, y):
        o = okvir(ime, s, g, debelina, 0.004, material(barva, hrapavost=1.0), senca=False)
        o.local.euler_x = -math.pi / 2  # iz ravnine xy na tla (xz)
        o.local.y = y
        return o

    preproga.add(ploski_okvir("RobCrni", sirina - 0.1, globina - 0.1, 0.07, b.CRNA, 0.024))
    preproga.add(ploski_okvir("RobBez", sirina - 0.32, globina - 0.32, 0.04, b.BEZ, 0.024))
    preproga.add(ploski_okvir("RobCrniNotranji", sirina - 0.42, globina - 0.42, 0.03, b.CRNA, 0.024))
    preproga.add(ploski_okvir("Sredina", sirina - 1.3, globina - 1.0, 0.04, b.BEZ, 0.024))
    return preproga


def _klubska_mizica():
    """Svetla marmorna mizica z zlatimi nogami. Vrne mizico in sidro na vrhu."""
    sirina, globina, visina = 1.3, 0.7, 0.45
    mizica = skupina("KlubskaMizica", (0.75, 0, -0.15))
    mizica.add(kvader("Plosca", sirina, 0.04, globina, material(b.MARMOR_SVETEL, hrapavost=0.25, kovinskost=0.05), (0, visina, 0)))
    mizica.add(kvader("SpodnjaPolica", sirina - 0.12, 0.02, globina - 0.12, material(b.MARMOR_SVETEL_TEMNI, hrapavost=0.4), (0, 0.12, 0)))
    for i, (x, z) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
        mizica.add(valj(f"Noga_{i}", 0.014, 0.014, visina, kovina(b.ZLATA),
                        (x * (sirina / 2 - 0.06), visina / 2, z * (globina / 2 - 0.06)), segmenti=12))
    vrh = skupina("Sidro_mizica", (0, visina + 0.02, 0))
    mizica.add(vrh)
    return mizica, vrh


def _pisalna_miza():
    """Črna pisalna miza ob levi steni (spredaj) za monitor. Vrne mizo in sidro."""
    sirina, globina, visina = 0.65, 1.25, 0.76
    miza = skupina("PisalnaMiza", (LEVA_STENA_X + sirina / 2 + 0.05, 0, 1.4))
    miza.add(kvader("Plosca", sirina, 0.04, globina, material(b.CRNA, hrapavost=0.45), (0, visina, 0)))
    for i, (x, z) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
        miza.add(valj(f"Noga_{i}", 0.016, 0.016, visina, kovina(b.ZLATA),
                      (x * (sirina / 2 - 0.05), visina / 2, z * (globina / 2 - 0.05)), segmenti=12))
    # Olivni stol
    stol = skupina("Stol", (0.6, 0, 0.1))
    stol.add(kvader("Sedez", 0.45, 0.07, 0.45, material(b.OLIVNA, hrapavost=0.95), (0, 0.46, 0)))
    stol.add(kvader("Naslon", 0.07, 0.45, 0.45, material(b.OLIVNA, hrapavost=0.95), (0.2, 0.72, 0)))
    for i, (x, z) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
        stol.add(valj(f"Noga_{i}", 0.014, 0.014, 0.43, kovina(b.ZLATA), (x * 0.19, 0.215, z * 0.19), segmenti=10))
    miza.add(stol)

    vrh = skupina("Sidro_pisalna_miza", (0, visina + 0.02, -0.15))
    miza.add(vrh)
    return miza, vrh
