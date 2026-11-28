# Mobiel Codex Cloud en autonome VPS-deployment

**Status:** de cloudomgeving voor `henkesmike/pensioen` is op 28 november 2026 ingericht en lokaal voor homepageontwikkeling gecontroleerd. De omgevingsconfiguratie is opgeslagen als concept, maar nog niet gepubliceerd. De teruggelezen instellingen tonen `start_skill: null` en `install_script: null`.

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

De configuratie is daadwerkelijk teruggelezen: naam `pensioen`, repository `henkesmike/pensioen`, branch `main`, mountpad `pensioen`, status opgeslagen concept en `requires_publish: true`. `start_skill` en `install_script` zijn `null`; er zijn geen runtimevereisten of secrets ingesteld. Dat past bij de geteste homepageworkflow, waarvoor Python 3 aanwezig is en geen installatie of build nodig is. Publiceren moet nog in de Codex-omgevingsinstellingen gebeuren. De chat kan die accountinstelling niet zelf publiceren.

## Beoogde route

1. **Omgeving publiceren.** Open het opgeslagen concept `pensioen` in de Codex-omgevingsinstellingen en kies **Publish/Publiceren**. Voeg voor de huidige homepageworkflow geen start- of installatiescript toe: beide velden zijn bewust leeg en er zijn geen installatie- of buildstappen nodig.
2. **Werk per opdracht.** Codex leest de projectinstructies en actuele `PROJECT_STATUS.md`, werkt op een branch en bewaart wijzigingen in GitHub. Een opdracht die alleen om onderzoek of advies vraagt, verandert niets aan de live site.
3. **Controleren vóór uitrol.** Codex voert de passende automatische controles uit. Als build, regressiecontrole of deploymentvoorbereiding faalt, stopt de uitrol en rapporteert Codex de blokkade. Browsercontrole is nog niet geautomatiseerd.
4. **Uitrollen via GitHub.** Een gewone commit op `main` start geen uitrol. Voor statische bestanden leest de VPS `deploy/productie.json` op `uitrol-productie` en controleert hij de bestandschecksums. Voor de beheer-API leest een aparte timer `deploy/backend.json` op `backend-productie`. De timer controleert het releasearchief, herstart de beheer-API en herstelt de vorige configuratie als de statuscontrole mislukt. [Backenduitrol](backend-uitrol.md)
5. **Controleren en herstellen.** Controleer na uitrol de HTTP-status, de checksum van de publieke bestanden en de relevante browserroute. Bewaar de vorige versie. Bij een fout maakt een nieuwe deployment de vorige werkende commit en bestanden opnieuw actief; wijzig de Git-geschiedenis niet.

## Autonomie en toegangsgrens

Het doel is dat een verzoek om een websitewijziging te bouwen en te publiceren zonder extra bevestigingsronde kan doorlopen tot en met de deploymentcontrole. Mislukte controles blokkeren publicatie. Verzoeken om alleen te analyseren, documenteren of een voorstel te maken publiceren niet automatisch.

Codex Cloud heeft hiervoor toegang nodig tot de GitHub-repository en schrijfrecht om een werkbranch en de uitrolinstructie aan te maken. Beperk die koppeling tot `henkesmike/pensioen`. Geef de Cloud-omgeving geen VPS-rootwachtwoord, privésleutel of Tailscale-identiteit. De server blijft zelf bestanden uit GitHub ophalen via de bestaande afgebakende worker; Tailscale blijft voor Mike's eigen beheer en herstel.

Een deployment vervangt de versie op de gewone site-URL; dat is de afgesproken test- en productieomgeving. Een mislukte of afgekeurde versie moet daarom terug te zetten zijn.

## Nog te doen

1. Publiceer het opgeslagen `pensioen`-concept in de Codex-omgevingsinstellingen.
2. Volg daarna stap 1 uit de [technische verbeterfase](../PROJECT_STATUS.md): inventariseer en beoordeel de code zonder broncode te wijzigen.
3. Controleer na de audit of alle bestanden waarnaar de homepage linkt in de gekozen branch aanwezig zijn.
4. Verifieer dat Codex een branch kan opslaan en dat de VPS-worker de uitrolinstructie verwerkt.
5. Test een deployment van een niet-indexbestand en herstel die deployment weer. De worker ondersteunt dit volgens de projectdocumentatie, maar deze route is nog niet end-to-end uitgevoerd.
6. Automatiseer de browser-smoketest en leg de uiteindelijke werkinstructie vast. Pas na die controles is de route klaar voor zelfstandig gebruik vanaf mobiel.
