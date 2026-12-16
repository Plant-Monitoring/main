"""Skupno stanje in dogodki (event bus) za 3D sobo.

Vsi deli aplikacije komunicirajo samo prek teme in podatkov:
    stanje.oddaj("detekcija", rezultat)       – pošlje dogodek
    stanje.poslusaj("detekcija", funkcija)    – se naroči na dogodek

Teme, ki jih uporabljamo:
    "detekcija"   – rezultat /api/detect (slovar s status, confidence, color ...)
    "senzorji"    – podatki iz MQTT (svetloba, temperatura)
    "rast"        – rezultat /growth (guess, color)
    "izbira"      – izbran objekt v sceni (interakcija)

Pozor: Tkinter in pygfx tečeta v glavni niti. Iz drugih niti (MQTT, HTTP)
kličite oddaj_iz_niti(); dogodek se nato obdela v glavni niti v
obdelaj_cakajoce(), ki ga kliče zanka izrisa na strani 3D sobe.
"""

import queue
from collections import defaultdict


class Stanje:
    def __init__(self):
        # tema -> seznam funkcij, ki poslušajo
        self._poslusalci = defaultdict(list)
        # zadnji podatki vsake teme (npr. za stran, ki se odpre kasneje)
        self.zadnje = {}
        # dogodki iz drugih niti, ki še čakajo na obdelavo v glavni niti
        self._cakajoci = queue.Queue()

    def poslusaj(self, tema, funkcija):
        """Naroči funkcijo na temo. Vrne funkcijo za odjavo."""
        self._poslusalci[tema].append(funkcija)

        def odjavi():
            if funkcija in self._poslusalci[tema]:
                self._poslusalci[tema].remove(funkcija)

        return odjavi

    def oddaj(self, tema, podatki=None):
        """Pošlje dogodek vsem poslušalcem teme (samo iz glavne niti)."""
        self.zadnje[tema] = podatki
        for funkcija in list(self._poslusalci[tema]):
            try:
                funkcija(podatki)
            except Exception as napaka:
                print(f"[stanje] napaka pri poslušalcu teme '{tema}': {napaka}")

    def oddaj_iz_niti(self, tema, podatki=None):
        """Varno pošiljanje iz druge niti – dogodek se obdela kasneje."""
        self._cakajoci.put((tema, podatki))

    def obdelaj_cakajoce(self):
        """Obdela vse dogodke iz drugih niti. Kliče se v glavni niti."""
        while True:
            try:
                tema, podatki = self._cakajoci.get_nowait()
            except queue.Empty:
                return
            self.oddaj(tema, podatki)


# Ena skupna instanca za celo aplikacijo
stanje = Stanje()
