# Van conceptregeling naar publieke regeling

Een aanvraag via **Beheer regelingen** levert een conceptvideo op. De
publieke keuzelijst leest uit `frontend/config/partnerpensioen.json`.
Een concept wordt pas publiek na expliciet akkoord op beide filmpaden en
een statische uitrol.

## Voorbereiden en goedkeuren

1. Bewaar de regelingcode, het percentage, de uitloopduur, de conceptlink
   en de SHA-256 uit de afgeronde job. Controleer de checksum van de
   opgehaalde conceptvideo en selecteer daarin de juiste regeling.
2. Controleer **Partnerpensioen** op de regelingwaarden, gesproken tekst,
   ondertitels en animaties. Neem voor de gekozen regeling de MP3 en de
   bijbehorende tijdlijn uit het goedgekeurde concept over.
3. Bereid ook **Uitdiensttreding** voor met een bijpassende MP3 en tijdlijn.
   De huidige kandidaatgenerator levert alleen de volledige
   Partnerpensioen-opname. Laat de tweede versie apart maken en beoordelen.
   Controleer vooral of de uitgesproken uitloopduur, de ondertiteling en
   de weergegeven duur gelijk zijn. Gebruik één tijdlijn per opname.
4. Leg beide afspeelversies samen ter goedkeuring voor. Vermeld welk concept
   is beoordeeld en leg de goedkeuring vast in de PR. Als een opname of
   bijbehorende tijdlijn ontbreekt, blijft de regeling in concept.

## Publicatie voorbereiden

1. Voeg de twee goedgekeurde MP3's toe onder
   `frontend/assets/partnerpensioen/`. Voeg onder `regelingen` in
   `frontend/config/partnerpensioen.json` één nieuwe code toe, met
   `percentage`, `maanden`, `audio`, `timeline` en een `uitdienst`-object
   met eigen `audio` en `timeline`. Gebruik bij een nieuwe audio-edit
   een nieuw pad. Houd de eerder gepubliceerde codes en paden intact.
2. Controleer met `python3 -B -m unittest discover -s tests -v` en
   `node tests/test_film_personalization.cjs`. Werk de verwachte set
   publieke codes in de routetest bij als er een code bijkomt. Open
   lokaal de homepage via `python3 frontend/serve.py`, kies de nieuwe
   regeling en doorloop beide filmpaden. Controleer ook een bestaande
   regeling. Vergelijk het buildmanifest met de goedgekeurde bestanden.
3. Gebruik de [statische uitrolroute](lokale-sitebasis.md#statische-release-bouwen-en-uitrollen-vanaf-main).
   Publiceer de twee MP3's eerst en controleer hun publieke checksums en
   MIME-type. Publiceer daarna de bijgewerkte JSON. De homepage toont
   de nieuwe code zodra ze die configuratie inleest.
4. Open de live homepage en controleer of de nieuwe code beschikbaar is
   en beide filmpaden afspelen. Bij een fout zet je via de statische worker
   de vorige JSON met de vorige checksum terug. De oudere audiopaden
   blijven bruikbaar.

## Stand van proefregeling J

J bevat 37% dekking en 11 maanden uitloop. Op 28 november 2026 is de
Partnerpensioen-conceptvideo live geopend en is de audio afgespeeld in
Chromium. Het concept bevat geen tweede afspeelversie voor Uitdiensttreding.
J blijft een concept.
