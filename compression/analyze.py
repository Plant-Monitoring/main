"""Analiza učinka napovedovanja in dekorelacije barv na fotografijah rastlin.

Za vsako sliko izpiše entropijo (bitov na piksel) izvirnih kanalov in napak
napovedi v načinih rgb in decorr ter preveri brezizgubnost.

Zagon:
    python -m compression.analyze ui/test_photos Calibrachoa
"""

import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image

from .color import split_channels
from .predictor import predict_errors
from .prepare import prepare_image, restore_image

EXTENSIONS = {".png", ".jpg", ".jpeg", ".bmp", ".webp", ".tif", ".tiff"}


def entropy(values: np.ndarray) -> float:
    _, counts = np.unique(values, return_counts=True)
    p = counts / counts.sum()
    return float(-(p * np.log2(p)).sum())


def bits_per_pixel(channels: list, transform) -> float:
    return sum(entropy(transform(ch)) for ch in channels)


def analyze(path: Path) -> dict:
    img = np.asarray(Image.open(path).convert("RGB"))
    rgb = split_channels(img, "rgb")
    dec = split_channels(img, "decorr")

    t0 = time.perf_counter()
    prep = prepare_image(img, "decorr")
    t1 = time.perf_counter()
    lossless = np.array_equal(restore_image(prep), img)
    t2 = time.perf_counter()

    return {
        "name": path.name,
        "size": f"{img.shape[1]}x{img.shape[0]}",
        "raw": bits_per_pixel(rgb, lambda c: c.ravel()),
        "medRgb": bits_per_pixel(rgb, predict_errors),
        "medDecorr": bits_per_pixel(dec, predict_errors),
        "prepS": t1 - t0,
        "restoreS": t2 - t1,
        "lossless": lossless,
    }


def collect(args: list) -> list:
    files = []
    for arg in args:
        p = Path(arg)
        if p.is_dir():
            files += sorted(f for f in p.iterdir() if f.suffix.lower() in EXTENSIONS)
        elif p.is_file():
            files.append(p)
    return files


def main(argv=None):
    files = collect(argv if argv is not None else sys.argv[1:])
    if not files:
        print("Uporaba: python -m compression.analyze <slika|mapa> [...]")
        return 1
    header = f"{'slika':<22}{'velikost':>11}{'izvirno':>9}{'MED rgb':>9}{'MED dec':>9}{'prip. s':>9}{'rekon. s':>9}  brezizg."
    print(header)
    print("-" * len(header))
    for f in files:
        r = analyze(f)
        print(
            f"{r['name'][:21]:<22}{r['size']:>11}{r['raw']:>9.2f}{r['medRgb']:>9.2f}"
            f"{r['medDecorr']:>9.2f}{r['prepS']:>9.2f}{r['restoreS']:>9.2f}  {'da' if r['lossless'] else 'NE'}"
        )
    print(
        "\nVrednosti so entropija v bitih na piksel (vsota treh kanalov; izvirno = 24 bpp brez kompresije)."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
