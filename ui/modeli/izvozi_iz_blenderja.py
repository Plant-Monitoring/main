"""Pretvorba Blender modelov (.blend) v .glb za 3D sobo.

Zagon (potreben je Blender kot Python modul: pip install bpy):
    python izvozi_iz_blenderja.py

Prebere ui/modeli/viri/*.blend in zapiše ui/modeli/*.glb:
    viri/saksija.blend   -> loncek.glb     (lonček z rastlino)
    viri/zalivalka.blend -> zalivalka.glb  (zalivalka)
    viri/zalivalni_sistem.blend -> zalivalni_sistem.glb (STM32 škatla, kozarec z vodo,
                                   razpršilka s črpalko in senzor vlage)

Imena delov uredimo tako, da jih aplikacija najde:
    "Listi" – skupina vseh listov (detekcija spremeni njihovo barvo)
    "Loncek" – lonček z zemljo
    "SenzorVlage" – senzor vlage, ki ga aplikacija zapiči v zemljo lončka
    "KabliSenzorja" – prvotni kabli senzorja (aplikacija jih zamenja z novimi do lončka)
    "PrikljucekSenzorja", "GlavaSenzorja", "KonicaSenzorja" – točke za kabel in postavitev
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
        export_vertex_color="ACTIVE",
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


def _prazen(ime, polozaj, stars=None):
    """Prazen objekt (točka), ki ga aplikacija najde po imenu."""
    objekt = bpy.data.objects.new(ime, None)
    bpy.context.scene.collection.objects.link(objekt)
    objekt.location = polozaj
    if stars is not None:
        objekt.parent = stars
    return objekt


# Barve (sRGB), izbrane po zaslonskih slikah iz poročila, kadar slike teksture ni.
# Ko je prava slika v viri/, se uporabi tekstura in te barve se ne uporabijo.
NADOMESTNE_BARVE = {
    "combined-image (2).jpg": "#2F3034",   # škatla STM32: temno siva
    "lol.png": "#A31F2B",                  # senzor nivoja vode: rdeča tiskanina
    "20261203_010034.jpg": "#FFFFFF",      # senzor vlage: barve po ogliščih (glej spodaj)
}
SENZOR_VLAGE_TISKANINA = "#1F2B4D"         # temno modra ploščica z elektroniko
SENZOR_VLAGE_KONICE = "#C9A35A"            # zlate konice, ki gredo v zemljo


def _linearno(hex_barva):
    """sRGB (#RRGGBB) -> linearne barve, kot jih uporablja Blender."""
    rgb = [int(hex_barva[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb)


def _nadomesti_manjkajoce_teksture():
    """Materialom z manjkajočo sliko odstrani teksturo in nastavi barvo iz poročila."""
    for mat in bpy.data.materials:
        if not mat.node_tree:
            continue
        for vozlisce in mat.node_tree.nodes:
            if vozlisce.type != "TEX_IMAGE" or vozlisce.image is None:
                continue
            slika = vozlisce.image
            if slika.has_data or slika.packed_file:
                continue
            barva = NADOMESTNE_BARVE.get(slika.name)
            bsdf = mat.node_tree.nodes.get("Principled BSDF")
            if barva is None or bsdf is None:
                continue
            for povezava in list(bsdf.inputs["Base Color"].links):
                mat.node_tree.links.remove(povezava)
            bsdf.inputs["Base Color"].default_value = (*_linearno(barva), 1.0)
            print(f"nadomestna barva {barva} za {slika.name}")


def _pobarvaj_senzor_vlage(objekt):
    """Barve po ogliščih: ploščica (bližje priključku) modra, konice zlate."""
    mesh = objekt.data
    svet = [objekt.matrix_world @ v.co for v in mesh.vertices]
    x_min = min(p.x for p in svet)
    x_max = max(p.x for p in svet)
    meja = x_min + 0.42 * (x_max - x_min)
    barve = mesh.color_attributes.new(name="Barva", type="FLOAT_COLOR", domain="POINT")
    for i, p in enumerate(svet):
        barva = SENZOR_VLAGE_TISKANINA if p.x < meja else SENZOR_VLAGE_KONICE
        barve.data[i].color = (*_linearno(barva), 1.0)
    mesh.color_attributes.active_color = barve


def _povezi_teksture():
    """Slike tekstur poišče v mapi viri/ (po imenu datoteke) in jih zapakira v model.

    V .blend so teksture le povezave na datoteke na avtorjevem računalniku. Če
    slike (npr. "combined-image (2).jpg", "20261203_010034.jpg", "lol.png")
    shranite v ui/modeli/viri/, jih izvoz vključi v .glb.
    """
    for slika in bpy.data.images:
        if slika.source != "FILE" or slika.packed_file:
            continue
        kandidat = VIRI / Path(slika.filepath.replace("//", "")).name
        if kandidat.exists():
            slika.filepath = str(kandidat)
            slika.reload()
            print(f"tekstura najdena: {kandidat.name}")
        else:
            print(f"tekstura manjka (shranite jo v viri/): {kandidat.name}")


def _prosojen_material(ime, barva, alfa, hrapavost):
    """Principled material s prosojnostjo, ki jo format glTF zna shraniti."""
    mat = bpy.data.materials.new(ime)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*barva, 1.0)
    bsdf.inputs["Alpha"].default_value = alfa
    bsdf.inputs["Roughness"].default_value = hrapavost
    mat.surface_render_method = "BLENDED"
    return mat


def izvozi_zalivalni_sistem():
    bpy.ops.wm.open_mainfile(filepath=str(VIRI / "zalivalni_sistem.blend"))
    _povezi_teksture()
    _nadomesti_manjkajoce_teksture()
    o = bpy.data.objects

    # Steklo (Glass BSDF) in prosojna plastika (Transmission) v glTF nista podprta,
    # zato ju zamenjamo s prosojnima materialoma z enakim videzom.
    steklo = _prosojen_material("Steklo", (0.85, 0.93, 0.95), 0.22, 0.05)
    plastika = _prosojen_material("PlastikaZelena", (0.03, 0.32, 0.04), 0.55, 0.15)
    for objekt in o:
        if objekt.type != "MESH":
            continue
        for rez in objekt.material_slots:
            if rez.material and rez.material.name == "Material.006":
                rez.material = steklo
            elif rez.material and rez.material.name == "plastic":
                rez.material = plastika

    o["Cube"].name = "STM32Skatla"
    o["Cylinder.013"].name = "Razprsilka"
    o["Cylinder.002"].name = "KozarecZVodo"
    o["Plane.002"].name = "SenzorVlagePlosca"
    if not any(s.image and s.image.has_data for s in o["SenzorVlagePlosca"].active_material.node_tree.nodes
               if s.type == "TEX_IMAGE"):
        _pobarvaj_senzor_vlage(o["SenzorVlagePlosca"])
    bpy.context.view_layer.update()

    koren = _prazen("ZalivalniSistem", (0, 0, 0))
    senzor = _prazen("SenzorVlage", (0, 0, 0), koren)
    kabli = _prazen("KabliSenzorja", (0, 0, 0), koren)

    # Deli senzorja vlage: ploščica, priključek z nožicami in gumijasti zaključki kablov
    deli_senzorja = ["SenzorVlagePlosca", "Cube.001", "Cube.003", "Cube.004", "Cube.008",
                     "Cylinder.020", "Cylinder.021", "Cylinder.022",
                     "Cylinder.049", "Cylinder.050", "Cylinder.052"]
    for ime in deli_senzorja:
        _prestavi_pod(o[ime], senzor)
    for ime in ("Cylinder.051", "Cylinder.053", "Cylinder.054"):
        _prestavi_pod(o[ime], kabli)

    # Točke (v koordinatah Blenderja): izhod kablov iz škatle, glava in konica senzorja
    _prazen("PrikljucekSenzorja", (-2.42, -4.65, 0.145), koren)
    _prazen("GlavaSenzorja", (0.76, -4.65, 0.145), senzor)
    _prazen("KonicaSenzorja", (3.56, -4.65, 0.025), senzor)

    for objekt in list(o):
        if objekt.type == "MESH" and objekt.parent is None:
            _prestavi_pod(objekt, koren)

    imena = {x.name for x in o if x.type in ("MESH", "EMPTY")}
    _izvozi(MAPA / "zalivalni_sistem.glb", imena)


if __name__ == "__main__":
    izvozi_saksijo()
    izvozi_zalivalko()
    izvozi_zalivalni_sistem()
