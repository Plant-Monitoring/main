"""3D soba za Plant Monitor (pygfx).

Moduli:
    stanje        – skupni dogodki med deli aplikacije (detekcija, MQTT, interakcija)
    barve         – barvna paleta sobe (bordo, bež, črna, olivna)
    geometrija    – pomožne funkcije za osnovna telesa in materiale
    okolje        – soba s pohištvom (sprednja stena s steklenimi vrati na teraso)
    prosojne_stene – sprednja stena ob vratih je prosojna za pogled, svetloba skozi njo ne gre
    dvorisce      – trata, terasa, pot, grede, grmovje in drevesa okoli hiše
    nebo          – barva neba, sonce, luna in zvezde
    modeli_rezervni – proceduralni modeli, kadar .glb datoteka še ne obstaja
    nalagalnik    – nalaganje .glb modelov in iskanje delov po imenih
    postavitev    – postavitev modelov na pohištvo (hierarhija)
    zalivalni_sistem – senzor vlage zapičen v zemljo lončka, kabli do škatle STM32
    detekcija3d   – prikaz rezultata /api/detect na rastlini
    soncni_cikel  – dan in noč po slovenskem času: položaj sonca, luči, nebo, sončni žarki
    orbita        – orbitalna kamera kot v Blenderju (vrtenje, premik, približevanje)
    scena         – izrisovalnik, kamera, luči in izris v sliko za Tkinter
"""
