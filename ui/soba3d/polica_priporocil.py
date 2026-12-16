"""Polica s top 5 priporočenimi rastlinami v 3D sobi.

Sluša dogodek "priporocila" iz Recommendation strani in na 5 mesta na polici
postavi kopije saksije z oznakama imena in score. Klik na rastlino jo osvetli
(bloom), metoda preveri_klik() vraća podatke za prikaz detalja u Tkinteru.
"""

import numpy as np
import pygfx as gfx

from .modeli_rezervni import loncek_z_rastlino
from .stanje import stanje

BLOOM_COLOR = "#00e5a0"
TRAJANJE_POJAVITVE = 0.6    # s
ZAMIK_MED_RASTLINAMI = 0.12 # s
POLMER_KLIKA_PX = 55        # tolerancija klika na ekranu


class PolicaPriporocil:
    def __init__(self, scena3d):
        self.scena3d = scena3d
        self.aktivna = None
        self.rastline = []  # lista dict-ova (vidi _ustvari_rastlino)

        self.sidra = scena3d.sidra.get("polica_priporocil", [])
        if not self.sidra:
            print("[polica_priporocil] Opozorilo: ni sidra 'polica_priporocil'.")
            return

        self.odjava = stanje.poslusaj("priporocila", self.prikazi_priporocila)

        # Ako je preporuka već izračunata pre otvaranja 3D sobe
        if stanje.zadnje.get("priporocila"):
            self.prikazi_priporocila(stanje.zadnje["priporocila"], animiraj=False)

    # ---------------------------------------------------------------- prikaz
    def prikazi_priporocila(self, podatki, animiraj=True):
        if not self.sidra:
            return
        self.pocisti()

        items = podatki.get("items", [])
        if not items:
            return

        for i, item in enumerate(items[:len(self.sidra)]):
            if isinstance(item, tuple):
                name, score = item[0], item[1]
            else:
                name, score = item.get("name", "?"), item.get("score", 0.0)
            self._ustvari_rastlino(i, name, int(score * 100), animiraj)

        self.scena3d.potrebuje_izris = True

    def _ustvari_rastlino(self, index, name, score_pct, animiraj):
        sidro = self.sidra[index]
        ovoj = gfx.Group(name=f"Priporocilo_{index}")
        sidro.add(ovoj)

        pot = loncek_z_rastlino()          # rezervni model, brz i lagan
        pot.name = f"Saksija_{index}"
        pot.local.scale = (0.6, 0.6, 0.6)
        ovoj.add(pot)

        oznaka = gfx.Text(
            text=f"{name}\n{score_pct}%",
            font_size=14, screen_space=True, anchor="bottom-center",
            material=gfx.TextMaterial(color=BLOOM_COLOR,
                                      outline_color="#000000", outline_thickness=0.3),
            name=f"Oznaka_{index}",
        )
        oznaka.local.position = (0, 0.5, 0)   # 0.5 * 0.6 = 0.3 m iznad baze
        ovoj.add(oznaka)

        bloom_mat = gfx.MeshBasicMaterial(
            color=BLOOM_COLOR, opacity=0.35, alpha_mode="add", depth_write=False)
        bloom = gfx.Mesh(gfx.sphere_geometry(0.35, 16, 8), bloom_mat,
                         name=f"Bloom_{index}")
        bloom.local.position = (0, 0.15, 0)
        bloom.visible = False
        ovoj.add(bloom)

        info = {"index": index, "name": name, "score_pct": score_pct,
                "ovoj": ovoj, "bloom": bloom, "sidro": sidro}
        self.rastline.append(info)

        if not animiraj:
            ovoj.local.scale = (1, 1, 1)
            return

        # Animacija sa stagger-om kroz jednu dugu animaciju
        zamik = index * ZAMIK_MED_RASTLINAMI
        ukupno = TRAJANJE_POJAVITVE + zamik

        def korak(t, _ovoj=ovoj, _zamik=zamik, _uk=ukupno):
            proteklo = t * _uk
            if proteklo < _zamik:
                _ovoj.local.scale = (0, 0, 0)
                return
            lt = (proteklo - _zamik) / TRAJANJE_POJAVITVE
            lt = min(max(lt, 0.0), 1.0)
            s = lt * lt * (3 - 2 * lt)            # smoothstep
            s = s * (1 + 0.15 * (1 - s))          # blagi overshoot
            _ovoj.local.scale = (s, s, s)

        self.scena3d.dodaj_animacijo(ukupno, korak)

    def pocisti(self):
        for info in self.rastline:
            try: info["sidro"].remove(info["ovoj"])
            except Exception: pass
        self.rastline = []
        self.aktivna = None

    # ---------------------------------------------------------------- selekcija
    def izberi(self, index):
        self.aktivna = index
        for info in self.rastline:
            info["bloom"].visible = (info["index"] == index)

    def preveri_klik(self, x, y):
        """Proveri klik na ekranu (pikseli). Vraća dict izabrane rastline ili None."""
        najbliza, najbliza_d = None, POLMER_KLIKA_PX
        for info in self.rastline:
            p = np.array(info["ovoj"].world.position, dtype=float)
            p[1] += 0.10                         # centar saksije, ne baza
            screen = self._svet_v_ekran(p)
            if screen is None:
                continue
            d = ((screen[0] - x) ** 2 + (screen[1] - y) ** 2) ** 0.5
            if d < najbliza_d:
                najbliza_d, najbliza = d, info
        if najbliza is not None:
            self.izberi(najbliza["index"])
            self.scena3d.potrebuje_izris = True
        return najbliza

    def _svet_v_ekran(self, world_point):
        try:
            k = self.scena3d.kamera
            mv = np.asarray(k.world.inverse_matrix, dtype=float)
            pr = np.asarray(k.projection_matrix, dtype=float)
            clip = pr @ (mv @ np.append(world_point, 1.0))
            if abs(clip[3]) < 1e-6: return None
            ndc = clip[:3] / clip[3]
            if ndc[2] < -1 or ndc[2] > 1: return None
            sx = (ndc[0] + 1) * 0.5 * self.scena3d.sirina
            sy = (1 - ndc[1]) * 0.5 * self.scena3d.visina
            return (sx, sy)
        except Exception as e:
            print(f"[polica_priporocil] projekcija pala: {e}")
            return None

    def sprosti(self):
        if hasattr(self, "odjava"):
            self.odjava()