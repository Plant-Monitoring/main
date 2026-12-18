"""Obdelava barvnih slik za FLoCIC.

FLoCIC je definiran za en kanal, zato barvno sliko razdelimo na kanale.

Načina:
    "rgb"    -> kanali R, G, B brez spremembe (vrednosti 0..255)
    "decorr" -> kanali G, R - G + 255, B - G + 255 (vrednosti 0..510)

Zamik +255 poskrbi, da so vse vrednosti nenegativne (prva vrednost zaporedja
se pri preslikavi ne spremeni, zato ne sme biti negativna). Transformacija je
celoštevilska in popolnoma povratna.
"""

import numpy as np

MODES = ("gray", "rgb", "decorr")
OFFSET = 255


def to_array(image) -> np.ndarray:
    """Pretvori PIL sliko ali numpy polje v uint8 polje oblike HxW ali HxWx3."""
    try:
        from PIL import Image

        if isinstance(image, Image.Image):
            if image.mode not in ("L", "RGB"):
                image = image.convert("RGB")
            image = np.asarray(image)
    except ImportError:
        pass
    arr = np.asarray(image)
    if arr.dtype != np.uint8:
        raise ValueError("Pričakovana je 8-bitna slika (uint8).")
    if arr.ndim == 3 and arr.shape[2] == 4:
        arr = arr[:, :, :3]
    if arr.ndim not in (2, 3) or (arr.ndim == 3 and arr.shape[2] != 3):
        raise ValueError("Podprti sta sivinska (HxW) in RGB (HxWx3) slika.")
    return arr


def split_channels(image: np.ndarray, mode: str = "decorr") -> list:
    """Razdeli sliko na kanale (int32) glede na način."""
    arr = to_array(image)
    if arr.ndim == 2:
        return [arr.astype(np.int32)]
    if mode not in ("rgb", "decorr"):
        raise ValueError(f"Neznan način za barvno sliko: {mode}")

    r = arr[:, :, 0].astype(np.int32)
    g = arr[:, :, 1].astype(np.int32)
    b = arr[:, :, 2].astype(np.int32)
    if mode == "rgb":
        return [r, g, b]
    return [g, r - g + OFFSET, b - g + OFFSET]


def merge_channels(channels: list, mode: str) -> np.ndarray:
    """Inverz split_channels; vrne uint8 sliko."""
    if mode == "gray":
        return np.asarray(channels[0]).astype(np.uint8)
    if mode == "rgb":
        r, g, b = channels
    elif mode == "decorr":
        g, rg, bg = channels
        r = rg - OFFSET + g
        b = bg - OFFSET + g
    else:
        raise ValueError(f"Neznan način: {mode}")
    out = np.stack([r, g, b], axis=2)
    if out.min() < 0 or out.max() > 255:
        raise ValueError("Rekonstruirane vrednosti so izven območja 0..255.")
    return out.astype(np.uint8)
