# Mobiel Codex Cloud en autonome VPS-deployment

**Status:** de cloudomgeving voor `henkesmike/pensioen` is op 28 november 2026 ingericht en lokaal voor homepageontwikkeling gecontroleerd. Het concept met `start_skill` is nog niet bevestigd als opgeslagen en gepubliceerd in de omgevingsinstellingen.

## Doel

Mike kan vanaf desktop, web of telefoon een ontwikkelopdracht geven. Codex werkt in de GitHub-repository, voert de projectcontroles uit en kan een expliciet gevraagde uitrol naar de bestaande VPS afronden. Er is geen Mac nodig die aan moet blijven en geen handmatige Terminal-stap voor een normale deployment.

Gebruik ChatGPT Work voor plannen en inhoudelijke beoordeling. Gebruik Codex Cloud voor wijzigingen aan code. OpenAI beschrijft dat een eenmaal op desktop of web aangemaakte en gepubliceerde Codex Cloud-omgeving daarna voor taken op mobiel kan worden geselecteerd. Elke Codex Cloud-taak krijgt een geïsoleerde werkruimte; bewaar resultaten daarom altijd in Git.

- [Codex Cloud gebruiken](https://help.openai.com/en/articles/20001545-using-codex-cloud)
- [ChatGPT Work en Codex](https://help.openai.com/en/articles/20001275-chatgpt-work-and-codex)

## Cloudomgeving: uitgevoerde lokale controles

Volgens de aangeleverde resultaatbeschrijving:

- Python 3 volstaat; er is geen pakketinstallatie of build nodig.
- Een lokale server gaf exact de `index.html` uit de checkout terug.
- Een Node.js-controle bevestigde dat de homepage drie kolommen, drie actieve links en tien uitgeschakelde knoppen opbouwt.
- Python- en Bash-bestanden kwamen door de syntaxiscontrole; bronbestanden bleven ongewijzigd.
- Chromium kon door een sandboxconfiguratiefout niet starten. De browserweergave is dus niet visueel gecontroleerd.
- De Partnerpensioen-demo-links geven lokaal HTTP 404 omdat het doelbestand ontbreekt in `main`. Controleer die bestanden tijdens de broncode-audit.

De `start_skill` staat volgens de gebruiker in een concept. Het concept moet nog in de omgevingsinstellingen worden nagekeken, opgeslagen en de cloudomgeving gepubliceerd. De huidige chat heeft geen accountgebonden bediening voor die instellingen; deze status is daarom niet door Codex zelf geverifieerd.

## Beoogde route

1. **Omgeving opslaan en publiceren.** Controleer de bestaande `start_skill` in Codex Cloud-instellingen, sla het concept op en publiceer de omgeving.
2. **Werk per opdracht.** Codex leest de projectinstructies en actuele `PROJECT_STATUS.md`, werkt op een branch en bewaart wijzigingen in GitHub. Een opdracht die alleen om onderzoek of advies vraagt, verandert niets aan de live site.
3. **Controleren vóór uitrol.** Codex voert de passende automatische controles uit. Als build, regressiecontrole of deploymentvoorbereiding faalt, stopt de uitrol en rapporteert Codex de blokkade. Browsercontrole is nog niet geautomatiseerd.
4. **Uitrollen via de bestaande VPS-worker.** Een gewone commit op `main` start geen deployment. Codex moet de uitrolinstructie op de afgesproken branch `uitrol-productie` plaatsen. De VPS leest `deploy/productie.json` periodiek, haalt de aangewezen commit en bestanden op, vergelijkt de verwachte SHA-256-checksums en publiceert alleen toegestane statische bestanden. De worker voert geen aangeleverde shellopdrachten uit en heeft geen rootrechten.
5. **Controleren en herstellen.** Controleer na uitrol de HTTP-status, de checksum van de publieke bestanden en de relevante browserroute. Bewaar de vorige versie. Bij een fout maakt een nieuwe deployment de vorige werkende commit en bestanden opnieuw actief; wijzig de Git-geschiedenis niet.

## Autonomie en toegangsgrens

Het doel is dat een verzoek om een websitewijziging te bouwen en te publiceren zonder extra bevestigingsronde kan doorlopen tot en met de deploymentcontrole. Mislukte controles blokkeren publicatie. Verzoeken om alleen te analyseren, documenteren of een voorstel te maken publiceren niet automatisch.

Codex Cloud heeft hiervoor toegang nodig tot de GitHub-repository en schrijfrecht om een werkbranch en de uitrolinstructie aan te maken. Beperk die koppeling tot `henkesmike/pensioen`. Geef de Cloud-omgeving geen VPS-rootwachtwoord, privésleutel of Tailscale-identiteit. De server blijft zelf bestanden uit GitHub ophalen via de bestaande afgebakende worker; Tailscale blijft voor Mike's eigen beheer en herstel.

Een deployment vervangt de versie op de gewone site-URL; dat is de afgesproken test- en productieomgeving. Een mislukte of afgekeurde versie moet daarom terug te zetten zijn.

## Nog te doen

1. Controleer, bewaar en publiceer de `start_skill`-omgeving.
2. Volg daarna stap 1 uit de [technische verbeterfase](../PROJECT_STATUS.md): inventariseer en beoordeel de code zonder broncode te wijzigen.
3. Controleer na de audit of alle bestanden waarnaar de homepage linkt in de gekozen branch aanwezig zijn.
4. Verifieer dat Codex een branch kan opslaan en dat de VPS-worker de uitrolinstructie verwerkt.
5. Test een deployment van een niet-indexbestand en herstel die deployment weer. De worker ondersteunt dit volgens de projectdocumentatie, maar deze route is nog niet end-to-end uitgevoerd.
6. Automatiseer de browser-smoketest en leg de uiteindelijke werkinstructie vast. Pas na die controles is de route klaar voor zelfstandig gebruik vanaf mobiel.
