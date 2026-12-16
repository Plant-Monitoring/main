# 3D modeli za 3D sobo

Stran **3D Room** naloži modele iz te mape. Če datoteke ni, se uporabi vgrajen (proceduralni) model z enakimi imeni delov, zato aplikacija deluje tudi brez njih.

| Datoteka | Model | Kje stoji | Obvezna imena delov |
|---|---|---|---|
| `loncek.glb` | lonček z rastlino | na klubski mizici | `Listi` (skupina ali objekt z vsemi listi) |
| `zalivalni_sistem.glb` | zalivalni sistem | na klubski mizici (levo) | `SenzorVlage`, `GlavaSenzorja`, `KonicaSenzorja`, `PrikljucekSenzorja` |
| `zalivalka.glb` | zalivalka | na tleh ob mizici | – |
| `monitor.glb` | monitor | na pisalni mizi | `Ekran` |

## Že dodani modeli

- `loncek.glb` – saksija z rastlino (vir: `viri/saksija.blend`)
- `zalivalka.glb` – zalivalka (vir: `viri/zalivalka.blend`)
- `zalivalni_sistem.glb` – zalivalni sistem: škatla STM32, kozarec z vodo, razpršilka s črpalko in senzor vlage (vir: `viri/zalivalni_sistem.blend`); aplikacija senzor zapiči v zemljo lončka in nariše kable do škatle

Vsi so pretvorjeni s skripto `izvozi_iz_blenderja.py` (`pip install bpy`, nato `python izvozi_iz_blenderja.py` v tej mapi). Ko spremenite `.blend`, skripto zaženite znova.

## Izvoz iz Blenderja

1. Poimenujte dele v Outlinerju (dvoklik na ime), npr. `Listi`, `Ekran`, `LED`.
2. Deli, ki jih aplikacija spreminja, naj imajo svoj material (listi, ekran, LED).
3. File > Export > glTF 2.0: format **glTF Binary (.glb)**, Include: *Selected Objects* (ali celoten model), Transform: *+Y Up*, Data > Mesh: *Apply Modifiers*.
4. Datoteko shranite sem z imenom iz tabele.

Velikost ni pomembna: nalagalnik model samodejno pomanjša/poveča na pravo višino in ga postavi z dnom na podlago.
