"""Postavitev 3D modelov v sobo.

Vsak model je otrok sidra na pohištvu (hierarhija scene):
    KlubskaMizica -> Sidro_mizica -> LoncekZRastlino, ZalivalniSistem, Zalivalka
    PisalnaMiza   -> Sidro_pisalna_miza -> Monitor
Če premaknemo mizico, se z njo premaknejo tudi modeli na njej.
"""

import math
from dataclasses import dataclass

import pygfx as gfx

from .nalagalnik import nalozi_model


@dataclass
class OpisModela:
    ime: str               # ključ modela (uporablja se tudi za rezervni model)
    datoteka: str          # ime .glb datoteke v ui/modeli/
    sidro: str             # na katero pohištvo ga postavimo
    pozicija: tuple        # pozicija glede na sidro
    zasuk_y: float         # zasuk okoli navpične osi (radiani)
    ciljna_visina: float   # višina modela v metrih (za .glb iz Blenderja)


MODELI = [
    OpisModela("loncek", "loncek.glb", "mizica", (0.04, 0, -0.03), 0.0, 0.55),
    OpisModela("zalivalni_sistem", "zalivalni_sistem.glb", "mizica", (-0.42, 0, 0.02), 0.0, 0.3),
    OpisModela("zalivalka", "zalivalka.glb", "mizica", (0.46, 0, 0.08), 0.0, 0.22),
    OpisModela("monitor", "monitor.glb", "pisalna_miza", (-0.05, 0, 0), math.pi / 2, 0.55),
]


def postavi_modele(sidra):
    """Naloži vse modele in jih obesi na sidra. Vrne slovar ime -> (objekt, vir)."""
    modeli = {}
    for opis in MODELI:
        objekt, vir = nalozi_model(opis.ime, opis.datoteka, opis.ciljna_visina)

        # Ovojna skupina: nalagalnik lahko spremeni pozicijo/merilo modela,
        # postavitev pa premika le ovoj.
        ovoj = gfx.Group(name=f"Postavitev_{opis.ime}")
        ovoj.local.position = opis.pozicija
        ovoj.local.euler_y = opis.zasuk_y
        ovoj.add(objekt)

        sidra[opis.sidro].add(ovoj)
        modeli[opis.ime] = (objekt, vir)
    return modeli
