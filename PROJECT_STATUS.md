# Pensioen Ontdekt — projectstatus

Bijgewerkt op 28 november 2026.

## Doel

### Missie

Pensioen Ontdekt helpt deelnemers begrijpen wat hun pensioenregeling betekent bij gebeurtenissen zoals uitdiensttreding, arbeidsongeschiktheid, overlijden en scheiden. De website geeft interactieve uitleg die aansluit bij de regeling en persoonlijke situatie. Filmpjes, fragmenten en voice-overs zijn herbruikbaar.

### Visie

AI maakt het mogelijk om pensioencommunicatie op maat te maken binnen één omgeving. De uitleg sluit aan bij de persoonlijke situatie, de taal en de specifieke pensioenregeling van de deelnemer.

### Technisch einddoel

Het einddoel is dat een beheerder beoordeelde regelingparameters kan uploaden. De website toont daarna de toepasselijke uitleg zonder codewijziging voor ondersteunde scenario’s. De [technische uitwerking](docs/technisch-ontwerp.md#van-pensioenreglement-naar-website) beschrijft de beoogde keten.

## Huidige stand

- **Reproduceerbare site.** Vanuit `main` kunnen we de statische site lokaal draaien, testen en als bundel bouwen. De homepage heeft aparte modules voor profielkeuze, filmweergave en beheer. De backend kent aparte modules voor API, kandidaatgeneratie en opslag. [Lokale sitebasis](docs/lokale-sitebasis.md)
- **Uitrol.** Statische bestanden gaan via `uitrol-productie`. De live proef met HTML, SVG en mp3 is geslaagd en de tijdelijke bestanden zijn verwijderd. De beheerbackend heeft een eigen automatische VPS-uitrol via `backend-productie`. Voor normale updates is geen handmatige VPS-sessie nodig. De publieke statusroute toont de actieve backendcommit. [Backenduitrol](docs/backend-uitrol.md)
- **Live filmmodules.** De publieke Partnerpensioen-speler leest regelingvarianten, audioverwijzingen en tijdcodes uit gevalideerde JSON. Partnerpensioen en Scheiden delen de code voor audiotiming en ondertitels. Audio, wisselen naar Uitdiensttreding en ondertitels bij vooruit- en terugspoelen zijn live gecontroleerd. [Filmtijdlijn](docs/lokale-sitebasis.md#gedeelde-filmtijdlijn)
- **Regelingbeheer.** De gebruiker heeft bevestigd dat de nieuwe beheerlogin live opent. De API vereist een geldige sessie voor een nieuwe aanvraag of de status van een bestaande job. De live API gaf HTTP 401 zonder sessie. De volledige conceptgeneratie is vóór de inlogwijziging live getest. Na correctie van de toegangsrechten speelde concept J met 37% dekking en 11 maanden uitloop in Chromium af.
- **Concepten en publicatie.** F en J blijven concept. J heeft nog een afzonderlijke opname en tijdlijn voor Uitdiensttreding nodig. Beide filmpaden worden vóór publicatie beoordeeld. Bestaande conceptlinks zijn toegankelijk voor wie de link heeft. [Publicatie-instructies](docs/regeling-publiceren.md)

- De personageproef v1 blijft ongewijzigd en niet goedgekeurd. Mike meldde dat in v2 de neutrale mond niet zichtbaar was en dat de hele figuur verdween bij die stand. V3 scheidt huidpatch, mondlijn en basisfiguur; de oogmaskers zijn iets verkleind. De afzonderlijke lagen en ongewijzigde bronfiguren zijn statisch gecontroleerd. De oude lokale browsercontrole is niet uitgevoerd omdat file:// werd geblokkeerd; volgens de nieuwe afspraak moet V3 voor de eerstvolgende beoordeling op de server worden gedeployed. V3 is daarom nog onbeoordeeld en niet gepubliceerd: [preview v3](https://chatgpt.com/library?file_id=libfile_61fa1a81445081919a0b577c611a330a&account_id=personal). De technische bevinding en controle-uitkomst staan in [Werkwijze voor nieuwe geanimeerde personages](docs/werkwijze-nieuw-personage.md#follow-up-correctie-naar-personageproef-v3--27-november-2026).

- De [homepage](https://pensioen.myaiprojects.nl/) en de [Partnerpensioen-demo](https://pensioen.myaiprojects.nl/partnerpensioen-demo.html) staan live. Mike heeft de POC goedgekeurd. De demo heeft herstelde figuurselectie, stille titelkaarten en een losse afspeelroute voor Uitdiensttreding. De rest van de bestaande voice-over blijft hoorbaar.
- [Scheiden v9](https://pensioen.myaiprojects.nl/?onderwerp=scheiden) staat live via **Uit elkaar gaan**. De publieke versie gebruikt de door Mike goedgekeurde ElevenLabs-opname met Adam. De animatie staat op [scheiden-adam.html](https://pensioen.myaiprojects.nl/scheiden-adam.html). De blokken schuiven uit elkaar bij de zin over de uitbetaling. De goedgekeurde versie is gepubliceerd vanuit commit `176e17456656d0c042f6c3a71a28a477bca3dbc2`.
- De voice-overworker is op de VPS geïnstalleerd. De voice-over en homepagekoppeling zijn gepubliceerd en gecontroleerd.

- De homepage met **Mijn instellingen** staat live. Eén uitklapbaar blok **Mijn instellingen** bevat de drie kolommen. Tot **Bewaren** blijven de filmpjes vergrendeld en wisselen de portretten rechtsboven. Na **Bewaren** klapt het blok dicht, worden de filmpjes vrijgegeven en blijven de gekozen portretten staan.

## Hervatting van ontwikkeling

De code-audit, opsplitsing van frontend en backend, reproduceerbare uitrol
en gedeelde filmtijdlijn zijn uitgevoerd. Nieuwe inhoudelijke ontwikkeling
kan op 29 november 2026 worden hervat. Gebruik het volgende scenario om
te bepalen welke animaties, personage-instellingen en parameters in de
praktijk verder gedeeld kunnen worden.

## Open werk

### Afspraak voor de volgende filmpjes

Voorlopig bouwen we ieder onderwerp als een zelfstandig filmpje. Het hergebruik van losse inhoudelijke filmfragmenten als aparte filmpjes of onderdelen van andere filmpjes staat op pauze. Algemene animatiefuncties, personages, instellingen en passende losse assets kunnen wel opnieuw worden gebruikt.

### Voorgestelde volgorde

1. **Uit dienst gaan als zelfstandig filmpje.** Maak het onderwerp bereikbaar vanaf de homepage, geef de bewaarde regeling en gekozen personages door en deploy eerst een testversie naar de gewone site-URL.
2. **Inhoud en regelingsverschillen valideren.** Controleer het scenario op relevante uitzonderingen per regeling en pas tekst, animatie en voice-over aan voordat het filmpje wordt gepubliceerd.
3. **Persoonlijke relevantie bepalen.** Werk uit hoe partner, kinderen en afstand tot de pensioenleeftijd invloed hebben op welke onderwerpen worden aangeboden. Houd **Zeg ik liever niet** als geldige keuze.
4. **Een volgend onderwerp volledig uitwerken.** Kies na de uitdienstproef één onderwerp, bijvoorbeeld partner- en wezenpensioen, arbeidsongeschiktheid of scheiden, en maak daarvoor een zelfstandig filmpje.
5. **Selectie en regelinggegevens stapsgewijs parametriseren.** Leg vast welke onderwerpen per regeling en persoonlijke situatie beschikbaar zijn. Begin met versieerbare configuratie en automatische validatie; bouw pas verder uit als de eerste filmpjes die structuur nodig hebben.

## Documentatie

- [Werkwijze voor nieuwe geanimeerde personages](docs/werkwijze-nieuw-personage.md) is verplicht vóór iedere nieuwe personagegeneratie. Lees dit bestand en laad de daarin aangewezen goedgekeurde beeldreferenties; maak eerst één proef en test de echte animaties vóór verdere generatie of publicatie.
- [Ontwikkelworkflow](docs/ontwikkelworkflow-filmpjes.md) voor bouwen, servertesten, voice-over, uitrol en herstel.
- [Technisch ontwerp](docs/technisch-ontwerp.md) voor configuratie, animaties, personages en de beoogde verwerking van reglementen.
- [Voorgaande projectstatus en proefhistorie](https://github.com/henkesmike/pensioen/blob/575d5fce80724e7f8fcbf36b3253b0c3901fd54a/PROJECT_STATUS.md) voor eerdere besluiten, proefbestanden en publicatiechecksums.

- [Lokale sitebasis en API-contract](docs/lokale-sitebasis.md)
- [Automatische backenduitrol](docs/backend-uitrol.md)
- [Publicatie van goedgekeurde regelingen](docs/regeling-publiceren.md)
