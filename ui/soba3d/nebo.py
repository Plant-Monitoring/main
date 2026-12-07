"""Nebo: barvni preliv ozadja, sonce, luna in zvezde.

Vse se spreminja s časom dneva (kliče ga soncni_cikel.py). Sonce in luna sta
krogli na velikem nebesnem svodu okoli hiše, zato ju vidimo, ko sobo
zavrtimo ali oddaljimo kamero.
"""

import random

import numpy as np
import pygfx as gfx

POLMER_NEBA = 140.0

# (spodnja barva ob obzorju, zgornja barva)
NEBO_NOC = ("#141B33", "#04071A")
NEBO_MRAK = ("#F0A46E", "#34457A")
NEBO_DAN = ("#D4E6EE", "#5E9BD4")


def _rgb(barva):
    c = gfx.Color(barva)
    return np.array([c.r, c.g, c.b])


def _mesaj(a, b, t):
    return tuple(_rgb(a) * (1 - t) + _rgb(b) * t)


def _gladko(a, b, x):
    t = min(max((x - a) / (b - a), 0.0), 1.0)
    return t * t * (3 - 2 * t)


class Nebo:
    def __init__(self, scena):
        # Ozadje s prelivom od obzorja (spodaj) do vrha (zgoraj)
        self.material_ozadja = gfx.BackgroundMaterial(*NEBO_DAN)
        self.ozadje = gfx.Background(None, self.material_ozadja, name="Nebo")
        scena.add(self.ozadje)

        # Sonce: svetlo jedro in mehak sij (aditivno)
        self.sonce = gfx.Group(name="SonceNaNebu")
        self.jedro = gfx.Mesh(gfx.sphere_geometry(3.2, 24, 12), gfx.MeshBasicMaterial(color="#FFF1C4"), name="SoncnoJedro")
        self.sij_mat = gfx.MeshBasicMaterial(color="#FFC46B", opacity=0.35, alpha_mode="add", depth_write=False)
        self.sij = gfx.Mesh(gfx.sphere_geometry(7.5, 24, 12), self.sij_mat, name="SoncniSij")
        self.sonce.add(self.sij, self.jedro)
        scena.add(self.sonce)

        # Luna
        self.luna_mat = gfx.MeshBasicMaterial(color="#E4E8F2", opacity=1.0, alpha_mode="blend")
        self.luna = gfx.Mesh(gfx.sphere_geometry(2.2, 20, 10), self.luna_mat, name="Luna")
        scena.add(self.luna)

        # Zvezde na zgornji polovici neba
        nakljucno = random.Random(5)
        tocke = []
        for _ in range(450):
            smer = np.array([nakljucno.gauss(0, 1), abs(nakljucno.gauss(0, 1)) + 0.05, nakljucno.gauss(0, 1)])
            tocke.append(smer / np.linalg.norm(smer) * POLMER_NEBA * 1.1)
        self.zvezde_mat = gfx.PointsMaterial(size=2.0, color="#FFFFFF", opacity=0.0, alpha_mode="blend")
        self.zvezde = gfx.Points(gfx.Geometry(positions=np.array(tocke, np.float32)), self.zvezde_mat, name="Zvezde")
        scena.add(self.zvezde)

    def posodobi(self, smer_sonca, visina_sonca):
        # Barva neba
        if visina_sonca < -2:
            t = _gladko(-14, -2, visina_sonca)
            spodaj, zgoraj = _mesaj(NEBO_NOC[0], NEBO_MRAK[0], t), _mesaj(NEBO_NOC[1], NEBO_MRAK[1], t)
        else:
            t = _gladko(-2, 16, visina_sonca)
            spodaj, zgoraj = _mesaj(NEBO_MRAK[0], NEBO_DAN[0], t), _mesaj(NEBO_MRAK[1], NEBO_DAN[1], t)
        self.material_ozadja.set_colors(spodaj, zgoraj)

        # Sonce na nebu (nizko sonce je bolj oranžno)
        self.sonce.local.position = tuple(smer_sonca * POLMER_NEBA)
        self.sonce.visible = visina_sonca > -4
        nizko = 1 - _gladko(0, 25, visina_sonca)
        self.jedro.material.color = _mesaj("#FFF6D8", "#FFB25E", nizko)
        self.sij_mat.color = _mesaj("#FFE2A0", "#FF9A4A", nizko)

        # Luna na nasprotni strani neba, ponoči; zvezde se prižgejo v temi
        noc = 1 - _gladko(-10, 0, visina_sonca)
        smer_lune = -smer_sonca.copy()
        smer_lune[1] = max(smer_lune[1], 0.35)
        smer_lune /= np.linalg.norm(smer_lune)
        self.luna.local.position = tuple(smer_lune * POLMER_NEBA * 0.95)
        self.luna.visible = noc > 0.01
        self.luna_mat.opacity = noc
        self.zvezde.visible = noc > 0.01
        self.zvezde_mat.opacity = noc
