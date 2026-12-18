# Opstarten en simulatie

Voor ontwikkelaars die GramIQ op hun eigen computer laten draaien of het opstartscript, de mini-broker of
de simulator willen aanpassen. Je vindt hier wat `start.py` stap voor stap doet met al zijn opties, hoe de
ingebouwde MQTT-broker en de simulator werken, het MQTT-contract tussen weegschaal en backend, en wat je
doet als het opstarten mislukt.

`start.py`, `start.bat`, `start.sh` en `requirements.txt` staan in de **hoofdmap** van de repo. Andere paden
zonder map ervoor (`mqtt_broker.py`, `simulator/simulator.py`) zijn relatief tegenover
`real_data_prototype/GramIQ_RealData/`.

## Overzicht

```mermaid
flowchart LR
    ST["start.py"] -- start --> MB["mqtt_broker.py<br/>(of een draaiende broker)"]
    ST -- start --> BE["backend<br/>uvicorn main:app"]
    ST -- start --> SI["simulator/simulator.py"]
    SI -- "MQTT gramiq/weegschaal/NN" --> MB
    MB -- "MQTT gramiq/weegschaal/+" --> BE
    BE -- "http://127.0.0.1:8000" --> BR["browser"]
```

| Proces | Gestart als | Luistert op | Map (cwd) |
|---|---|---|---|
| Mini-broker | `python mqtt_broker.py --poort <mqtt-poort>` | `127.0.0.1` en `::1`, poort 1883 | `GramIQ_RealData/` |
| Backend | `python -m uvicorn main:app --host 127.0.0.1 --port <poort> --log-level warning --no-server-header` | `127.0.0.1`, poort 8000 (of de eerste vrije erna) | `GramIQ_RealData/backend/` |
| Simulator | `python simulator.py --stil --snelheid … --start … --dagen … --broker 127.0.0.1 --poort <mqtt-poort>` | (klant van de broker) | `GramIQ_RealData/simulator/` |

Alle drie draaien met de Python uit `.venv`.

## Snel starten

| Windows | macOS / Linux | Overal |
|---|---|---|
| dubbelklik op `start.bat` | `./start.sh` (of `sh start.sh`) | `python start.py` |

Stoppen: <kbd>Ctrl</kbd>+<kbd>C</kbd> of het venster sluiten.

## Wat `start.py` doet, stap voor stap

Het script toont vijf stappen (`[1/5]` tot `[5/5]`). Elke regel uitvoer van een kindproces krijgt een label
(`mqtt`, `backend`, `simulator`). Kleuren staan uit als `NO_COLOR` gezet is of als de uitvoer niet naar een
terminal gaat.

### Stap 1: Python-omgeving

| Wat | Hoe (`start.py` →) |
|---|---|
| Python-versie controleren | `controleer_python()`: minstens 3.10 (`MIN_PYTHON`), anders stopt het script |
| Eigen omgeving `.venv` in de hoofdmap | `maak_omgeving()`: bestaat `.venv` en start de Python erin (`python -c "import sys"`), dan wordt ze hergebruikt. Werkt ze niet meer (bv. andere Python), dan wordt ze verwijderd en opnieuw gemaakt met `python -m venv .venv`. Met `--opnieuw` wordt ze altijd eerst verwijderd |
| Pakketten installeren | `installeer_pakketten()`: de SHA-256 van `requirements.txt` (regeleindes genormaliseerd) staat na een geslaagde installatie in `.venv/.gramiq-pakketten`. Is die gelijk én lukt `import fastapi, uvicorn, paho.mqtt, pandas, numpy`, dan wordt niets geïnstalleerd. Anders: `pip install --upgrade pip` (stil) en `pip install -r requirements.txt` |

### Stap 2: dashboard en data

| Wat | Hoe |
|---|---|
| Dashboard actueel? | `zorg_voor_dashboard()` berekent een vingerafdruk (SHA-256) over `frontend/index.html`, `package.json`, `package-lock.json`, `vite.config.js` en alles in `frontend/src/`, en vergelijkt die met `frontend/dist/.bron-sha256`. Gelijk en `frontend/dist/index.html` bestaat: niets te doen |
| Opnieuw bouwen | Enkel als `npm` gevonden wordt: `npm install --no-audit --no-fund` (alleen als `frontend/node_modules` ontbreekt) en daarna `npm run build`. Lukt dat, dan wordt de nieuwe vingerafdruk weggeschreven. Met `--bouw` wordt altijd gebouwd |
| Geen Node.js | Bestaat `frontend/dist/index.html`, dan wordt die (oudere) versie gebruikt. Anders draait de backend zonder dashboard (enkel de API en `/docs`) |
| Data controleren | `controleer_data()`: `annex1.csv` tot `annex4.csv` moeten in `GramIQ_RealData/data/` of in `real_data_prototype/archive (1)/` staan; anders stopt het script |

Met `--installeer` stopt het script na deze stap.

### Stap 3: MQTT-broker

`start.py` probeert een TCP-verbinding met `127.0.0.1:<mqtt-poort>` (standaard 1883).

| Situatie | Wat er gebeurt |
|---|---|
| De poort is bezet | Die broker wordt gebruikt (bv. Mosquitto uit `docker-compose.yml`). Er wordt enkel gekeken of de poort open is, niet of het echt een MQTT-broker is. De backend krijgt dan **geen** `MQTT_GEBRUIKER`/`MQTT_WACHTWOORD` mee; de simulator krijgt die variabelen uit je eigen omgeving, als je ze gezet hebt |
| De poort is vrij | De mini-broker start met twee gebruikers: `backend` en `simulator`, elk met een nieuw willekeurig wachtwoord (`secrets.token_urlsafe(18)`) dat nergens op schijf komt. `start.py` wacht tot 15 s tot de poort open is |

### Stap 4: backend

1. Vrije poort zoeken: vanaf `--poort` (standaard 8000) telkens één hoger, tot `--poort` + 20. Is de gekozen
   poort niet de gevraagde, dan meldt het script `poort 8000 is bezet, ik gebruik 8001`.
2. Met `--schoon`: `data/gramiq.db`, `data/gramiq.db-wal` en `data/gramiq.db-shm` worden verwijderd. Bij de
   start maakt de backend een nieuwe database met de vier standaardproducten en -weegschalen
   (`backend/database.py` → `Database.vul_standaard()`), zonder metingen.
3. De backend starten (zie het overzicht hierboven).
4. Wachten tot `GET /api/sessie` antwoordt met 200 (die route werkt ook zonder login), elke 0,5 s, hoogstens
   240 s.

### Stap 5: simulator

Zonder `--geen-simulator` start de simulator met `--stil` en de waarden van `--snelheid`, `--start` en
`--dagen`. `--interval` en `--seed` van de simulator geeft `start.py` niet door: die blijven 10 s en 7, dus
dezelfde startdag geeft telkens hetzelfde verloop.

### Draaien en stoppen

- Daarna toont het script de adressen: dashboard en AI-lab, `/docs`, de 3D-demo (`docs/index.html` of de
  online versie) en, met `--login`, de gebruikersnaam. Zonder `--geen-browser` opent de browser het dashboard.
- Elke 0,5 s controleert `start.py` of de processen nog draaien:
  - de simulator stopt met exitcode 0: hij is klaar. Broker en backend blijven draaien;
  - een ander proces stopt (of de simulator met een andere exitcode): `<naam> is onverwacht gestopt (code N)`,
    alles wordt gestopt en het script eindigt met exitcode 1.
- <kbd>Ctrl</kbd>+<kbd>C</kbd>: de processen worden in omgekeerde volgorde beëindigd (simulator, backend,
  broker). Wie na 5 s nog draait, wordt hard gestopt.

## Alle opties van `start.py`

| Optie | Standaard | Uitleg |
|---|---|---|
| `--snelheid` | `60` | 1 seconde = zoveel seconden in de winkel (doorgegeven aan de simulator) |
| `--start` | `2023-06-01 08:30` | Starttijd van de simulator; data van 2020-07-01 tot 2023-06-30. Het voorbeeld in `start.py` noemt `2023-01-20 08:30` de drukste dag van de testperiode |
| `--dagen` | `7` | Hoeveel dagen de simulator afspeelt |
| `--poort` | `8000` | Poort van het dashboard en de API (eerste vrije poort tot +20) |
| `--mqtt-poort` | `1883` | Poort van de MQTT-broker |
| `--schoon` | uit | Begin met een lege database (zie stap 4) |
| `--geen-browser` | uit | De browser niet automatisch openen |
| `--geen-simulator` | uit | Enkel broker en backend |
| `--bouw` | uit | Het dashboard altijd opnieuw bouwen (Node.js nodig) |
| `--login GEBRUIKER:WACHTWOORD` | geen | Dashboard met aanmeldpagina, zoals in productie. Gesplitst op de eerste `:`; een lege gebruiker of een leeg wachtwoord stopt het script |
| `--beheercode` | geen | Beheerderscode voor het tabblad Beheer (header `X-GramIQ-Beheer`). Zonder code is beheer in demomodus open |
| `--opnieuw` | uit | `.venv` opnieuw aanmaken en alles opnieuw installeren |
| `--installeer` | uit | Enkel installeren (stap 1 en 2), niets starten |

Voorbeelden uit `start.py`:

```bash
python start.py --snelheid 180              # 1 seconde = 3 minuten in de winkel
python start.py --start "2023-01-20 08:30"  # de drukste dag van de testperiode
python start.py --schoon                    # met een lege database beginnen
python start.py --login winkel:Groenten-2026! --beheercode Beheer-GramIQ-77
```

Met `--login` staan ook `/docs` en alle routes onder `/api/` (behalve `/api/health`, `/api/sessie`,
`/api/login` en `/api/logout`) achter de login; na het aanmelden op het dashboard werkt `/docs` via de
sessiecookie. De lengte-eisen voor wachtwoorden gelden enkel in productiemodus (`backend/config.py` →
`laad()`). Meer over login en beheer: [BACKEND.md](BACKEND.md).

## Omgevingsvariabelen die `start.py` doorgeeft

Elk kindproces krijgt je volledige omgeving (`os.environ`) plus deze variabelen:

| Variabele | Broker | Backend | Simulator |
|---|---|---|---|
| `PYTHONUNBUFFERED=1`, `PYTHONIOENCODING=utf-8` | ✓ | ✓ | ✓ |
| `MQTT_HOST=127.0.0.1` | ✓ | ✓ | ✓ |
| `MQTT_POORT=<--mqtt-poort>` | ✓ | ✓ | ✓ |
| `MQTT_GEBRUIKERS=backend:<ww>,simulator:<ww>` | ✓ | | |
| `MQTT_GEBRUIKER` / `MQTT_WACHTWOORD` | | `backend` + zijn wachtwoord (enkel met de mini-broker) | `simulator` + zijn wachtwoord (enkel met de mini-broker) |
| `GRAMIQ_DASHBOARD_GEBRUIKER` / `GRAMIQ_DASHBOARD_WACHTWOORD` | | met `--login` | |
| `GRAMIQ_BEHEER_WACHTWOORD` | | met `--beheercode` | |

`start.py` zet `GRAMIQ_MODUS` niet: de backend draait dus in demomodus, tenzij je die variabele zelf in je
shell gezet hebt. Andere backendinstellingen (bv. `GRAMIQ_RATE_LIMIT`) geef je mee door ze vóór
`python start.py` in je shell te zetten; de lijst staat in [BACKEND.md](BACKEND.md). Let op: `--schoon` wist
altijd `data/gramiq.db`, ook als je `GRAMIQ_DB` gezet hebt, en `controleer_data()` kijkt niet in
`GRAMIQ_DATA`.

## `start.bat`, `start.sh` en `requirements.txt`

| Bestand | Wat het doet |
|---|---|
| `start.bat` | Zet de console op UTF-8 (`chcp 65001`), gaat naar de map van het script, zoekt `py` (dan `py -3`) en anders `python`, en roept `start.py` aan met alle argumenten (`%*`). Geen Python: melding en `pause`. Eindigt `start.py` met een fout, dan blijft het venster open (`pause`) |
| `start.sh` | Gaat naar de map van het script en start `start.py` met `python3`, of anders `python`, met alle argumenten. De versie controleert `start.py` zelf |
| `.gitattributes` | `*.bat` met Windows-regeleindes, `*.sh` met Unix-regeleindes; anders werken de scripts niet |
| `requirements.txt` | `numpy>=1.26,<3`, `pandas>=2.1,<4`, `fastapi>=0.110`, `uvicorn>=0.27`, `paho-mqtt>=1.6,<2` (versie 2 heeft een andere API). Geen scikit-learn: de backend gebruikt de draagbare modellen `ai/model_leeg.json` en `ai/model_bestelling.json`. Om te hertrainen: `pip install -r real_data_prototype/GramIQ_RealData/ai/requirements.txt` ([AI_MODELLEN.md](AI_MODELLEN.md)) |

`start.py` installeert geen testpakketten. Voor de tests: [TESTS_EN_CI.md](TESTS_EN_CI.md).

## De mini-broker: `mqtt_broker.py`

Een MQTT-broker in pure Python (asyncio, geen extra pakketten), zodat `python start.py` overal werkt zonder
Docker of Mosquitto. In productie is Mosquitto de broker ([DEPLOY_EN_ONDERHOUD.md](DEPLOY_EN_ONDERHOUD.md)).

```bash
python mqtt_broker.py                 # poort 1883
python mqtt_broker.py --poort 1884
MQTT_GEBRUIKERS="backend:ww1,simulator:ww2" python mqtt_broker.py
python mqtt_broker.py --cert deploy/certs/broker.crt --sleutel deploy/certs/broker.key
```

| Optie | Standaard | Uitleg |
|---|---|---|
| `--poort` | `1883` | TCP-poort |
| `--stil` | uit | Verbindingen niet loggen |
| `--gebruikers` | geen | Bestand met `naam:wachtwoord` per regel (lege regels en regels die met `#` beginnen tellen niet), naast `MQTT_GEBRUIKERS` |
| `--cert` | geen | Servercertificaat: zet TLS aan (minimaal TLS 1.2) |
| `--sleutel` | geen | Private sleutel bij `--cert` |

### Wat de broker kan

| Onderdeel | Gedrag |
|---|---|
| Protocol | MQTT 3.1 en 3.1.1 (protocolniveau 3 of 4); een ander niveau krijgt CONNACK 1 |
| Netwerk | Luistert enkel op `127.0.0.1` en `::1`: niet bereikbaar vanaf andere toestellen |
| Pakketten | CONNECT, PUBLISH, PUBREL, SUBSCRIBE, UNSUBSCRIBE, PINGREQ, DISCONNECT |
| QoS | PUBLISH met QoS 0, 1 en 2 wordt aanvaard (met PUBACK of PUBREC/PUBCOMP), maar altijd doorgestuurd als QoS 0; SUBACK kent QoS 0 toe |
| Wildcards | `+` en `#` in abonnementen (`past()`); topics die met `$` beginnen passen niet op een filter zonder `$` |
| Retained berichten | Bewaard in het geheugen (een leeg retained bericht wist het); nieuwe abonnees krijgen ze meteen |
| Keepalive | Geen pakket binnen 1,5 × de keepalive van de klant: verbinding dicht. De CONNECT moet binnen 10 s komen |
| Zelfde client-id | De oude verbinding wordt gesloten |

### Login en rechten (`mag_publiceren()`, `mag_abonneren()`)

Gebruikers komen uit `MQTT_GEBRUIKERS` (`naam:ww,naam:ww`) en/of het bestand van `--gebruikers`
(`lees_gebruikers()`). Zijn er geen gebruikers, dan is alles anoniem toegelaten ("ZONDER login", enkel voor
de demo op één computer). Met gebruikers geldt:

| Gebruiker | Publiceren | Abonneren |
|---|---|---|
| `backend` | niets | enkel `gramiq/weegschaal/+` of `gramiq/weegschaal/#` |
| `simulator` | `gramiq/weegschaal/<1 tot 3 cijfers>` | niets |
| `weegschaal-NN` | enkel `gramiq/weegschaal/NN` (exact dezelfde tekst als na `weegschaal-`) | niets |
| andere | niets | niets |

- Foute gebruikersnaam of wachtwoord: CONNACK 4. Het wachtwoord wordt altijd vergeleken (`hmac.compare_digest`),
  ook bij een onbekende gebruiker.
- Een niet-toegelaten publish wordt genegeerd en gelogd; een niet-toegelaten subscribe krijgt `0x80`.

### Limieten

| Limiet | Waarde | Gevolg |
|---|---|---|
| `MAX_PAKKET` | 64 KB (65.536 bytes resterende lengte) | Verbinding dicht |
| `MAX_KLANTEN` | 200 gelijktijdige klanten | CONNACK 3 |

### Tegenover Mosquitto

| | Mini-broker | Mosquitto (`deploy/mosquitto/`) |
|---|---|---|
| Bereikbaar | enkel deze computer | netwerk, poort 8883 |
| Wachtwoorden | platte tekst in de omgeving of een bestand | gehasht (`mosquitto_passwd`) |
| Rechten | vast in de code | ACL-bestand (zelfde regels, zonder gebruiker `simulator`) |
| QoS naar abonnees | altijd 0 | volgens MQTT |
| Last will | wordt overgeslagen | ondersteund |
| Opslag | niets; retained berichten weg na een herstart | `persistence true` |

Echte weegschalen op het winkelnetwerk kunnen dus niet met de mini-broker verbinden, ook niet met
`start.py --geen-simulator`: daarvoor heb je een broker nodig die op het netwerk luistert, zoals Mosquitto.

## De simulator: `simulator/simulator.py`

Speelt echte verkopen af als metingen van vier weegschalen en publiceert die over MQTT.

```bash
cd real_data_prototype/GramIQ_RealData/simulator
python simulator.py                                  # een week vanaf 2023-06-01 08:30, x60
python simulator.py --start "2023-03-11 08:30" --dagen 3
python simulator.py --geen-mqtt                      # enkel printen, zonder broker
```

| Optie | Standaard | Uitleg |
|---|---|---|
| `--broker` | `MQTT_HOST`, anders `localhost` | Adres van de broker |
| `--poort` | `1883` | Poort van de broker (leest `MQTT_POORT` niet) |
| `--snelheid` | `60` | Versnelling: 60 = 1 echte seconde is 1 gesimuleerde minuut |
| `--interval` | `10` | Meetinterval per weegschaal, in gesimuleerde seconden |
| `--start` | `2023-06-01 08:30` | Starttijd (`datetime.fromisoformat`) |
| `--dagen` | `7` | Hoeveel dagen afspelen |
| `--seed` | `7` | Startwaarde van de toevalsgenerator |
| `--geen-mqtt` | uit | Niet publiceren, enkel printen |
| `--stil` | uit | Niet elke meting printen (de samenvatting per bak en een regel per dag blijven) |
| `--tls` | aan als `MQTT_TLS` gelijk is aan `1` | Versleuteld verbinden, met het CA-certificaat uit `MQTT_CA`. De poort verandert niet mee: geef zelf `--poort 8883` |

Login: is `MQTT_GEBRUIKER` gezet, dan logt de simulator in met `MQTT_GEBRUIKER` en `MQTT_WACHTWOORD`. De
simulator controleert niet of de login lukt; bij een foute login meldt de broker `login geweigerd`.

### Van verkoop naar meting

Alles hieronder gebeurt vooraf, in het geheugen, voor de hele periode. Details van het weegschaalmodel:
[AI_MODELLEN.md](AI_MODELLEN.md).

| Stap | Functie | Wat |
|---|---|---|
| 1 | `ai/echte_data.py` → `verkopen_per_bak()` | Verkopen (geen retours) van de vier producten in `PRODUCTEN`, in gram, met het echte tijdstip, van middernacht van de startdag tot het einde + 1 uur. Geen verkopen: `Geen verkopen in die periode. Kies een start tussen 2020-07-01 en 2023-06-30.` |
| 2 | `ai/weegschaal_model.py` → `kassa_naar_klanten()` | Elke verkoop wordt een klant die 2 tot 15 min vóór het afrekenen aan de bak staat (vóór 9u: om 9u, plus 0 tot 2 min) en stuk per stuk neemt, samen exact het gekochte gewicht |
| 3 | `simuleer_bak()` | Wat er fysiek op de bak gebeurt: grijpen, terugleggen, leunen, ochtendvulling (8u30 tot 8u45) en bijvullen door personeel wanneer de bak onder 12 tot 30% van de capaciteit zakt |
| 4 | `meet_tijdstippen()` | Elke `--interval` seconden tussen 8u00 en 22u30, vanaf `--start`; elke weegschaal krijgt een eigen willekeurige verschuiving (0 tot `--interval` s) |
| 5 | `meet()` | Wat de load cell meet: tijdelijke extra krachten, temperatuurdrift (4 g), sensorruis (standaardafwijking 1,5 g), afgerond op 1 g en niet lager dan −3 g; 1% van de metingen valt weg |

### Tijdsversnelling

De metingen van de vier bakken worden op tijd gesorteerd. Tussen twee berichten wacht de simulator
`verschil / --snelheid` echte seconden. Is het verschil groter dan 1.800 s (de nacht), dan wacht hij niet.
Bij `--snelheid 60` en `--interval 10` stuurt elke weegschaal dus 6 berichten per echte seconde, en duurt
één dag (8u00 tot 22u30) ongeveer 14,5 minuten. Aan het einde: `Simulatie klaar.` en exitcode 0.

## Ontwikkelbroker met Docker: `docker-compose.yml` en `mosquitto.conf`

Voor wie liever Mosquitto gebruikt tijdens het ontwikkelen:

```bash
cd real_data_prototype/GramIQ_RealData
docker compose up -d          # of het oudere: docker-compose up -d
```

| Bestand | Inhoud |
|---|---|
| `docker-compose.yml` | Eén dienst `mqtt`: `eclipse-mosquitto:latest`, poort `1883:1883`, `mosquitto.conf` als configuratie. De regel `version: '3.8'` wordt door Docker Compose v2 genegeerd (met een waarschuwing) |
| `mosquitto.conf` | `listener 1883` en `allow_anonymous true`: zonder login en zonder TLS, bereikbaar via poort 1883 van je computer |

Daarna ziet `start.py` dat poort 1883 bezet is en gebruikt het die broker; de backend verbindt dan zonder login.

## Het MQTT-contract

Dit is wat de backend aanvaardt (`backend/validatie.py` → `valideer()`). De simulator houdt zich eraan;
een echte weegschaal moet dat ook ([firmware-contract](../productie/TECHNISCH.md#firmware-contract-weegschaal--backend)).

| | |
|---|---|
| Topic | `gramiq/weegschaal/NN`, met NN 1 tot 3 cijfers. De backend abonneert zich op `gramiq/weegschaal/+` |
| Bericht | UTF-8 JSON-object, hoogstens 2.048 bytes |
| `bak_id` | Tekst of geheel getal van 1 tot 3 cijfers. Wordt aangevuld tot 2 cijfers (`7` → `07`) en moet gelijk zijn aan het nummer in het topic |
| `gewicht_gram` | Een getal (geen tekst, geen `true`/`false`), eindig, tussen −1.000 en 100.000 (`GRAMIQ_MAX_GEWICHT_GRAM`). De backend trekt de tarra van de weegschaal af |
| `timestamp` | Exact `JJJJ-MM-DD UU:MM:SS`. Met tijdcontrole (`GRAMIQ_TIJDCONTROLE`, standaard uit in demo, aan in productie): hoogstens 5 min in de toekomst en hoogstens 1 dag oud volgens de klok van de server |
| Andere velden | Worden genegeerd. De simulator stuurt ook `product`, `capaciteit_gram` en `stuk_gewicht_gram` mee |
| QoS | De simulator publiceert met QoS 0, de backend abonneert met QoS 0 |
| Frequentie | De simulator stuurt elke `--interval` (10) gesimuleerde seconden per weegschaal; het firmware-contract vraagt elke 10 s. De backend filtert met een mediaan over de laatste 7 metingen (`ai/features.py` → `MEDIAAN_VENSTER`) en voorspelt hoogstens één keer per minuut per bak |

Voorbeeld van de simulator:

```json
{"bak_id": "01", "product": "Broccoli", "gewicht_gram": 11572.0, "capaciteit_gram": 15000.0,
 "stuk_gewicht_gram": 400.0, "timestamp": "2023-06-01 10:53:54"}
```

Een geweigerd bericht wordt geteld met een vaste reden, zichtbaar in `GET /api/aiops` →
`datakwaliteit.geweigerd_per_reden`:

| Reden | Wanneer |
|---|---|
| `te_groot` | Meer dan 2.048 bytes |
| `geen_json` | Geen geldige UTF-8 JSON |
| `geen_object` | JSON, maar geen object |
| `bak_id_ongeldig` | Ontbreekt, `true`/`false`, of niet 1 tot 3 cijfers |
| `topic_ongeldig` | Topic begint niet met `gramiq/weegschaal/` |
| `topic_bak_verschilt` | Nummer in het topic is niet gelijk aan `bak_id` |
| `gewicht_geen_getal`, `gewicht_niet_eindig`, `gewicht_buiten_bereik` | Probleem met `gewicht_gram` (`NaN` en `Infinity` vallen onder niet eindig) |
| `tijdstip_ongeldig`, `tijdstip_toekomst`, `tijdstip_te_oud` | Probleem met `timestamp` |
| `tijdstip_achteruit` | Enkel in productie: meer dan 60 s ouder dan het vorige bericht van die bak (`backend/main.py` → `verwerk()`). In demo begint de bak dan opnieuw (bv. na een herstart van de simulator) |
| `interne_fout` | Onverwachte fout bij het verwerken; de backend draait door |

Een weegschaal met een onbekend nummer wordt automatisch geregistreerd, zonder product
(`Database.registreer_onbekende_weegschaal()`).

## Problemen bij het opstarten

Foutmeldingen van `start.py` (het script stopt met exitcode 1):

| Melding | Oorzaak en oplossing |
|---|---|
| `Python 3.10 of nieuwer is nodig, dit is …` | Nieuwere Python installeren via python.org |
| `Kon geen Python-omgeving (.venv) aanmaken.` | Op Ubuntu/Debian: `sudo apt install python3-venv` |
| `Het installeren van de pakketten is mislukt` | Internetverbinding nakijken, dan `python start.py --opnieuw` |
| `Deze databestanden ontbreken: …` | De Kaggle-dataset (`annex1.csv` tot `annex4.csv`) in `GramIQ_RealData/data/` zetten |
| `--login verwacht GEBRUIKER:WACHTWOORD` | Schrijf `--login naam:wachtwoord` |
| `De MQTT-broker start niet.` | De laatste regels van de broker staan eronder. Kies een andere poort met `--mqtt-poort` |
| `De backend is gestopt tijdens het opstarten` | Lees de regels met `backend |` erboven. Bv. `GRAMIQ_MODUS=productie` in je shell (de backend weigert dan te starten zonder login en TLS) of een ongeldige instelling |
| `De backend start niet binnen 4 minuten.` | De backend antwoordde niet binnen 240 s op `/api/sessie` |
| `simulator is onverwacht gestopt (code 1).` | Bv. een `--start` die geen geldige datum is, een periode zonder verkopen, of een broker die niet bereikbaar is. Alles wordt gestopt |

Waarschuwingen (het script gaat door):

| Melding | Betekenis |
|---|---|
| `de code van het dashboard is aangepast, maar Node.js is niet gevonden` | De meegeleverde versie in `frontend/dist` wordt gebruikt |
| `geen dashboard gevonden en geen Node.js om het te bouwen` | Enkel de API werkt (`/docs`); installeer Node.js |
| `npm install mislukt` / `npm run build mislukt` | De meegeleverde versie wordt gebruikt |
| `poort 8000 is bezet, ik gebruik 8001` | Gebruik het adres dat het script toont |

Andere situaties:

| Wat je ziet | Wat er speelt |
|---|---|
| Backendlog `MQTT-broker weigert de verbinding (code 5: login fout)` of `code 4` | Er draait al een broker op de MQTT-poort die een login vraagt; met een externe broker geeft `start.py` de backend geen login mee. Gebruik `--mqtt-poort` met een vrije poort, dan start de mini-broker |
| Dashboard blijft op *Wachten op metingen* | De simulator heeft enkele seconden nodig om de periode voor te bereiden; daarna verschijnen regels met `simulator |` |
| `permission denied: ./start.sh` | `sh start.sh` of eenmalig `chmod +x start.sh` |
| Windows: *Python is niet gevonden* (uit `start.bat`) | Python installeren en *Add python.exe to PATH* aanvinken |
