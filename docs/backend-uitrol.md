# Backenduitrol via GitHub

Vraag in Codex bijvoorbeeld: **Rol de geteste Pensioen-backend uit en
controleer welke versie live draait.** Voor normale updates hoef je niets
in de VPS-terminal te doen. Op 28 november 2026 is de eerste automatische
uitrol bevestigd via de publieke statusroute. De uitrolopdracht verwees
naar backendcommit `98b0e4d`.
[Uitrolopdracht](https://github.com/henkesmike/pensioen/commit/885fdc5)

## Een update publiceren

De VPS-timer controleert `deploy/backend.json` op de aparte branch
`backend-productie`. Een gewone merge naar `main` start geen backenduitrol.
De branch is een productiebediening. Beperk schrijfrechten tot bevoegde
releasebeheerders. De nieuwe backendcode draait als de bestaande gebruiker
`pensioen-deploy` en heeft dezelfde toegang als de huidige beheer-API.

Een uitrolopdracht bevat alleen `commit` (de volledige SHA van een geteste
commit) en `sha256` (de SHA-256 van het archief gedownload via
`https://codeload.github.com/henkesmike/pensioen/tar.gz/<commit>`). De VPS
controleert de checksum en schrijft uitsluitend gewone bestanden uit
`backend/` naar een nieuwe releasemap. Daarna wijzigt hij de bestaande
override en herstart hij uitsluitend de regelingbeheer-API.

Bij een mislukte statuscontrole probeert de VPS de vorige override terug
te zetten en die opnieuw te controleren. Dezelfde mislukte opdracht wordt
overgeslagen. Inspecteer de serviceuitvoer met
`journalctl -u pensioen-backend-release.service`. Controleer na een
succesvolle uitrol ook de publieke jobstatusroute.

## Live versie controleren

```bash
curl -sS -i https://pensioen.myaiprojects.nl/api/regelingen/jobs/00000000000000000000000000000000
```

De controle gebruikt een onbekend job-ID. Verwacht HTTP 404, de melding
`Aanvraag niet gevonden.` en een `X-Pensioen-Backend-Commit`-header met
precies de commit uit de uitrolopdracht. Alleen de HTTP-status geeft geen
uitsluitsel over de actieve versie.

## Installeren op een vervangende VPS

De timer is op de huidige VPS al geïnstalleerd. Gebruik op een vervangende
VPS `deploy/install_backend_release.sh` en `deploy/backend_release.py`
vanaf dezelfde vastgezette GitHub-commit. Voer de installer eenmalig als root
uit nadat de bestaande systemd-service en de release-override zijn ingericht.
Zonder manifest doet de timer geen servicewijziging.

## Beheerlogin instellen vóór uitrol

De API leest `PENSIOEN_ADMIN_PASSWORD` uit de serviceomgeving. Gebruik een
nieuw, willekeurig beheerwachtwoord van minimaal 24 tekens. Bewaar het in
een afzonderlijk root-only systemd-omgevingsbestand op de VPS. Koppel dat
bestand via een eigen drop-in voor `pensioen-regelingen-api.service`, zodat
de release-worker de instelling tijdens volgende updates behoudt. Deel
het wachtwoord via de afgesproken wachtwoordbeheerder.

Rol daarna de backend en de bijbehorende `js/management.js` gecoördineerd
uit. De route `POST /api/regelingen?actie=login` gebruikt dezelfde Nginx-locatie
als `POST /api/regelingen`. Controleer dat de ingelogde beheerder een
aanvraag kan volgen en dat een aanvraag zonder sessie HTTP 401 geeft.
De sessie verloopt na twintig minuten of bij een backendherstart. De
publieke controle met een onbekend job-ID blijft HTTP 404 geven.
De bestaande conceptlinks blijven toegankelijk voor wie de link heeft.
