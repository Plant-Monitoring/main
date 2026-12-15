"""Pomožne funkcije za osnovna telesa (kvader, valj, krogla, okvir) in materiale.

pygfx valj in stožec sta privzeto usmerjena po osi z. Za pohištvo in modele
ju potrebujemo pokonci (os y), zato geometrijo enkrat zavrtimo v
_pokonci() in nato uporabljamo kot običajno.
"""

import numpy as np
import pygfx as gfx


def material(barva, hrapavost=0.8, kovinskost=0.0, osvetljen=True):
    """Ustvari material. osvetljen=False pomeni, da luči nanj ne vplivajo (svetila, steklo)."""
    if not osvetljen:
        return gfx.MeshBasicMaterial(color=barva)
    return gfx.MeshStandardMaterial(color=barva, roughness=hrapavost, metalness=kovinskost)


def kovina(barva):
    """Zlati / kovinski material za noge, okvirje in drogove."""
    return material(barva, hrapavost=0.35, kovinskost=0.45)


def _pokonci(geometrija):
    """Zavrti geometrijo za -90° okoli osi x: os z postane os y."""
    pozicije = geometrija.positions.data.copy()
    normale = geometrija.normals.data.copy()
    # (x, y, z) -> (x, z, -y)
    pozicije[:, [1, 2]] = np.stack([pozicije[:, 2], -pozicije[:, 1]], axis=1)
    normale[:, [1, 2]] = np.stack([normale[:, 2], -normale[:, 1]], axis=1)
    return gfx.Geometry(
        positions=pozicije.astype(np.float32),
        normals=normale.astype(np.float32),
        indices=geometrija.indices.data.copy(),
        texcoords=geometrija.texcoords.data.copy(),
    )


def del_(ime, geometrija, mat, pozicija=(0, 0, 0), senca=True):
    """Ustvari poimenovan del (Mesh) na dani poziciji, s sencami."""
    mesh = gfx.Mesh(geometrija, mat, name=ime)
    mesh.local.position = pozicija
    mesh.cast_shadow = senca
    mesh.receive_shadow = True
    return mesh


def kvader(ime, sirina, visina, globina, mat, pozicija=(0, 0, 0), senca=True):
    return del_(ime, gfx.box_geometry(sirina, visina, globina), mat, pozicija, senca)


def valj(ime, r_spodaj, r_zgoraj, visina, mat, pozicija=(0, 0, 0), segmenti=32, senca=True):
    """Pokončen valj (ali prisekan stožec) s središčem v poziciji."""
    geo = _pokonci(gfx.cylinder_geometry(r_spodaj, r_zgoraj, visina, radial_segments=segmenti))
    return del_(ime, geo, mat, pozicija, senca)


def lezec_valj(ime, polmer, dolzina, mat, pozicija=(0, 0, 0), segmenti=16, senca=True):
    """Valj vzdolž osi z (privzeta smer pygfx), npr. drog za zavese."""
    geo = gfx.cylinder_geometry(polmer, polmer, dolzina, radial_segments=segmenti)
    return del_(ime, geo, mat, pozicija, senca)


def krogla(ime, polmer, mat, pozicija=(0, 0, 0), segmenti=24, senca=True):
    geo = gfx.sphere_geometry(polmer, width_segments=segmenti, height_segments=segmenti // 2)
    return del_(ime, geo, mat, pozicija, senca)


def okvir(ime, sirina, visina, debelina, globina, mat, senca=True):
    """Pravokoten okvir iz štirih kvadrov v ravnini xy (središče v izhodišču).

    Uporabimo ga za okno, sliko, okrasne letvice in robove preproge.
    """
    skupina = gfx.Group(name=ime)
    pol_s, pol_v, pol_d = sirina / 2, visina / 2, debelina / 2
    skupina.add(kvader(f"{ime}_zgoraj", sirina, debelina, globina, mat, (0, pol_v - pol_d, 0), senca))
    skupina.add(kvader(f"{ime}_spodaj", sirina, debelina, globina, mat, (0, -pol_v + pol_d, 0), senca))
    skupina.add(kvader(f"{ime}_levo", debelina, visina, globina, mat, (-pol_s + pol_d, 0, 0), senca))
    skupina.add(kvader(f"{ime}_desno", debelina, visina, globina, mat, (pol_s - pol_d, 0, 0), senca))
    return skupina


def skupina(ime, pozicija=(0, 0, 0), *otroci):
    """Ustvari poimenovano skupino (Group) na poziciji in ji doda otroke."""
    g = gfx.Group(name=ime)
    g.local.position = pozicija
    for otrok in otroci:
        g.add(otrok)
    return g
