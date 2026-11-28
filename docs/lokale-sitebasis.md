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
