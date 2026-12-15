"""Postavitev 3D modelov v sobo.

Vsak model je otrok sidra na pohištvu (hierarhija scene):
    KlubskaMizica -> Sidro_mizica -> LoncekZRastlino, DataLogger
    PisalnaMiza   -> Sidro_pisalna_miza -> Monitor
    Soba          -> Sidro_tla -> Zalivalka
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
    OpisModela("loncek", "loncek.glb", "mizica", (0.05, 0, 0.0), 0.0, 0.55),
    OpisModela("datalogger", "datalogger.glb", "mizica", (-0.38, 0, 0.1), 0.35, 0.08),
    OpisModela("zalivalka", "zalivalka.glb", "tla", (1.75, 0.03, 0.45), math.pi, 0.3),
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
