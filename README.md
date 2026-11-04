<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/API-FastAPI-009688?logo=fastapi&logoColor=white" alt="FastAPI">
  <img src="https://img.shields.io/badge/ML-TensorFlow%20%7C%20Keras-FF6F00?logo=tensorflow&logoColor=white" alt="TensorFlow Keras">
  <img src="https://img.shields.io/badge/Model-EfficientNetB0-8E24AA" alt="EfficientNetB0">
  <br>
  <img src="https://img.shields.io/badge/GUI-Tkinter-4B8BBE" alt="Tkinter">
  <img src="https://img.shields.io/badge/Sensors-STM32-03234B?logo=stmicroelectronics&logoColor=white" alt="STM32">
  <img src="https://img.shields.io/badge/Database-SQL-336791?logo=postgresql&logoColor=white" alt="Database">
  <img src="https://img.shields.io/badge/Deploy-Docker-2496ED?logo=docker&logoColor=white" alt="Docker">
  <img src="https://img.shields.io/badge/CI%2FCD-GitHub%20Actions-2088FF?logo=githubactions&logoColor=white" alt="CI/CD">
  <br>
  <img src="https://img.shields.io/badge/Domain-Plant%20Health-2E7D32" alt="Domain">
  <img src="https://img.shields.io/badge/Analysis-Light%20Conditions-F9A825" alt="Analysis">
  <img src="https://img.shields.io/badge/Reproducibility-Docker%20%2B%20GHCR-43A047" alt="Reproducibility">
  <img src="https://img.shields.io/badge/Status-Done-4CAF50" alt="Status">
</p>
# Sistem za spremljanje in analizo svetlobnih razmer za zdravje rastlin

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
- periodično vzorčenje,
- osnovna validacija meritev,
- shranjevanje surovih podatkov.

### 2. Obdelava in analiza

- filtriranje in glajenje signalov,
- izračun ključnih parametrov (intenziteta, povprečja, odstopanja),
- primerjava z referenčnimi pragovi,
- analiza višine in zdravstvenega stanja rastlin (model EfficientNetB0),
- napoved rasti in barve ter priporočilni sistem.

### 3. Vizualizacija

- grafični prikaz časovnih serij,
- prikaz povprečnih vrednosti in trendov,
- interpretacija rezultatov za uporabnika,
- namizni vmesnik (Tkinter) s svetlo in temno temo,
- spletni vmesnik s 3D pogledom prostora (NiceGUI + Three.js/WebGL).

### 4. Integracija sistema

- povezava med strojno in programsko komponento,
- enotna podatkovna struktura,
- zaledni del (FastAPI), ki streže napovedi modelov,
- možnost nadaljnje nadgradnje (npr. samodejno prilagajanje svetlobe).

### 5. Testiranje in validacija

- funkcionalno testiranje posameznih modulov,
- preverjanje stabilnosti sistema,
- samodejni potek CI/CD (GitHub Actions),
- dokumentacija delovanja.

## Tehnologije

- Python (Tkinter, NiceGUI, FastAPI, TensorFlow/Keras, PyTorch, Pillow),
- Three.js (WebGL) za 3D prikaz v brskalniku,
- STM32 za zajem svetlobnih podatkov,
- Docker in docker-compose za kontejnerizacijo,
- GitHub Actions za CI/CD.

## Namestitev in zagon

```bash
git clone https://github.com/Plant-Monitoring/main.git
cd main
```

Zagon grafičnega vmesnika:

```bash
cd ui
python main.py
```

Zagon zalednega strežnika (API):

```bash
python API/api.py
```

Zagon spletnega vmesnika s 3D pogledom (http://localhost:8080):

```
pip install -r docker/requirements-web.txt
python -m web.main
```

Zagon prek Dockerja:

```bash
docker compose -f docker/docker-compose.ubuntu.yml up
```

## Spletni vmesnik s 3D pogledom

Mapa `web/` vsebuje spletni vmesnik, napisan v celoti v Pythonu (NiceGUI). 3D prizor se izriše v brskalniku z WebGL (Three.js), zato deluje na Windows, macOS, Linuxu in telefonu brez X11.

Funkcionalnosti:

- **3D prostor** z oknom, mizo, polico in kavčem; rastlino lahko premikamo z vlečenjem ali dvoklikom na tla, mizo ali okensko polico.
- **Simulacija svetlobe**: položaj sonca za Maribor glede na uro in datum, oblačnost, svetlobni snop skozi okno, sence in toplotni zemljevid osvetljenosti (lux) po prostoru.
- **Osvetljenost na rastlini**: neposredna sončna svetloba, difuzna svetloba neba skozi okno, odbita svetloba in stropna luč; dnevni profil in DLI.
- **Temperatura, vlaga tal, zalivanje in rezervoar** z animacijo zalivanja, samodejnim zalivanjem in opozorilom ob nizkem nivoju vode.
- **Urejevalnik položajev**: shranjevanje položajev in primerjava (svetloba, temperatura, vlaga) z oceno najboljšega položaja za izbrano vrsto rastline.
- **ML**: napoved rasti in barve prek obstoječega `/growth` endpointa (vhodni podatki se izračunajo iz simulacije za trenutni položaj) ter preverjanje zdravja s fotografijo prek `/api/detect`; napoved lahko prikažemo neposredno na 3D modelu.
- **Zaznavanje premika** rastline in uvoz svetlobnih podatkov (`.bin`, `.npz`).

Konfiguracija (okoljske spremenljivke):

| Spremenljivka | Privzeto | Opis |
|---|---|---|
| `PLANT_API_URL` | `http://localhost:5000` | naslov FastAPI strežnika |
| `PLANT_SERIAL_PORT` | (prazno) | serijska vrata STM32, npr. `/dev/ttyUSB0` ali `COM3` |
| `PLANT_SERIAL_BAUD` | `115200` | hitrost serijske povezave |
| `PLANT_WEB_PORT` | `8080` | vrata spletnega vmesnika |
| `PLANT_DATA_DIR` | `web/data` | mapa za shranjeno stanje |

STM32 pošilja eno meritev na vrstico, npr. `lux=812.4,temp=22.1,moisture=64` ali `812.4,22.1,64`. Brez senzorja vmesnik uporablja simulirane vrednosti.

Testi: `pytest web/tests`

## Upravljanje različic (struktura Git)

Projekt uporablja strukturiran razvojni model:

- `main` – stabilna, preverjena različica,
- `develop` – aktivna razvojna veja,
- `feature/*` – implementacija posameznih funkcionalnosti.

## Trenutno stanje

Projekt je zaključen. Implementirane in integrirane so vse ključne komponente sistema:

- zajem svetlobnih podatkov s senzorji STM32,
- predobdelava in analiza svetlobnih razmer,
- analiza višine in zdravstvenega stanja rastlin (model EfficientNetB0),
- napoved rasti in barve ter priporočilni sistem,
- zaledni del (FastAPI) in namizni grafični vmesnik (Tkinter) s svetlo in temno temo,
- spletni vmesnik s 3D pogledom (NiceGUI, WebGL),
- kontejnerizacija (Docker) in samodejni potek CI/CD (GitHub Actions).

## Avtorji

- Anastasija Temova
- David Boshevski
- Damjan Milenković

Mentor: Marko Bizjak

## Licenca

Projekt je objavljen pod licenco MIT (glej datoteko `LICENSE`).
