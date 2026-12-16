"""Rezervni (proceduralni) modeli.

Uporabijo se, dokler v mapi ui/modeli/ ni .glb datoteke iz Blenderja.
Deli imajo enaka imena, kot jih morajo imeti modeli iz Blenderja
(npr. "Listi", "Ekran", "LED"), da ostala koda deluje z obojimi.
Vsak model stoji na y = 0 (dno modela je na podlagi).
"""

import math

import pygfx as gfx

from . import barve as b
from .geometrija import material, kovina, kvader, valj, lezec_valj, krogla, skupina


def loncek_z_rastlino():
    """Črn lonček z zlatim robom in rastlino z olivno zelenimi listi."""
    model = gfx.Group(name="LoncekZRastlino")
    model.add(valj("Loncek", 0.1, 0.14, 0.26, material(b.CRNA, hrapavost=0.4), (0, 0.13, 0)))
    model.add(valj("RobLoncka", 0.145, 0.145, 0.02, kovina(b.ZLATA), (0, 0.255, 0)))
    model.add(valj("Zemlja", 0.13, 0.13, 0.01, material("#2B1D14"), (0, 0.255, 0), senca=False))

    rastlina = skupina("Rastlina", (0, 0.26, 0))
    steblo_mat = material(b.OLIVNA_TEMNA, hrapavost=0.8)
    # Vsi listi imajo skupen material -> detekcija spremeni barvo vseh naenkrat
    listi_mat = material("#5F8A2E", hrapavost=0.6)
    listi = gfx.Group(name="Listi")

    stevilo_listov = 11
    for i in range(stevilo_listov):
        kot = i * 2.4  # zlati kot, da so listi enakomerno razporejeni
        visina = 0.12 + 0.42 * (i / stevilo_listov)
        dolzina = 0.17 - 0.06 * (i / stevilo_listov)

        # Steblo do lista
        pecelj = valj(f"Pecelj_{i}", 0.006, 0.004, visina, steblo_mat, (0, visina / 2, 0), segmenti=6)
        rastlina.add(pecelj)

        # Vrtišče lista je na vrhu peclja, list je zamaknjen navzven in nagnjen navzgor
        vrtisce = skupina(f"VrtisceLista_{i}", (0, visina, 0))
        vrtisce.local.euler_y = kot
        list_ = krogla(f"List_{i}", 1.0, listi_mat, (dolzina * 0.9, 0.02, 0), segmenti=16)
        list_.local.scale = (dolzina, 0.012, dolzina * 0.42)
        list_.local.euler_z = 0.35 + 0.25 * (i % 3) / 2
        vrtisce.add(list_)
        listi.add(vrtisce)

    rastlina.add(listi)
    model.add(rastlina)
    return model


def zalivalka():
    """Olivna zalivalka z dulcem, glavo za prho in črnim ročajem."""
    model = gfx.Group(name="Zalivalka")
    olivna = material(b.OLIVNA, hrapavost=0.45, kovinskost=0.2)
    olivna_temna = material(b.OLIVNA_TEMNA, hrapavost=0.45, kovinskost=0.2)

    model.add(valj("Telo", 0.095, 0.085, 0.2, olivna, (0, 0.1, 0)))
    model.add(valj("Odprtina", 0.06, 0.06, 0.012, olivna_temna, (-0.02, 0.205, 0)))
    model.add(valj("Obroc", 0.097, 0.097, 0.012, kovina(b.ZLATA), (0, 0.06, 0)))

    # Dulec: nagnjen valj, ki izhaja iz spodnjega dela telesa
    dulec = skupina("DulecVrtisce", (0.07, 0.06, 0))
    dulec.local.euler_z = -0.85
    cev = valj("Dulec", 0.022, 0.012, 0.26, olivna, (0, 0.13, 0), segmenti=16)
    dulec.add(cev)
    dulec.add(valj("Prha", 0.012, 0.035, 0.035, olivna_temna, (0, 0.27, 0), segmenti=16))
    model.add(dulec)

    # Ročaj: lok iz majhnih krogel nad zadnjim delom telesa
    rocaj = gfx.Group(name="Rocaj")
    rocaj_mat = material(b.CRNA, hrapavost=0.5)
    sredisce_x, sredisce_y, polmer = -0.035, 0.2, 0.065
    for i in range(22):
        kot = math.pi * i / 21
        x = sredisce_x + polmer * math.cos(kot)
        y = sredisce_y + polmer * math.sin(kot)
        rocaj.add(krogla(f"RocajDel_{i}", 0.011, rocaj_mat, (x, y, 0), segmenti=8))
    model.add(rocaj)
    return model


def datalogger():
    """Črn DataLogger s svetlobnim senzorjem, temperaturno sondo in LED."""
    model = gfx.Group(name="DataLogger")
    model.add(kvader("Ohisje", 0.18, 0.06, 0.12, material(b.CRNA, hrapavost=0.35), (0, 0.03, 0)))
    model.add(kvader("Napis", 0.1, 0.002, 0.05, material(b.BEZ), (-0.02, 0.061, 0), senca=False))
    model.add(valj("SvetlobniSenzor", 0.014, 0.014, 0.016, material(b.BEZ_SVETLA, hrapavost=0.3), (0.06, 0.068, -0.02)))
    model.add(valj("SvetlobniSenzorOkno", 0.009, 0.009, 0.004, material("#F7F3E8", osvetljen=False), (0.06, 0.078, -0.02), senca=False))
    model.add(lezec_valj("TemperaturnaSonda", 0.004, 0.11, kovina(b.ZLATA), (0.07, 0.02, 0.11), segmenti=8))
    model.add(krogla("LED", 0.007, material("#7CFC6A", osvetljen=False), (-0.07, 0.04, 0.061), segmenti=10, senca=False))
    return model


def monitor():
    """Črn monitor; "Ekran" ima svoj material za kasnejši prikaz grafov."""
    model = gfx.Group(name="Monitor")
    crna = material(b.CRNA, hrapavost=0.35)
    model.add(kvader("Podstavek", 0.24, 0.015, 0.15, crna, (0, 0.0075, 0)))
    model.add(valj("Vrat", 0.016, 0.016, 0.2, crna, (0, 0.11, -0.02), segmenti=12))
    model.add(kvader("Okvir", 0.62, 0.37, 0.03, crna, (0, 0.38, 0)))
    model.add(kvader("Ekran", 0.58, 0.33, 0.004, material("#1F2A24", osvetljen=False), (0, 0.38, 0.016), senca=False))
    return model


# ime modela -> funkcija, ki ustvari rezervni model
REZERVNI_MODELI = {
    "loncek": loncek_z_rastlino,
    "zalivalka": zalivalka,
    "datalogger": datalogger,
    "zalivalni_sistem": datalogger,  # dokler ni .glb, je na mizici preprost DataLogger
    "monitor": monitor,
}
