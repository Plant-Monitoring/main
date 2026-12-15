"""Prosojna sprednja stena (ob steklenih vratih) – samo za pogled.

Polna dela sprednje stene levo in desno od vrat sta prosojna, da vidimo v sobo,
vendar še vedno mečeta senco (cast_shadow ostane vklopljen), zato svetloba
skozi njiju ne gre. Ostale stene ostanejo polne.
"""

import pygfx as gfx

from . import barve as b

PREDPONA_STENE = "SprednjaStena"   # deli sprednje stene: SprednjaStenaLevo, SprednjaStenaDesno
PROSOJNOST = 0.18                  # vidnost stene (0 = nevidna, 1 = polna)


def nastavi_prosojno_steno(soba):
    """Sprednji steni da prosojen material; senca ostane. Vrne seznam spremenjenih delov."""
    prosojni_mat = gfx.MeshStandardMaterial(
        color=b.BEZ, roughness=0.95, opacity=PROSOJNOST, alpha_mode="blend", depth_write=False,
    )
    deli = []

    def obdelaj(objekt):
        if isinstance(objekt, gfx.Mesh) and objekt.name.startswith(PREDPONA_STENE):
            objekt.material = prosojni_mat
            objekt.cast_shadow = True  # svetloba ne gre skozi steno
            deli.append(objekt)

    soba.traverse(obdelaj)
    return deli
