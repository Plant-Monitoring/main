"""Orbitalna kamera kot v Blenderju: vrtenje okoli sobe, premik in približevanje.

Kamera je opisana s sfernimi koordinatami okoli ciljne točke:
    azimut   – kot okoli navpične osi
    nagib    – kot nad tlemi
    razdalja – oddaljenost od cilja
"""

import math

import numpy as np

NAJMANJSI_NAGIB = math.radians(4)
NAJVECJI_NAGIB = math.radians(88)
NAJMANJSA_RAZDALJA = 0.8
NAJVECJA_RAZDALJA = 70.0
HITROST_SAMODEJNEGA_VRTENJA = math.radians(12)  # stopinj na sekundo


class OrbitaKamere:
    def __init__(self, kamera, pozicija, cilj):
        self.kamera = kamera
        self.samodejno_vrtenje = False
        self.nastavi(pozicija, cilj)

    def nastavi(self, pozicija, cilj):
        """Izračuna sferne koordinate iz pozicije kamere in cilja."""
        self.cilj = np.array(cilj, dtype=float)
        odmik = np.array(pozicija, dtype=float) - self.cilj
        self.razdalja = float(np.linalg.norm(odmik))
        self.azimut = math.atan2(odmik[0], odmik[2])
        self.nagib = math.asin(odmik[1] / self.razdalja)
        self._uporabi()

    def _uporabi(self):
        self.nagib = min(max(self.nagib, NAJMANJSI_NAGIB), NAJVECJI_NAGIB)
        self.razdalja = min(max(self.razdalja, NAJMANJSA_RAZDALJA), NAJVECJA_RAZDALJA)
        odmik = np.array([
            math.cos(self.nagib) * math.sin(self.azimut),
            math.sin(self.nagib),
            math.cos(self.nagib) * math.cos(self.azimut),
        ]) * self.razdalja
        self.kamera.local.position = tuple(self.cilj + odmik)
        self.kamera.look_at(tuple(self.cilj))

    def zavrti(self, dx, dy):
        """Vrtenje z miško (dx, dy v pikslih)."""
        self.azimut -= dx * 0.008
        self.nagib += dy * 0.006
        self._uporabi()

    def premakni(self, dx, dy):
        """Premik pogleda (pan) v ravnini zaslona."""
        desno = np.array([math.cos(self.azimut), 0.0, -math.sin(self.azimut)])
        gor = np.array([0.0, 1.0, 0.0])
        faktor = self.razdalja * 0.0018
        self.cilj += (-dx * desno + dy * gor) * faktor
        self.cilj[1] = min(max(self.cilj[1], 0.0), 6.0)
        self.cilj[0] = min(max(self.cilj[0], -30.0), 30.0)
        self.cilj[2] = min(max(self.cilj[2], -30.0), 30.0)
        self._uporabi()

    def priblizaj(self, koraki):
        """Kolesce miške: pozitivni koraki približajo."""
        self.razdalja *= 0.85 ** koraki
        self._uporabi()

    def korak(self, dt):
        """Samodejno vrtenje sobe. Vrne True, če se je kamera premaknila."""
        if not self.samodejno_vrtenje:
            return False
        self.azimut += HITROST_SAMODEJNEGA_VRTENJA * dt
        self._uporabi()
        return True
