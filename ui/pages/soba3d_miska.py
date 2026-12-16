"""Upravljanje kamere z miško in sledilno ploščico (kot v Blenderju)."""

import tkinter as tk


class UpravljanjeMiske:
    """Mixin za Soba3DPage."""

    def _vezi_misko(self):
        p = self.pogled
        p.config(cursor="fleur")
        for gumb in (1, 2, 3):
            p.bind(f"<ButtonPress-{gumb}>", self._ob_pritisku)
            p.bind(f"<B{gumb}-Motion>", lambda e, g=gumb: self._ob_vlecenju(e, g))
        p.bind("<MouseWheel>", lambda e: self._ob_kolescku(1 if e.delta > 0 else -1))
        p.bind("<Button-4>", lambda e: self._ob_kolescku(1))
        p.bind("<Button-5>", lambda e: self._ob_kolescku(-1))
        p.bind("<Double-Button-1>", lambda e: self._ponastavi_pogled())
        # Tk 9 na macOS pošilja drsenje z dvema prstoma na sledilni ploščici kot <TouchpadScroll>
        try:
            p.bind("<TouchpadScroll>", self._ob_sledilni_ploscici)
        except tk.TclError:
            pass  # Tk 8.6 tega dogodka ne pozna; tam deluje <MouseWheel>

    def _ob_sledilni_ploscici(self, dogodek):
        try:
            _, dy = self.tk.call("tk::PreciseScrollDeltas", dogodek.delta)
        except tk.TclError:
            return
        if dy:
            self._ob_kolescku(float(dy) / 40.0)

    def _ob_pritisku(self, dogodek):
        self._zadnja_miska = (dogodek.x, dogodek.y)

    def _ob_vlecenju(self, dogodek, gumb):
        if not self.scena or not hasattr(self, "_zadnja_miska"):
            return
        dx = dogodek.x - self._zadnja_miska[0]
        dy = dogodek.y - self._zadnja_miska[1]
        self._zadnja_miska = (dogodek.x, dogodek.y)
        shift = bool(dogodek.state & 0x0001)
        # Levi ali srednji gumb vrti (Blender: srednji), Shift ali desni gumb premika
        if gumb == 3 or shift:
            self.scena.premakni(dx, dy)
        else:
            self.scena.zavrti(dx, dy)

    def _ob_kolescku(self, koraki):
        if self.scena:
            self.scena.priblizaj(koraki)
