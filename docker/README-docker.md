# Docker za Linux, macOS in Windows

Celoten sistem (API, grafični in spletni vmesnik ter senzor STM32) deluje enako na vseh treh
sistemih. Potrebujete samo Docker (Docker Desktop na macOS in Windows).

## Zagon

Iz korena repozitorija:

```bash
docker compose -f docker/docker-compose.yml up --build
```

- Vmesnik: `http://localhost:6080`
- Spletni vmesnik: `http://localhost:8080`
- API: `http://localhost:8000/docs`

Če imate nameščen Python, vse skupaj zažene in odpre brskalnik ena skripta
(`Ctrl+C` vse ustavi). Na Windows namesto `python3` uporabite `python`:

```bash
python3 docker/run.py
```

## Senzor STM32

Docker Desktop kontejnerju ne more predati naprave USB. Zato senzor na računalniku
bere majhna skripta `serial_bridge.py` in podatke po TCP pošilja kontejnerju.

```bash
python3 -m pip install pyserial
python3 docker/run.py --sensor
```

Vrata se najdejo samodejno. Ročno jih določite tako:

| Sistem | Primer |
|---|---|
| Windows | `python docker/run.py --sensor COM3` |
| macOS | `python3 docker/run.py --sensor /dev/cu.usbmodem1101` |
| Linux | `python3 docker/run.py --sensor /dev/ttyACM0` |

V aplikaciji nato na nadzorni plošči kliknite **LIVE SENSOR**. Ob kliku na **STOP**
se posnetek shrani v zgodovino.

Most lahko zaženete tudi posebej: `python3 docker/serial_bridge.py`.

Podprte oblike vrstic (115200 baud):

- `lux=812.4,temp=22.1` ali `812.4,22.1` – vrednost v luksih,
- `A1: 812, A2: 40, A3: 7, t: 23` – surove vrednosti ADC. Privzeto se prikaže kanal
  `A1`; drugega izberete s spremenljivko okolja `PLANT_SENSOR_CHANNEL` (npr. `A2`).

## Datoteke

Fotografije ter datoteke `.bin` in `.npz` kopirajte v mapo `shared/`. Okna za izbiro
datotek v aplikaciji se odprejo v tej mapi.

Zgodovina, galerija in tema se hranijo v Docker volumnu `gui-data`. Izbrišete jih z:

```bash
docker compose -f docker/docker-compose.yml down -v
```

## Kako deluje

| Del | Opis |
|---|---|
| `api` | FastAPI z modeli, vrata 8000. |
| `gui` | Tkinter na navideznem zaslonu (TigerVNC), v brskalniku prikazan prek noVNC, vrata 6080. Strežnik X na računalniku ni potreben. |
| `web` | Spletni vmesnik (NiceGUI), vrata 8080. |
| `serial_bridge.py` | Teče na računalniku in serijska vrata deli na TCP vratih 7777. |

Vrata 6080, 8000 in 8080 so dostopna samo z istega računalnika.

## Težave

- **Senzor ni dosegljiv na Linuxu:** požarni zid lahko blokira promet iz kontejnerja:
  `sudo ufw allow from 172.16.0.0/12 to any port 7777 proto tcp`
- **`Permission denied` na serijskih vratih (Linux):** `sudo usermod -aG dialout $USER`,
  nato se znova prijavite.
- **Vrata so zasedena:** zaprite druge programe, ki berejo senzor (npr. Arduino Serial Monitor).
