"""Dvorišče okoli hiše: trata, temelj, terasa pred stekleno steno, pot,
cvetlične grede, grmovje in različna drevesa (listavci, iglavci, breze).

Terasa je pred stekleno steno (+z). Drevesa so razporejena naključno
(s fiksnim semenom), vendar ne na terasi, poti ali preblizu hiše.
"""

import math
import random

import pygfx as gfx

from . import barve as b
from .geometrija import material, kvader, valj, krogla, skupina
from .okolje import SIRINA_SOBE, GLOBINA_SOBE

VELIKOST_VRTA = 420.0
GLOBINA_TERASE = 2.6
Y_TRATE = -0.12

# Skupni materiali (manj objektov za GPU)
TRATA = material("#6C8A3C", hrapavost=1.0)
TRATA_TEMNA = material("#5A7632", hrapavost=1.0)
LUBJE = material("#4A3626", hrapavost=0.95)
LUBJE_BREZE = material("#E8E4DA", hrapavost=0.8)
KROSNJE = [material(c, hrapavost=0.9) for c in ("#5C7A2E", "#6B8A35", "#4E6B28", "#7A9440")]
IGLICE = [material(c, hrapavost=0.9) for c in ("#2F4A26", "#35532A", "#3E5E30")]
KROSNJA_BREZE = material("#93A84E", hrapavost=0.9)
GRM = [material(c, hrapavost=0.95) for c in ("#55722C", "#4B6627", "#667F34")]
CVETOVI = [material(c, hrapavost=0.7) for c in (b.BORDO_SVETLA, b.BEZ_SVETLA, "#D9B44A", "#F2EEE4", "#9B3B52")]
ZEMLJA = material("#3B2A1E", hrapavost=1.0)


def ustvari_dvorisce():
    vrt = gfx.Group(name="Dvorisce")
    nakljucno = random.Random(11)

    vrt.add(_trata(nakljucno))
    vrt.add(_temelj())
    vrt.add(_terasa())
    vrt.add(_pot())
    vrt.add(_grede(nakljucno))
    vrt.add(_zivica())

    drevesa = gfx.Group(name="Drevesa")
    for i, (x, z, vrsta, velikost) in enumerate(_polozaji_dreves(nakljucno)):
        if vrsta == "listavec":
            drevo = _listavec(i, velikost, nakljucno)
        elif vrsta == "iglavec":
            drevo = _iglavec(i, velikost)
        else:
            drevo = _breza(i, velikost)
        drevo.local.position = (x, Y_TRATE, z)
        drevo.local.euler_y = nakljucno.uniform(0, 2 * math.pi)
        drevesa.add(drevo)
    vrt.add(drevesa)

    grmi = gfx.Group(name="Grmovje")
    for i, (x, z) in enumerate(_polozaji_grmov(nakljucno)):
        grmi.add(_grm(i, nakljucno.uniform(0.6, 1.1), nakljucno, (x, Y_TRATE, z)))
    vrt.add(grmi)
    return vrt


# ---------------------------------------------------------------- tla
def _trata(nakljucno):
    trata = gfx.Group(name="Trata")
    trata.add(kvader("TrataPodlaga", VELIKOST_VRTA, 0.02, VELIKOST_VRTA, TRATA, (0, Y_TRATE - 0.01, 0), senca=False))
    # Temnejše lise za bolj naraven videz
    for i in range(40):
        x, z = nakljucno.uniform(-30, 30), nakljucno.uniform(-30, 30)
        if abs(x) < 4.5 and -4 < z < 6:
            continue
        r = nakljucno.uniform(1.0, 3.5)
        trata.add(valj(f"Lisa_{i}", r, r, 0.005, TRATA_TEMNA, (x, Y_TRATE + 0.003, z), segmenti=20, senca=False))
    return trata


def _temelj():
    """Temelj hiše, da tla sobe ne lebdijo nad trato."""
    return kvader("Temelj", SIRINA_SOBE + 0.3, 0.12, GLOBINA_SOBE + 0.3, material("#3A3633", hrapavost=0.9),
                  (0.05, -0.07, -0.05), senca=False)


def _terasa():
    """Lesena terasa pred stekleno steno z mizico, stoloma in koriti."""
    z0 = GLOBINA_SOBE / 2 + 0.05
    terasa = skupina("Terasa", (0, 0, z0 + GLOBINA_TERASE / 2))
    sirina_deske = 0.18
    st_desk = int(GLOBINA_TERASE / sirina_deske)
    for i in range(st_desk):
        z = -GLOBINA_TERASE / 2 + sirina_deske * (i + 0.5)
        barva = b.LES_TERASA[i % len(b.LES_TERASA)]
        terasa.add(kvader(f"DeskaTerase_{i}", SIRINA_SOBE + 0.4, 0.04, sirina_deske - 0.012,
                          material(barva, hrapavost=0.7), (0.05, -0.05, z), senca=False))
    terasa.add(kvader("RobTerase", SIRINA_SOBE + 0.5, 0.08, 0.06, material(b.CRNA), (0.05, -0.08, GLOBINA_TERASE / 2)))

    # Črna okrogla mizica in olivna stola
    mizica = skupina("ZunanjaMizica", (1.2, -0.03, 0.2))
    mizica.add(valj("Plosca", 0.4, 0.4, 0.03, material(b.CRNA, hrapavost=0.4), (0, 0.72, 0)))
    mizica.add(valj("Noga", 0.03, 0.03, 0.7, material(b.CRNA), (0, 0.36, 0), segmenti=12))
    mizica.add(valj("Osnova", 0.25, 0.25, 0.02, material(b.CRNA), (0, 0.01, 0)))
    mizica.add(valj("Skodelica", 0.04, 0.035, 0.08, material(b.BEZ_SVETLA), (0.1, 0.775, 0.05), segmenti=16))
    terasa.add(mizica)
    for i, (x, kot) in enumerate(((0.45, math.pi / 2), (1.95, -math.pi / 2))):
        stol = skupina(f"ZunanjiStol_{i}", (x, -0.03, 0.2))
        stol.local.euler_y = kot
        stol.add(kvader("Sedez", 0.48, 0.06, 0.48, material(b.OLIVNA, hrapavost=0.9), (0, 0.45, 0)))
        stol.add(kvader("Naslon", 0.48, 0.45, 0.06, material(b.OLIVNA, hrapavost=0.9), (0, 0.7, -0.22)))
        for j, (dx, dz) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
            stol.add(valj(f"Noga_{j}", 0.015, 0.015, 0.43, material(b.CRNA), (dx * 0.2, 0.215, dz * 0.2), segmenti=8))
        terasa.add(stol)

    # Črni koriti z olivnim grmičkom na vogalih terase
    for i, x in enumerate((-SIRINA_SOBE / 2 + 0.3, -SIRINA_SOBE / 2 + 1.0)):
        korito = skupina(f"Korito_{i}", (x, -0.03, 0.6))
        korito.add(valj("Lonec", 0.22, 0.28, 0.5, material(b.CRNA, hrapavost=0.5), (0, 0.25, 0)))
        korito.add(krogla("Grmicek", 0.32, GRM[i % len(GRM)], (0, 0.68, 0), segmenti=14))
        terasa.add(korito)
    return terasa


def _pot():
    """Pot iz kamnitih plošč od terase v vrt."""
    pot = gfx.Group(name="Pot")
    kamen = material("#C9BFAE", hrapavost=0.95)
    z = GLOBINA_SOBE / 2 + GLOBINA_TERASE + 0.5
    for i in range(10):
        x = 0.15 * math.sin(i * 0.9)
        pot.add(valj(f"Plosca_{i}", 0.34, 0.34, 0.03, kamen, (x, Y_TRATE + 0.015, z + i * 0.75), segmenti=10, senca=False))
    return pot


def _grede(nakljucno):
    """Cvetlični gredi levo in desno od terase."""
    grede = gfx.Group(name="CvetlicneGrede")
    z_sredina = GLOBINA_SOBE / 2 + GLOBINA_TERASE / 2
    for stran, x in (("Leva", -SIRINA_SOBE / 2 - 0.75), ("Desna", SIRINA_SOBE / 2 + 0.85)):
        greda = skupina(f"Greda{stran}", (x, Y_TRATE, z_sredina))
        greda.add(kvader("Zemlja", 0.9, 0.1, GLOBINA_TERASE + 1.5, ZEMLJA, (0, 0.05, 0), senca=False))
        greda.add(kvader("Robnik", 1.0, 0.14, GLOBINA_TERASE + 1.6, material(b.CRNA_MARMOR), (0, 0.04, 0), senca=False))
        for j in range(26):
            dx = nakljucno.uniform(-0.35, 0.35)
            dz = nakljucno.uniform(-(GLOBINA_TERASE + 1.3) / 2, (GLOBINA_TERASE + 1.3) / 2)
            visina = nakljucno.uniform(0.15, 0.4)
            greda.add(valj(f"Steblo_{j}", 0.008, 0.008, visina, KROSNJE[0], (dx, 0.1 + visina / 2, dz), segmenti=5))
            greda.add(krogla(f"Cvet_{j}", nakljucno.uniform(0.04, 0.07), nakljucno.choice(CVETOVI),
                             (dx, 0.1 + visina, dz), segmenti=8))
        grede.add(greda)
    return grede


def _zivica():
    """Nizka živa meja za hišo."""
    meja = gfx.Group(name="ZivaMeja")
    for i in range(7):
        x = -9 + i * 3
        meja.add(kvader(f"Meja_{i}", 2.9, 1.1, 0.8, GRM[1], (x, Y_TRATE + 0.55, -9.5)))
    return meja


# ---------------------------------------------------------------- drevesa
def _prost_prostor(x, z, ze_postavljeni, razdalja):
    # Ne na hišo, teraso, pot in grede
    if -5.5 < x < 5.5 and -5.0 < z < GLOBINA_SOBE / 2 + GLOBINA_TERASE + 1.5:
        return False
    if abs(x) < 1.8 and z > 0:
        return False
    if -10.3 < z < -8.7 and -10.5 < x < 10.5:  # živa meja
        return False
    # Pred oknom (jug, -x) ni dreves, da zimsko sonce sveti v sobo
    if x < -3 and -10 < z < 8:
        return False
    return all((x - px) ** 2 + (z - pz) ** 2 > razdalja ** 2 for px, pz in ze_postavljeni)


def _polozaji_dreves(nakljucno):
    drevesa = [
        (-5.0, -9.0, "breza", 5.5),       # breza za oknom, ob strani
        (7.0, -6.0, "listavec", 6.5),     # velik listavec za hišo
        (-9.0, 9.5, "iglavec", 6.0),
    ]
    postavljeni = [(x, z) for x, z, _, _ in drevesa]
    poskusi = 0
    while len(drevesa) < 30 and poskusi < 2000:
        poskusi += 1
        kot = nakljucno.uniform(0, 2 * math.pi)
        r = nakljucno.uniform(7.0, 26.0)
        x, z = r * math.cos(kot), r * math.sin(kot)
        if not _prost_prostor(x, z, postavljeni, 3.2):
            continue
        vrsta = nakljucno.choices(("listavec", "iglavec", "breza"), weights=(5, 3, 2))[0]
        drevesa.append((x, z, vrsta, nakljucno.uniform(3.8, 6.5)))
        postavljeni.append((x, z))
    return drevesa


def _polozaji_grmov(nakljucno):
    grmi, poskusi = [], 0
    while len(grmi) < 18 and poskusi < 2000:
        poskusi += 1
        kot = nakljucno.uniform(0, 2 * math.pi)
        r = nakljucno.uniform(5.0, 14.0)
        x, z = r * math.cos(kot), r * math.sin(kot)
        if _prost_prostor(x, z, grmi, 1.6):
            grmi.append((x, z))
    return grmi


def _listavec(i, visina, nakljucno):
    drevo = gfx.Group(name=f"Listavec_{i}")
    deblo = visina * 0.45
    drevo.add(valj("Deblo", 0.16, 0.11, deblo, LUBJE, (0, deblo / 2, 0), segmenti=10))
    for j in range(3):
        r = visina * nakljucno.uniform(0.22, 0.3)
        pozicija = (nakljucno.uniform(-0.4, 0.4), deblo + r * 0.7 + j * visina * 0.12, nakljucno.uniform(-0.4, 0.4))
        drevo.add(krogla(f"Krosnja_{j}", r, nakljucno.choice(KROSNJE), pozicija, segmenti=14))
    return drevo


def _iglavec(i, visina):
    drevo = gfx.Group(name=f"Iglavec_{i}")
    drevo.add(valj("Deblo", 0.12, 0.09, visina * 0.25, LUBJE, (0, visina * 0.125, 0), segmenti=8))
    for j in range(3):
        r = visina * (0.3 - j * 0.07)
        v = visina * 0.38
        y = visina * 0.2 + j * visina * 0.22 + v / 2
        drevo.add(valj(f"Stozec_{j}", r, 0.0, v, IGLICE[j % len(IGLICE)], (0, y, 0), segmenti=12))
    return drevo


def _breza(i, visina):
    drevo = gfx.Group(name=f"Breza_{i}")
    deblo = visina * 0.6
    drevo.add(valj("Deblo", 0.09, 0.06, deblo, LUBJE_BREZE, (0, deblo / 2, 0), segmenti=10))
    for j in range(4):
        drevo.add(valj(f"Proga_{j}", 0.092, 0.092, 0.04, material(b.CRNA), (0, 0.5 + j * deblo * 0.2, 0), segmenti=10, senca=False))
    krosnja = krogla("Krosnja", 1.0, KROSNJA_BREZE, (0, deblo + visina * 0.12, 0), segmenti=14)
    krosnja.local.scale = (visina * 0.2, visina * 0.32, visina * 0.2)
    drevo.add(krosnja)
    return drevo


def _grm(i, velikost, nakljucno, pozicija):
    grm = skupina(f"Grm_{i}", pozicija)
    for j in range(3):
        r = velikost * nakljucno.uniform(0.35, 0.55)
        grm.add(krogla(f"Del_{j}", r, nakljucno.choice(GRM),
                       (nakljucno.uniform(-0.3, 0.3) * velikost, r * 0.8, nakljucno.uniform(-0.3, 0.3) * velikost),
                       segmenti=12))
    return grm
