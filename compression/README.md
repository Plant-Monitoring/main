# compression – FLoCIC (Multimedija)

Brezizgubna kompresija fotografij rastlin z algoritmom FLoCIC.

| Korak | Modul | Avtor |
|---|---|---|
| 1. Napovedovanje (MED, JPEG-LS) | `predictor.py` | Anastasija Temova |
| 2. Preslikava napak | `mapping.py` | Anastasija Temova |
| 3. Kumulativne vsote | `mapping.py` | Anastasija Temova |
| Barvni kanali in dekorelacija R − G, B − G | `color.py` | Anastasija Temova |
| 4. Interpolativno kodiranje, BitWriter/BitReader, glava | – | David Boshevski |
| Integracija v API/UI, CI testi, meritve | – | Damjan Milenković |

## Uporaba

```python
from PIL import Image
from compression import prepare_image, restore_image

img = Image.open("ui/test_photos/healty.png")
prep = prepare_image(img, mode="decorr")
restored = restore_image(prep)
```

`prepare_image` vrne `PreparedImage`:

- `width`, `height`, `mode` (`gray`, `rgb` ali `decorr`)
- `channels`: seznam `PreparedChannel`, vsak ima `sums` (nepadajoče zaporedje int64) ter `first`, `last`, `count`

## Vmesnik za interpolativno kodiranje

Za vsak kanal se zakodira `channel.sums`. Glava potrebuje:

- `width`, `height`, `mode`
- za vsak kanal: `first` (C₀), `last` (Cₙ₋₁), `count` (n = width · height)

Dekoder iz glave in bitnega toka obnovi `sums` za vsak kanal, sestavi `PreparedImage` in pokliče `restore_image`.

## Načina za barvne slike

- `rgb`: kanali R, G, B (0..255)
- `decorr`: kanali G, R − G + 255, B − G + 255 (0..510), povratno brez izgub

## Testi in analiza

```bash
pytest -q tests/test_compression_prepare.py
python -m compression.analyze ui/test_photos Calibrachoa
```

Rezultat analize (entropija v bitih na piksel, vsota treh kanalov):

| Slika | Velikost | Izvirno | MED rgb | MED decorr |
|---|---|---|---|---|
| Disease Detected.png | 1536x1024 | 20.73 | 6.06 | 4.95 |
| dead.png | 800x556 | 8.91 | 7.67 | 6.54 |
| healty.png | 1024x1024 | 21.17 | 6.98 | 5.40 |
| needs water.png | 2048x1365 | 21.78 | 5.93 | 3.27 |
| C1.png | 568x757 | 22.92 | 14.06 | 9.06 |
| C2.png | 568x757 | 21.90 | 11.49 | 7.63 |
| C3.png | 568x757 | 22.51 | 10.09 | 6.55 |

Dekorelacija zmanjša entropijo napak na vseh testnih slikah, zato je `decorr` privzeti način.
