"""Nalaganje 3D modelov (.glb) in iskanje delov po imenih.

Model iz Blenderja shranite v ui/modeli/<ime>.glb (File > Export > glTF 2.0,
format glTF Binary, vključeno "Apply Modifiers"). Če datoteke ni ali se ne
naloži, se uporabi rezervni proceduralni model z enakimi imeni delov.
"""

from pathlib import Path

import numpy as np
import pygfx as gfx

from .modeli_rezervni import REZERVNI_MODELI

MAPA_MODELOV = Path(__file__).resolve().parent.parent / "modeli"


def nalozi_model(ime, datoteka, ciljna_visina=None):
    """Naloži model in vrne (objekt, vir), kjer je vir "glb" ali "rezervni".

    ciljna_visina (v metrih) poenoti velikost modelov iz Blenderja,
    ker ima vsak član lahko drugačno merilo.
    """
    pot = MAPA_MODELOV / datoteka
    if pot.exists():
        try:
            gltf = gfx.load_gltf(str(pot), quiet=True)
            objekt = gltf.scene
            objekt.name = ime
            if ciljna_visina:
                prilagodi_velikost(objekt, ciljna_visina)
            nastavi_sence(objekt)
            print(f"[nalagalnik] naložen {pot.name}")
            return objekt, "glb"
        except Exception as napaka:
            print(f"[nalagalnik] {pot.name} se ni naložil ({napaka}), uporabim rezervni model")

    objekt = REZERVNI_MODELI[ime]()
    nastavi_sence(objekt)
    return objekt, "rezervni"


def prilagodi_velikost(objekt, ciljna_visina):
    """Pomanjša/poveča model na ciljno višino in ga postavi z dnom na y = 0."""
    okvir = objekt.get_world_bounding_box()
    if okvir is None:
        return
    najmanjsi, najvecji = np.asarray(okvir[0]), np.asarray(okvir[1])
    visina = najvecji[1] - najmanjsi[1]
    if visina <= 0:
        return
    faktor = ciljna_visina / visina
    objekt.local.scale = (faktor, faktor, faktor)
    sredisce = (najmanjsi + najvecji) / 2
    objekt.local.position = (-sredisce[0] * faktor, -najmanjsi[1] * faktor, -sredisce[2] * faktor)


def nastavi_sence(objekt):
    """Vsi deli modela mečejo in sprejemajo sence."""
    for otrok in vsi_meshi(objekt):
        otrok.cast_shadow = True
        otrok.receive_shadow = True


def vsi_meshi(objekt):
    meshi = []
    objekt.traverse(lambda o: meshi.append(o) if isinstance(o, gfx.Mesh) else None)
    return meshi


def najdi_del(objekt, ime):
    """Poišče del modela po imenu (najprej natančno, nato po začetku imena).

    Blender ob izvozu imenom včasih doda končnice (npr. "Listi.001"),
    zato preverimo tudi začetek imena.
    """
    najdeni = []
    objekt.traverse(lambda o: najdeni.append(o) if o.name == ime else None)
    if najdeni:
        return najdeni[0]
    objekt.traverse(lambda o: najdeni.append(o) if o.name.lower().startswith(ime.lower()) else None)
    return najdeni[0] if najdeni else None
