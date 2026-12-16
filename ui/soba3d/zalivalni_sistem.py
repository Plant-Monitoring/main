"""Zalivalni sistem na mizici: senzor vlage zapičen v zemljo lončka in kabli do škatle STM32.

Model zalivalni_sistem.glb (iz Blenderja) ima senzor vlage kot ločeno skupino
"SenzorVlage". Tukaj ga prestavimo iz modela v zemljo lončka (pokonci, s konico
navzdol) in med izhodom na škatli ("PrikljucekSenzorja") ter glavo senzorja
narišemo tri kable v obliki loka. Prvotni ravni kabli iz Blenderja se skrijejo.
"""

import numpy as np
import pygfx as gfx
import pylinalg as la

from .nalagalnik import najdi_del

# Prvotna svetlo roza barva kablov iz Blenderja (Material.020, pretvorjena v sRGB)
BARVE_KABLOV = ("#E7DFE2", "#E7DFE2", "#E7DFE2")
DEBELINA_KABLA = 0.005       # m
RAZMIK_KABLOV = 0.006        # m med sosednjima kabloma
GLOBINA_V_ZEMLJI = 0.55      # delež dolžine senzorja, ki je v zemlji
ODMIK_OD_SREDISCA = 0.78     # kje v lončku je senzor (delež polmera, blizu roba)


def _svetovni(objekt):
    return np.array(objekt.world.position, dtype=float)


def _bezier(p0, p1, p2, p3, n=40):
    t = np.linspace(0, 1, n)[:, None]
    return ((1 - t) ** 3) * p0 + 3 * ((1 - t) ** 2) * t * p1 + 3 * (1 - t) * (t ** 2) * p2 + (t ** 3) * p3


def povezi_senzor_z_lonckom(scena3d):
    """Prestavi senzor vlage v zemljo lončka in nariše kable. Vrne True, če je uspelo."""
    if "zalivalni_sistem" not in scena3d.modeli or "loncek" not in scena3d.modeli:
        return False
    sistem, vir = scena3d.modeli["zalivalni_sistem"]
    loncek_model, _ = scena3d.modeli["loncek"]
    senzor = najdi_del(sistem, "SenzorVlage")
    glava = najdi_del(sistem, "GlavaSenzorja")
    konica = najdi_del(sistem, "KonicaSenzorja")
    prikljucek = najdi_del(sistem, "PrikljucekSenzorja")
    if vir != "glb" or None in (senzor, glava, konica, prikljucek):
        return False

    # Zemlja v lončku: zgornji del telesa lončka (brez listov)
    telo = najdi_del(loncek_model, "Loncek") or loncek_model
    (x0, y0, z0), (x1, y1, z1) = telo.get_world_bounding_box()
    sredisce = np.array([(x0 + x1) / 2, 0.0, (z0 + z1) / 2])
    polmer = min(x1 - x0, z1 - z0) / 2
    y_zemlje = y1 - 0.14 * (y1 - y0)

    # Točke senzorja v njegovih lastnih koordinatah
    M_senzorja = np.array(senzor.world.matrix)
    inv = np.linalg.inv(M_senzorja)
    h_lok = (inv @ np.append(_svetovni(glava), 1.0))[:3]
    t_lok = (inv @ np.append(_svetovni(konica), 1.0))[:3]
    merilo = float(np.linalg.norm(M_senzorja[:3, 0]))
    dolzina = float(np.linalg.norm(t_lok - h_lok)) * merilo

    # Kam zapičimo: od središča lončka proti škatli, pokonci, konica v zemlji
    p_skatle = _svetovni(prikljucek)
    smer = p_skatle - sredisce
    smer[1] = 0.0
    smer = smer / (np.linalg.norm(smer) or 1.0)
    vstop = sredisce + smer * polmer * ODMIK_OD_SREDISCA
    # Glava naj gleda nekoliko čez rob lončka, da je senzor viden
    y_glave = max(y_zemlje + dolzina * (1 - GLOBINA_V_ZEMLJI), y1 + 0.02)
    glava_cilj = np.array([vstop[0], y_glave, vstop[2]])

    # Nova matrika senzorja: T(glava_cilj) · R · S · T(-h_lok)
    d = (t_lok - h_lok) / np.linalg.norm(t_lok - h_lok)
    R = la.mat_from_quat(la.quat_from_vecs(d, np.array([0.0, -1.0, 0.0])))
    S = np.diag([merilo, merilo, merilo, 1.0])
    T1 = np.eye(4)
    T1[:3, 3] = -h_lok
    T2 = np.eye(4)
    T2[:3, 3] = glava_cilj
    W = T2 @ R @ S @ T1

    senzor.parent.remove(senzor)
    scena3d.scena.add(senzor)
    senzor.local.matrix = W

    # Prvotni ravni kabli iz Blenderja niso več pravilni
    kabli_blender = najdi_del(sistem, "KabliSenzorja")
    if kabli_blender is not None:
        kabli_blender.visible = False

    # Trije kabli v loku od škatle čez rob lončka do glave senzorja
    glava_svet = _svetovni(glava)
    vodoravno = glava_svet - p_skatle
    vodoravno[1] = 0.0
    bocno = np.cross(vodoravno, [0.0, 1.0, 0.0])
    bocno = bocno / (np.linalg.norm(bocno) or 1.0)
    visina_roba = y1 + 0.04
    kabli = gfx.Group(name="KabliDoSenzorja")
    for i, barva in enumerate(BARVE_KABLOV):
        zamik = bocno * (i - 1) * RAZMIK_KABLOV
        p0 = p_skatle + zamik
        p3 = glava_svet + zamik
        p1 = p0 + vodoravno * 0.35 + np.array([0.0, visina_roba - p0[1], 0.0])
        p2 = p3 - vodoravno * 0.15 + np.array([0.0, 0.06, 0.0])
        tocke = _bezier(p0, p1, p2, p3).astype(np.float32)
        kabel = gfx.Line(
            gfx.Geometry(positions=tocke),
            gfx.LineMaterial(thickness=DEBELINA_KABLA, thickness_space="world", color=barva),
            name=f"Kabel_{i}",
        )
        kabli.add(kabel)
    scena3d.scena.add(kabli)
    return True
