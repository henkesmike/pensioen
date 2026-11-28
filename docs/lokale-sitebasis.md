# Lokale sitebasis

De map `releases/basis-2026-11-28/site/` bevat de publieke HTML van de
homepage, Partnerpensioen, Scheiden en de personageproef. Het manifest
legt per bestand de grootte en SHA-256 vast. Start vanuit de checkout met
Python 3 een lokale server.

```bash
python3 -m http.server 8000 --bind 127.0.0.1 --directory releases/basis-2026-11-28/site
```

| Pagina | Lokale route |
| --- | --- |
| Homepage | [/](http://127.0.0.1:8000/) |
| Partnerpensioen | [/partnerpensioen-demo.html](http://127.0.0.1:8000/partnerpensioen-demo.html) |
| Scheiden via de homepage | [/?onderwerp=scheiden](http://127.0.0.1:8000/?onderwerp=scheiden) |
| Scheiden rechtstreeks | [/scheiden-adam.html](http://127.0.0.1:8000/scheiden-adam.html) |

De statische bestanden zijn overgenomen uit de releasebundel. Voor
portretten en filmpersonalisatie gebruikt de homepage nog de bestaande
GitHub Raw-verwijzingen. De statische server verzorgt alleen de pagina’s.
Voor echte kandidaatgeneratie gebruikt de VPS private bronmedia, een
audiocache, serveropslag en de ElevenLabs-configuratie.

## API-contract voor regelingbeheer

De frontend verstuurt JSON met `percentage` (geheel getal, 1–100) en
`months` (geheel getal, 1–120) naar `POST /api/regelingen`. Bij aanvaarding
geeft de API HTTP 202 met `id`, `state: "building"` en de regelingcode
`code`. De frontend volgt de job via `GET /api/regelingen/jobs/<id>`.

- HTTP 200 geeft de status. Bij `preview-ready` bevat de respons ook
  `commit`, `sha256` en `preview_url`. Bij `failed` bevat die een
  leesbare fout in `error`.
- Een onbekende job geeft HTTP 404. Een aanvraag met ongeldige waarden
  geeft HTTP 400. De foutresponsen bevatten een JSON-veld `error`.

De regressietests starten tijdelijke lokale HTTP-servers, verifiëren
de releasebestanden via hun routes en sturen aanvragen naar de
werkelijke Python-API-handler. De kandidaatgeneratie wordt in de test
vervangen door een testresultaat. De tests gebruiken geen productiedata
of externe voice-overdienst.

```bash
python3 -B -m unittest discover -s tests -v
```

## Frontend met lokale filmconfiguratie

Start de bijgewerkte frontend vanuit dezelfde checkout.

```bash
python3 frontend/serve.py
```

De server stelt een tijdelijke webroot samen uit de bestaande releasebundel
en de bestanden in `frontend/`. De homepage haalt filmpersonalisatie op uit
`/config/films.json` en gebruikt de lokale portretten. Partnerpensioen gebruikt
daarnaast een apart sjabloon. Bij een laad- of validatiefout opent de
homepage de standaardfilm via de bestaande route. De releasebundel blijft
beschikbaar als bytegetrouw herstelpunt.

Test daarnaast de personalisatie en de terugvalroute met Node.js.

```bash
node tests/test_film_personalization.cjs
```

## Statische release bouwen en uitrollen vanaf main

Bouw vanuit een schone checkout van `main` met Python 3.11 of hoger. Leg
de broncommit vast bij de uitrol. Gebruik een nieuwe uitvoermap.

```bash
git rev-parse HEAD
python3 -B -m unittest discover -s tests -v
node tests/test_film_personalization.cjs
python3 frontend/serve.py --build /tmp/pensioen-release
python3 deploy/static_release.py verify /tmp/pensioen-release
```

De bundel bevat de vier beheerde statische pagina’s, het filmsjabloon,
de filmconfiguratie en de portretten. Voor beheer en kandidaatgeneratie
blijven de bestaande VPS-diensten en private gegevens nodig.

Voor de bestaande VPS-worker geldt deze volgorde:

1. Bewaar de actieve uitrolopdracht en de vorige inhoud van de bestanden
   die je gaat vervangen. Controleer dat de vorige versies op een
   bereikbare GitHub-commit staan voordat je publiceert.
2. Zet de te publiceren bestanden uit `/tmp/pensioen-release/site/` op
   dezelfde relatieve paden aan de root van een broncommit op
   `uitrol-productie`. Neem de `main`-broncommit op in het commitbericht.
3. Zet op die branch in een volgende commit `deploy/productie.json` met
   `commit` (de volledige SHA van de broncommit uit stap 2) en `files`
   (per te publiceren bestand uitsluitend `path` en `sha256`, overgenomen
   uit het bundelmanifest). Publiceer nieuwe afhankelijkheden eerst,
   verifieer ze via HTTPS en publiceer daarna de homepage in een volgende
   opdracht. De worker leest het manifest periodiek via GitHub Raw.
4. Controleer de publieke bundel na de uitrol. Bij een herstel gebruik je
   een nieuwe uitrolopdracht met de eerdere broncommit en checksums.

```bash
python3 deploy/static_release.py verify-http /tmp/pensioen-release https://pensioen.myaiprojects.nl
```

De productie-uitrol van deze frontend is vastgelegd in commit
[`bceaf07`](https://github.com/henkesmike/pensioen/commit/bceaf0747942c36ee7aa67b5e376a4fa13daa298).

## Regelingvarianten voor Partnerpensioen

Volg voor een goedgekeurd concept de [publicatieroute voor regelingen](regeling-publiceren.md).

`frontend/config/partnerpensioen.json` bevat de gepersonaliseerde varianten
onder `regelingen`. Voeg een variant toe met een unieke code in hoofdletters,
het dekkingspercentage en het aantal maanden tijdelijke dekking. Een variant
bevat twee afspeelversies, Partnerpensioen en `uitdienst`. Beide verwijzen naar
een MP3 onder `frontend/assets/partnerpensioen/` en bevatten een tijdlijn
met ondertitels en optionele titelkaarten en animatiewijzigingen. Gebruik
seconden voor start, einde en duur. De ondertitelregels staan op volgorde
zonder overlap. Stem de tijdlijn af op de bijbehorende opname.

De homepage leest de regelingkeuzes uit dezelfde configuratie. Bij een
laad- of validatiefout blijven de oorspronkelijke keuzes en de link naar de
standaardfilm beschikbaar. De zelfstandige demo en de beheerroute voor
kandidaatgeneratie gebruiken hun bestaande bestanden.

De VPS-worker verwerkt maximaal twintig bestanden per opdracht. Splits een
volledige uitrol zo nodig in batches en verifieer de nieuwe configuratie en
audio voordat je de bijbehorende homepage publiceert.

## Indeling van de homepage

De pagina-opmaak staat in `frontend/index.html` en de styling in
`frontend/css/home.css`. In `frontend/js/` start `home.js` de modules voor
onderwerpen, profielkeuze, filmweergave en regelingbeheer. `routes.js`
handelt de bestaande URL-parameters af voordat de pagina wordt getoond.
De releasebuilder neemt de CSS en JavaScript-modules op in dezelfde bundel.
Publiceer die bestanden vóór de homepage die ernaar verwijst.

Gebruik Node.js 22 of hoger voor de JavaScript-regressietest.

## Backend voor regelingbeheer

- `backend/admin_api.py` verwerkt HTTP-aanvragen en jobstatussen.
- `backend/candidates.py` coördineert de kandidaatgeneratie.
- `backend/storage.py` leest en schrijft regelingen, jobs en JSON-metadata.
- `backend/partnerpensioen/` bevat de generator, de scenario- en
  regelingconfiguratie en alle benodigde sjabloonbestanden.

Normale backendupdates lopen via de [automatische backenduitrol](backend-uitrol.md).

Voor een handmatige installatie of herstel gebruikt de beheerder een volledige,
vaste checkout van de gekozen commit, leesbaar voor de servicegebruiker.
Gebruik die checkout als `WorkingDirectory` van de bestaande
`pensioen-regelingen-api.service` en laat de service starten met
`/usr/bin/python3 -B -m backend.admin_api`. Zet
`PENSIOEN_BACKEND_COMMIT` op de volledige commit-SHA van die checkout
voor de herkomstregistratie van kandidaten. Het lokale script
`python3 deploy/admin_api.py` start dezelfde service vanuit een checkout.

De API blijft luisteren op loopback op poort 8765, tenzij
`PENSIOEN_ADMIN_PORT` is ingesteld. Behoud de bestaande omgevingsinstellingen,
Nginx-routes en opslag onder `PENSIOEN_BASE`. De bestaande privéreferentie,
audiocache, quota, aanvragen, jobs en kandidaten blijven op hun huidige paden.
De kandidaatgenerator gebruikt het bouwslot dat de bestaande VPS-worker kent.

De oude, afzonderlijk geïnstalleerde VPS-worker gebruikt zijn eigen
vastgepinde bronversie. Laat de bronopdrachten daarvan naar compatibele oude
commits verwijzen zolang die worker de vroegere `poc/v4`-paden verwacht.
De nieuwe API leest haar generator uit de vaste backendcheckout. De statische
uitrolroute wijzigt het serviceproces niet. Verifieer bij een toekomstige
backenduitrol het serviceproces en de statusroute, en bewaar de vorige
serviceconfiguratie voor herstel.

## Gedeelde filmtijdlijn

De gepersonaliseerde Partnerpensioen-speler en Scheiden gebruiken
`frontend/js/film-tijdlijn.js` om de audiopositie te volgen en een
ondertitel voor een tijdstip te kiezen. De films bepalen zelf hun
scènes, personages, titelkaarten en de omzetting van audiotijd naar
scènetijd. De oudere zelfstandige Partnerpensioen-demo blijft als
terugvalroute beschikbaar.

`node tests/test_film_tijdlijn.cjs` controleert met een klein extra
scenario afspelen, pauzeren, springen en lege ondertitelintervallen.
Publiceer de gedeelde module vóór de nieuwe versies van de filmpagina
en het filmsjabloon.
