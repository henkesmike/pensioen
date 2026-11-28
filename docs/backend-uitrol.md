# Backenduitrol via GitHub

De VPS-timer controleert `deploy/backend.json` op de aparte branch
`backend-productie`. Een gewone merge naar `main` start geen backenduitrol.
De branch is een productiebediening. Beperk schrijfrechten tot bevoegde
releasebeheerders. De nieuwe backendcode draait als de bestaande gebruiker
`pensioen-deploy` en heeft dezelfde toegang als de huidige beheer-API.

Installeer `deploy/install_backend_release.sh` en `deploy/backend_release.py`
vanaf dezelfde vastgezette GitHub-commit. Voer de installer eenmalig als root
op de VPS uit. De installer verwacht de bestaande systemd-service en de
override die tijdens de eerste backenduitrol is gemaakt. Zonder manifest
doet de timer geen servicewijziging.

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
