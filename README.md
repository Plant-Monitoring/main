<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/API-FastAPI-009688?logo=fastapi&logoColor=white" alt="FastAPI">
  <img src="https://img.shields.io/badge/ML-TensorFlow%20%7C%20Keras-FF6F00?logo=tensorflow&logoColor=white" alt="TensorFlow Keras">
  <img src="https://img.shields.io/badge/ML-PyTorch-EE4C2C?logo=pytorch&logoColor=white" alt="PyTorch">
  <img src="https://img.shields.io/badge/Model-EfficientNetB0-8E24AA" alt="EfficientNetB0">
  <br>
  <img src="https://img.shields.io/badge/GUI-Tkinter-4B8BBE" alt="Tkinter">
  <img src="https://img.shields.io/badge/3D-pygfx-6A1B9A" alt="pygfx">
  <img src="https://img.shields.io/badge/Web-NiceGUI-5898D4" alt="NiceGUI">
  <img src="https://img.shields.io/badge/Sensors-STM32-03234B?logo=stmicroelectronics&logoColor=white" alt="STM32">
  <img src="https://img.shields.io/badge/Data-CSV%20%2B%20JSON-607D8B" alt="Data">
  <img src="https://img.shields.io/badge/Deploy-Docker-2496ED?logo=docker&logoColor=white" alt="Docker">
  <img src="https://img.shields.io/badge/CI%2FCD-GitHub%20Actions-2088FF?logo=githubactions&logoColor=white" alt="CI/CD">
  <br>
  <img src="https://img.shields.io/badge/Domain-Plant%20Health-2E7D32" alt="Domain">
  <img src="https://img.shields.io/badge/Analysis-Light%20Conditions-F9A825" alt="Analysis">
  <img src="https://img.shields.io/badge/Reproducibility-Docker%20%2B%20GHCR-43A047" alt="Reproducibility">
  <img src="https://img.shields.io/badge/Status-Done-4CAF50" alt="Status">
</p>

# Sistem za spremljanje in analizo svetlobnih razmer za zdravje rastlin

> **Razvojna veja (`develop`).** To je aktivna razvojna oziroma integracijska veja. Funkcijske veje (`feature/*`) se združujejo sem in se po preverjanju izdajo v vejo `main`.

## Pregled projekta

Projekt obravnava razvoj integriranega sistema za spremljanje, analizo in interpretacijo svetlobnih pogojev, ki vplivajo na rast in fiziološko stanje rastlin.

Sistem omogoča:

- zajem svetlobnih podatkov s pomočjo strojnih senzorjev,
- digitalno obdelavo in filtriranje meritev,
- analizo svetlobnih parametrov,
- vizualizacijo rezultatov,
- podporo pri odločanju glede optimalnih pogojev za rast rastlin.

Cilj je vzpostaviti modularno, razširljivo in merljivo platformo za nadzor svetlobnih pogojev v nadzorovanih okoljih (npr. rastlinjaki, laboratoriji, notranji prostori).

## Tehnični cilji

- implementacija zanesljivega zajema svetlobnih podatkov (vzorčenje v realnem času ali periodično),
- kalibracija in validacija senzorjev,
- predobdelava podatkov (filtriranje šuma, normalizacija),
- analiza svetlobnih pogojev glede na definirane pragove,
- vizualna predstavitev časovnih serij,
- modularna arhitektura sistema za nadaljnjo razširljivost.

## Arhitektura sistema

Sistem je zasnovan modularno in je razdeljen na naslednje komponente.

### 1. Zajem podatkov

- branje podatkov iz svetlobnih senzorjev (STM32),
- branje datotek z meritvami (`.bin`, `.npz`),
- osnovna validacija meritev,
- shranjevanje meritev v lokalno zgodovino (JSON).

### 2. Obdelava in analiza

- filtriranje in glajenje signalov,
- izračun ključnih parametrov (intenziteta, povprečja, odstopanja),
- primerjava z referenčnimi pragovi,
- ocena višine rastline s fotografije (barvni in robni model),
- detekcija zdravstvenega stanja rastlin (model EfficientNetB0),
- napoved rasti in barve (PyTorch) ter priporočilni sistem za izbiro rastlin.

### 3. Vizualizacija

- grafični prikaz časovnih serij,
- prikaz povprečnih vrednosti in trendov,
- interpretacija rezultatov za uporabnika,
- namizni vmesnik (Tkinter) s svetlo in temno temo,
- interaktivna 3D soba (pygfx) s potekom dneva in noči ter modeli iz Blenderja,
- spletni vmesnik (NiceGUI) s 3D prikazom sobe.

### 4. Integracija sistema

- povezava med strojno in programsko komponento,
- enotna podatkovna struktura (seznam rastlin v `database/plants.py`),
- zaledni del (FastAPI), ki streže napovedi modelov,
- možnost nadaljnje nadgradnje (npr. samodejno prilagajanje svetlobe).

### 5. Testiranje in validacija

- funkcionalno testiranje posameznih modulov (`pytest web/tests`),
- preverjanje stabilnosti sistema,
- samodejni potek CI/CD (GitHub Actions: lint, testi, gradnja Docker slik),
- dokumentacija delovanja.

## Tehnologije

- Python (Tkinter, FastAPI, NiceGUI, TensorFlow/Keras, PyTorch, Pillow, Matplotlib, pandas),
- pygfx za 3D sobo, Blender za 3D modele,
- STM32 za zajem svetlobnih podatkov,
- Docker in docker-compose za kontejnerizacijo,
- GitHub Actions za CI/CD.

## Struktura projekta

```
API/          zaledni del (FastAPI): api.py (poti), schemas.py, cnn_detection.py, growth_prediction.py, weights/
models/       detekcija zdravja, ocena višine rastline, priporočilni sistem
database/     seznam rastlin (plants.py)
ui/           namizni vmesnik (Tkinter)
  main.py     glavno okno
  pages/      strani aplikacije + skupni gradniki (theme.py, widgets.py, storage.py, charts.py, sidebar.py)
  soba3d/     3D soba (pygfx)
  modeli/     3D modeli iz Blenderja (.glb) in viri (.blend)
web/          spletni vmesnik (NiceGUI) s testi v web/tests
docker/       Dockerfile-i, requirements in docker-compose
docs/         projektna dokumentacija
```

## Namestitev in zagon

```bash
git clone https://github.com/Plant-Monitoring/main.git
cd main
git checkout develop
python -m venv venv
source venv/bin/activate
```

### Namizni vmesnik (Tkinter)

```bash
pip install -r docker/requirements-gui.txt pandas
cd ui
python main.py
```

Prijava: uporabniško ime `Anastasija`, `David` ali `Damjan`, geslo `plant123`.

### 3D soba

Stran **3D Room** (v meniju pod Settings) prikazuje 3D model sobe z rastlino, zalivalnim sistemom, pohištvom in dvoriščem. Potrebni paketi (`pygfx`, `rendercanvas`, `gltflib`, `tzdata`) so že v `docker/requirements-gui.txt`.

Upravljanje pogleda (kot v Blenderju):

- vlečenje z levim ali srednjim gumbom miške vrti sobo,
- Shift + vlečenje ali desni gumb premika pogled,
- kolesce ali gumba **+** / **−** približujeta, dvoklik ali **Reset** ponastavi pogled,
- **Auto-rotate** sobo počasi vrti.

Čas in svetloba:

- **Live (SI)** – sonce sledi pravemu času v Sloveniji (Maribor), podnevi sončni žarki skozi okno, ponoči se prižgejo svetila v sobi,
- **Time-lapse** – 24 ur v eni minuti,
- z drsnikom izberete poljubno uro,
- drsnika **Sunlight** in **Room lamps** ročno nastavita jakost sonca in svetil (0–200 %).

Stena na strani vrat je prosojna, da se vidi v sobo, a ne prepušča svetlobe. Svetila v sobi mečejo sence, zato svetloba ponoči ne uhaja ven.

Z gumbom **Upload photo & detect** naložite fotografijo rastline. Rezultat detekcije zdravja se prikaže na listih in oznaki nad rastlino v 3D sobi (enako kot na strani Detection).

Modeli iz Blenderja so v `ui/modeli/` (`loncek.glb`, `zalivalka.glb`, `zalivalni_sistem.glb`, viri `.blend` v `ui/modeli/viri/`). Senzor vlage je zapičen v zemljo lončka, kabli vodijo do škatle STM32. Navodila za izvoz so v `ui/modeli/README.md`. Če modela ni, se uporabi vgrajen nadomestni model.

Koda 3D sobe:

- `ui/pages/soba3d.py` – stran v aplikaciji (`soba3d_plosca.py` stranska plošča, `soba3d_miska.py` upravljanje kamere),
- `ui/soba3d/` – scena (`scena.py`), soba in okno (`okolje.py`), pohištvo (`pohistvo.py`), mere sobe (`mere.py`), dvorišče (`dvorisce.py`), nebo (`nebo.py`), potek sonca (`soncni_cikel.py`), nalaganje modelov (`nalagalnik.py`), zalivalni sistem in senzor (`zalivalni_sistem.py`).

### Zaledni strežnik (API)

```bash
pip install -r docker/requirements-api.txt pandas tensorflow
python API/api.py
```

API teče na `http://localhost:5000`, dokumentacija na `http://localhost:5000/docs`.

| Pot | Opis |
|---|---|
| `GET /api/health` | stanje strežnika in modelov |
| `POST /recommend` | priporočila rastlin glede na želje |
| `POST /api/detect` | detekcija zdravja iz slike (upload) |
| `POST /api/detect/base64` | detekcija zdravja iz slike (base64) |
| `POST /growth` | napoved rasti in barve |

### Spletni vmesnik (NiceGUI)

```bash
pip install -r docker/requirements-web.txt
python -m web.main
```

Vmesnik je na `http://localhost:8080`. Testi: `pytest -q web/tests`.

### Docker

Celoten sistem (API, spletni in namizni vmesnik) na Linuxu, macOS in Windows:

```bash
docker compose -f docker/docker-compose.yml up --build
```

Namizni vmesnik se odpre v brskalniku na `http://localhost:6080`, spletni na `http://localhost:8080`, API pa na vratih `8000`. Senzor STM32, deljenje datotek in težave: `docker/README-docker.md`.

Na Linuxu lahko namizni vmesnik odprete tudi kot okno X11: `docker/README-docker-ubuntu.md`.

## Upravljanje različic (struktura Git)

Projekt uporablja strukturiran razvojni model (GitFlow):

- `main` – stabilna, preverjena različica,
- `develop` – aktivna razvojna veja (ta veja),
- `feature/*` – implementacija posameznih funkcionalnosti.

## Razvojni potek

1. Nova funkcionalnost se razvija v svoji veji `feature/*`, ki izhaja iz veje `develop`.
2. Ko je funkcionalnost dokončana, se prek pull requesta združi nazaj v vejo `develop`.
3. Po preverjanju (CI: lint, testi in gradnja slik) se veja `develop` združi v vejo `main`, kjer se slike objavijo v GHCR.

## Trenutno stanje

Projekt je zaključen. V veji `develop` so integrirane vse ključne komponente sistema:

- zajem svetlobnih podatkov s senzorji STM32,
- predobdelava in analiza svetlobnih razmer,
- ocena višine in detekcija zdravstvenega stanja rastlin (model EfficientNetB0),
- napoved rasti in barve ter priporočilni sistem,
- zaledni del (FastAPI), namizni vmesnik (Tkinter) s svetlo in temno temo ter spletni vmesnik (NiceGUI),
- interaktivna 3D soba (pygfx) s potekom dneva in noči,
- kontejnerizacija (Docker) in samodejni potek CI/CD (GitHub Actions).

## Avtorji

- Anastasija Temova
- David Boshevski
- Damjan Milenković

Mentor: Marko Bizjak

## Licenca

Projekt je objavljen pod licenco MIT (glej datoteko `LICENSE`).
