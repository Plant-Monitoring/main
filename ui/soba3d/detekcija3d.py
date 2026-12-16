"""Prikaz rezultata zaznavanja zdravja rastline (/api/detect) v 3D sobi.

Ko pride dogodek "detekcija", se:
  * barva listov postopoma (animacija) spremeni v barvo, ki ustreza stanju,
  * listi se pri slabem stanju povesijo (samo pri listih "List_*"),
  * nad rastlino se prikaže 3D značka (barvna kroglica + napis s stanjem in zanesljivostjo).
"""

import pygfx as gfx

from .geometrija import material, krogla
from .nalagalnik import najdi_del, vsi_meshi
from .stanje import stanje

# Barva listov glede na stanje rastline (olivni odtenki za zdravo rastlino)
BARVE_LISTOV = {
    "Healthy":             "#5F8A2E",
    "Unhealthy":           "#8E8F3A",
    "Needs Water":         "#A7A65C",
    "Overwatered":         "#2F4A1E",
    "Disease Detected":    "#7A4A22",
    "Pest Infestation":    "#8A8A35",
    "Nutrient Deficiency": "#C2B23E",
    "Root Rot":            "#4A3A22",
    "Dead":                "#6B5B45",
}

# Barva značke (enaka kot na strani Detection)
BARVE_ZNACKE = {
    "Healthy":             "#00e5a0",
    "Unhealthy":           "#fbbf24",
    "Needs Water":         "#38bdf8",
    "Overwatered":         "#a78bfa",
    "Disease Detected":    "#f43f5e",
    "Pest Infestation":    "#fbbf24",
    "Nutrient Deficiency": "#fbbf24",
    "Root Rot":            "#f43f5e",
    "Dead":                "#888888",
}

# Koliko se listi povesijo (0 = pokonci, 1 = močno povešeni)
POVESENOST = {
    "Healthy": 0.0, "Overwatered": 0.3, "Unhealthy": 0.45, "Needs Water": 0.7,
    "Nutrient Deficiency": 0.35, "Pest Infestation": 0.3, "Disease Detected": 0.5,
    "Root Rot": 0.75, "Dead": 1.0,
}

TRAJANJE_BARVE = 0.9   # s
TRAJANJE_ZNACKE = 0.35  # s


def _v_rgb(barva):
    c = gfx.Color(barva)
    return (c.r, c.g, c.b)


def _mesaj(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def _gladko(t):
    """Gladek prehod (smoothstep) za lepše animacije."""
    return t * t * (3 - 2 * t)


class PrikazDetekcije:
    def __init__(self, scena3d):
        self.scena3d = scena3d
        rastlina, _ = scena3d.modeli["loncek"]
        self.rastlina = rastlina

        # Listi: del z imenom "Listi"; če ga ni (drugačen .glb), uporabimo cel model
        self.listi = najdi_del(rastlina, "Listi") or rastlina
        self.materiali_listov = list({id(m.material): m.material for m in vsi_meshi(self.listi)}.values())

        # Posamezni listi (samo rezervni model) in njihov prvotni naklon
        self.posamezni_listi = []
        self.listi.traverse(lambda o: self.posamezni_listi.append((o, o.local.euler_z))
                            if o.name.startswith("List_") else None)

        self._ustvari_znacko()
        self.odjava = stanje.poslusaj("detekcija", self.prikazi)

        # Če je bila detekcija narejena, preden se je soba odprla
        if stanje.zadnje.get("detekcija"):
            self.prikazi(stanje.zadnje["detekcija"], animiraj=False)

    def _ustvari_znacko(self):
        """Značka nad rastlino: kroglica in napis, ki je vedno obrnjen proti kameri."""
        self.znacka = gfx.Group(name="ZnackaDetekcije", visible=False)
        self.znacka.local.position = (0, 0.95, 0)

        self.kroglica_mat = material("#ffffff", osvetljen=False)
        self.kroglica = krogla("ZnackaKroglica", 0.035, self.kroglica_mat, senca=False)
        self.znacka.add(self.kroglica)

        self.napis = gfx.Text(
            text="",
            font_size=15,
            screen_space=True,
            anchor="bottom-center",
            material=gfx.TextMaterial(color="#ffffff", outline_color="#000000", outline_thickness=0.25),
            name="ZnackaNapis",
        )
        self.napis.local.position = (0, 0.06, 0)
        self.znacka.add(self.napis)

        # Značko dodamo v ovoj rastline (zunaj merila .glb modela)
        (self.rastlina.parent or self.rastlina).add(self.znacka)

    def prikazi(self, rezultat, animiraj=True):
        if not rezultat:
            return
        status = rezultat.get("status", "Unknown")
        zanesljivost = rezultat.get("confidence", 0)

        # Značka
        barva_znacke = BARVE_ZNACKE.get(status, "#cccccc")
        self.kroglica_mat.color = barva_znacke
        self.napis.material.color = barva_znacke
        self.napis.set_text(f"{status}  {zanesljivost}%")
        self.znacka.visible = True

        # Ciljna barva in povešenost listov
        cilj_barva = _v_rgb(BARVE_LISTOV.get(status, BARVE_LISTOV["Healthy"]))
        zacetne_barve = [_v_rgb(m.color) for m in self.materiali_listov]
        povesenost = POVESENOST.get(status, 0.3)
        zacetni_nakloni = [lst.local.euler_z for lst, _ in self.posamezni_listi]
        cilj_nakloni = [prvotni - povesenost * 0.9 for _, prvotni in self.posamezni_listi]

        def korak_listov(t):
            t = _gladko(t)
            for mat, zacetna in zip(self.materiali_listov, zacetne_barve):
                mat.color = _mesaj(zacetna, cilj_barva, t)
            for (lst, _), zacetni, cilj in zip(self.posamezni_listi, zacetni_nakloni, cilj_nakloni):
                lst.local.euler_z = zacetni + (cilj - zacetni) * t

        def korak_znacke(t):
            # rahlo "skoči" čez velikost 1 in se vrne
            s = _gladko(t) * (1 + 0.25 * (1 - t))
            self.kroglica.local.scale = (s, s, s)

        if animiraj:
            self.scena3d.dodaj_animacijo(TRAJANJE_BARVE, korak_listov)
            self.scena3d.dodaj_animacijo(TRAJANJE_ZNACKE, korak_znacke)
        else:
            korak_listov(1.0)
            korak_znacke(1.0)
        self.scena3d.potrebuje_izris = True

    def ponastavi(self):
        """Skrije značko in vrne liste v zdravo stanje."""
        self.znacka.visible = False
        self.prikazi({"status": "Healthy", "confidence": 0})
        self.znacka.visible = False

    def sprosti(self):
        self.odjava()
