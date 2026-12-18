"""FLoCIC korak 1: napovedovanje s prediktorjem MED (JPEG-LS).

Za piksel X z levim sosedom a, zgornjim b in zgornjim levim c:
    c >= max(a, b)  ->  P = min(a, b)
    c <= min(a, b)  ->  P = max(a, b)
    sicer           ->  P = a + b - c

Robovi:
    (0, 0)          ->  P = 0
    prva vrstica    ->  P = a (levi sosed)
    prvi stolpec    ->  P = b (zgornji sosed)

Shranimo napako E = X - P. Kodiranje je vektorizirano (napoved uporablja
izvirne vrednosti), dekodiranje pa mora iti piksel za pikslom, ker je
napoved odvisna od že rekonstruiranih sosedov.
"""

import numpy as np


def _med(a, b, c):
    """Vektoriziran prediktor MED na poljih enake oblike."""
    mn = np.minimum(a, b)
    mx = np.maximum(a, b)
    return np.where(c >= mx, mn, np.where(c <= mn, mx, a + b - c))


def predict_errors(channel: np.ndarray) -> np.ndarray:
    """Vrne napake napovedi E = X - P za en kanal (2D) kot int32 poravnano po vrsticah."""
    if channel.ndim != 2:
        raise ValueError("Pričakovan je en kanal (2D polje).")
    img = channel.astype(np.int32)
    height, width = img.shape
    pred = np.zeros_like(img)

    if width > 1:
        pred[0, 1:] = img[0, :-1]
    if height > 1:
        pred[1:, 0] = img[:-1, 0]
    if height > 1 and width > 1:
        a = img[1:, :-1]
        b = img[:-1, 1:]
        c = img[:-1, :-1]
        pred[1:, 1:] = _med(a, b, c)

    return (img - pred).ravel()


def reconstruct_from_errors(errors: np.ndarray, width: int, height: int) -> np.ndarray:
    """Inverz predict_errors: iz napak rekonstruira kanal (int32, oblika height x width)."""
    errorList = np.asarray(errors, dtype=np.int64).tolist()
    if len(errorList) != width * height:
        raise ValueError("Število napak se ne ujema z velikostjo slike.")

    rows = []
    prevRow = None
    idx = 0
    for y in range(height):
        row = [0] * width
        for x in range(width):
            e = errorList[idx]
            idx += 1
            if y == 0:
                p = row[x - 1] if x > 0 else 0
            elif x == 0:
                p = prevRow[0]
            else:
                a = row[x - 1]
                b = prevRow[x]
                c = prevRow[x - 1]
                if a < b:
                    mn, mx = a, b
                else:
                    mn, mx = b, a
                if c >= mx:
                    p = mn
                elif c <= mn:
                    p = mx
                else:
                    p = a + b - c
            row[x] = p + e
        rows.append(row)
        prevRow = row

    return np.array(rows, dtype=np.int32).reshape(height, width)
