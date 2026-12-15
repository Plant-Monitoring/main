"""Pretvorba Blender modelov (.blend) v .glb za 3D sobo.

Zagon (potreben je Blender kot Python modul: pip install bpy):
    python izvozi_iz_blenderja.py

Prebere ui/modeli/viri/*.blend in zapiše ui/modeli/*.glb:
    viri/saksija.blend   -> loncek.glb     (lonček z rastlino)
    viri/zalivalka.blend -> zalivalka.glb  (zalivalka)

Imena delov uredimo tako, da jih aplikacija najde:
    "Listi" – skupina vseh listov (detekcija spremeni njihovo barvo)
    "Loncek" – lonček z zemljo
Kamera, luči in tla iz Blenderja se ne izvozijo.
"""

from pathlib import Path

import bpy

MAPA = Path(__file__).resolve().parent
VIRI = MAPA / "viri"


def _izberi(imena):
    bpy.ops.object.select_all(action="DESELECT")
    for objekt in bpy.data.objects:
        objekt.select_set(objekt.name in imena)


def _izvozi(pot, imena):
    """Izvozi izbrane objekte v .glb (z uporabljenimi modifikatorji, os Y navzgor)."""
    _izberi(imena)
    bpy.ops.export_scene.gltf(
        filepath=str(pot), export_format="GLB", use_selection=True,
        export_apply=True, export_yup=True, export_cameras=False, export_lights=False,
    )
    print(f"izvoženo: {pot.name}")


def _prestavi_pod(otrok, stars):
    """Nastavi starša in ohrani položaj objekta v prostoru."""
    matrika = otrok.matrix_world.copy()
    otrok.parent = stars
    otrok.matrix_world = matrika


def izvozi_saksijo():
    bpy.ops.wm.open_mainfile(filepath=str(VIRI / "saksija.blend"))
    loncek = bpy.data.objects["Vert.001"]   # saksija z zemljo (screw + solidify)
    loncek.name = "Loncek"

    # Skupina "Listi" z vsemi listi (objekti Plane, Plane.001, ...)
    listi = bpy.data.objects.new("Listi", None)
    bpy.context.scene.collection.objects.link(listi)
    listi.location = loncek.location
    koren = bpy.data.objects.new("LoncekZRastlino", None)
    bpy.context.scene.collection.objects.link(koren)
    bpy.context.view_layer.update()

    plosce = sorted((o for o in bpy.data.objects if o.name.startswith("Plane")), key=lambda o: o.name)
    for i, list_ in enumerate(plosce):
        list_.name = f"ListBlender_{i}"
        _prestavi_pod(list_, listi)
    _prestavi_pod(loncek, koren)
    _prestavi_pod(listi, koren)

    imena = {o.name for o in bpy.data.objects if o.type in ("MESH", "EMPTY")}
    _izvozi(MAPA / "loncek.glb", imena)


def izvozi_zalivalko():
    bpy.ops.wm.open_mainfile(filepath=str(VIRI / "zalivalka.blend"))
    deli = {"Zalivalka", "Telo", "Nastavek", "Razprsilna_glava", "Rocaj", "Zgornji_rob"}  # brez "Tla"
    _izvozi(MAPA / "zalivalka.glb", deli)


if __name__ == "__main__":
    izvozi_saksijo()
    izvozi_zalivalko()
