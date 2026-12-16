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
from .mere import SIRINA_SOBE, GLOBINA_SOBE, VISINA_STEN, ZADNJA_STENA_Z, LEVA_STENA_X  # noqa: F401
from .pohistvo import (
    _knjizna_polica, _kavc, _slika, _stenski_svetilki, _talna_svetilka, _preproga,
    _klubska_mizica, _pisalna_miza, _polica_priporocil,
)
from .geometrija import material, kovina, kvader, valj, lezec_valj, krogla, okvir, skupina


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

    polica_prip, sidra_police = _polica_priporocil()
    soba.add(polica_prip)
    sidra["polica_priporocil"] = sidra_police
    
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
