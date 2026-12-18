# Architectuur

Voor ontwikkelaars die willen weten wat er precies draait als GramIQ aan staat: welke processen en threads,
welke poorten en MQTT-topics, hoe één meting en één dashboardverzoek door de code reizen, welke modules elkaar
importeren, welke bestanden gelezen en geschreven worden, en waarom het zo gebouwd is. Het grote plaatje staat
in [hoofdstuk 3 van de projectdocumentatie](GramIQ_Projectdocumentatie.md#3-architectuur); dit document gaat
een niveau dieper. Paden zonder map ervoor zijn relatief tegenover `real_data_prototype/GramIQ_RealData/`.

## Processen

Zo ziet de demo eruit na `python start.py` (de pijlen volgen de gegevens):

```mermaid
flowchart LR
    ST["start.py<br/>(hoofdproces)"] -. start .-> BR
    ST -. start .-> BE
    ST -. start .-> SIM
    SIM["simulator.py"] -- "MQTT :1883<br/>gramiq/weegschaal/01..04" --> BR["mqtt_broker.py<br/>127.0.0.1 en ::1"]
    BR -- "MQTT :1883<br/>abonnement gramiq/weegschaal/+" --> BE["backend<br/>uvicorn main:app :8000"]
    BE -- "HTTP :8000<br/>/ en /api/*" --> BRW["Browser<br/>dashboard (frontend/dist)"]
```

| Proces | Commando (zoals `start.py` het start) | Werkmap | Rol |
|---|---|---|---|
| `start.py` | `python start.py` | hoofdmap van de repo | Installeert, start de drie kindprocessen, toont hun uitvoer met een label (`mqtt`, `backend`, `simulator`) en controleert elke 0,5 s of ze nog leven. Stopt een proces onverwacht, dan stopt alles. Bij <kbd>Ctrl</kbd>+<kbd>C</kbd>: `terminate()` in omgekeerde volgorde, na 5 s `kill()` |
| MQTT-broker | `python mqtt_broker.py --poort 1883` | `GramIQ_RealData/` | Enkel als er nog niets op de MQTT-poort luistert; anders gebruikt `start.py` de draaiende broker (bv. Mosquitto via `docker-compose up -d`) |
| Backend | `python -m uvicorn main:app --host 127.0.0.1 --port 8000 --log-level warning --no-server-header` | `backend/` | FastAPI: MQTT-client, verwerking, AI, SQLite, API en het gebouwde dashboard |
| Simulator | `python simulator.py --stil --snelheid 60 --start "2023-06-01 08:30" --dagen 7 --broker 127.0.0.1 --poort 1883` | `simulator/` | Speelt echte verkopen af als metingen van vier weegschalen (overgeslagen met `--geen-simulator`) |
| Dashboard | geen eigen proces: de browser laadt `frontend/dist/` van de backend | – | Of tijdens het ontwikkelen `npm run dev` in `frontend/`: Vite op poort 3000, `/api` gaat via een proxy naar `http://127.0.0.1:8000` (`frontend/vite.config.js`) |
| 3D-demo | geen proces: `docs/index.html` | – | Staat los van de backend: de pagina doet geen enkele API-aanroep |

`start.py` wacht tot `GET /api/sessie` antwoordt (hoogstens 240 s) voor het de simulator start. De waarden in de
tabel zijn de standaarden; `--snelheid`, `--start`, `--dagen`, `--poort` en `--mqtt-poort` veranderen ze.
Alle opties staan in [OPSTARTEN_EN_SIMULATIE.md](OPSTARTEN_EN_SIMULATIE.md).

### Threads in de backend

| Thread | Naam (`threading`) | Gestart in | Wat |
|---|---|---|---|
| Hoofdthread | `MainThread` | uvicorn | Event loop: ontvangt HTTP en voert `BeveiligingsMiddleware` uit (async) |
| Threadpool | – | FastAPI | Alle API-routes in `main.py` zijn gewone `def`-functies; FastAPI voert die uit in een threadpool, niet in de event loop |
| MQTT-thread | `Thread-1 (start_mqtt)` | `main.py` bij het importeren | `start_mqtt()` → `loop_forever()` van paho; de callbacks `on_connect()`, `on_disconnect()` en `on_message()` → `verwerk_bericht()` draaien hier |
| AI-Ops-thread | `Thread-2 (aiops_lus)` | `main.py` bij het importeren | `aiops_lus()`: elke 60 s `MONITOR.rapport()`, zodat een alarm ook komt als niemand het dashboard bekijkt |
| Schrijfthread | `db-schrijver` | `Database.__init__()` | `Database._schrijf_lus()`: schrijft de wachtrij gebundeld weg |
| Kortlevend | – | `verwerk()` | `evalueer_bestelling(datum)` wanneer de eerste meting van een nieuwe dag binnenkomt |
| Kortlevend | – | `AiMonitor._meld_overgang()` | `_stuur_webhook()` bij een overgang naar *alarm*, als `GRAMIQ_ALARM_WEBHOOK` ingesteld is |

Met `GRAMIQ_GEEN_MQTT=1` (zo draaien de tests) worden de MQTT- en de AI-Ops-thread niet gestart en telt
`/api/health` MQTT als in orde. De threadnamen hierboven zijn gecontroleerd met `threading.enumerate()` na
`import main`.

**Gedeelde toestand.** `main.lock` beschermt `config`, `historiek`, `laatste_metingen` en
`laatste_voorspel_minuut`. `verwerk()` houdt die lock vast voor het hele bericht, voorspelling inbegrepen;
API-routes nemen hem enkel kort om te lezen. `AiMonitor`, `Sessies` en `RateLimiter` hebben elk een eigen lock,
de wachtrij van `Database` is een thread-veilige `queue.Queue`.

**De andere processen.** De mini-broker draait in één thread met één asyncio-lus (één coroutine
`Broker.behandel()` per verbonden klant). De simulator publiceert vanuit zijn hoofdthread; paho stuurt de
pakketten via zijn eigen netwerkthread (`loop_start()`). `start.py` heeft per kindproces één leesthread
(`Proces._lees()`).

### Opstartvolgorde van de backend

Alles gebeurt bij het importeren van `main.py` (dus wanneer uvicorn `main:app` laadt), in deze volgorde:

1. `config.laad()` en `config.stel_logging_in()`; in productie stopt de backend hier als een instelling onveilig is.
2. AI 1 laden: `laad_pakket("model_leeg", AI_MAP)` en `ai/model_rapport.json`.
3. Het vraagprofiel: `features.laad_vraagprofiel()` → `data/vraagprofiel.json`.
4. AI 2 laden: `laad_pakket("model_bestelling", AI_MAP)`, `ai/bestel_rapport.json` en
   `bestelmodel.bouw_features()` (dagcijfers van alle producten, uit de kassadata). Mislukt dit, dan is `BESTEL`
   `None` en werkt de rest gewoon verder.
5. `Database()` (schema en schrijfthread), `vul_standaard()` bij een lege database, `vul_kassa_codes()`.
6. `AiMonitor(...)` met de testcijfers uit beide rapporten als referentie.
7. `herstel_uit_database()` onder `lock` (zie [Na een herstart](#na-een-herstart)).
8. De MQTT-thread en de AI-Ops-thread starten.
9. De routes, en als laatste de mount van `frontend/dist` op `/` (enkel als `frontend/dist/index.html` bestaat;
   anders geeft `GET /` de status als JSON).

## Poorten

| Poort | Wie luistert | Ingesteld met | Waar |
|---|---|---|---|
| 1883 | MQTT zonder TLS: `mqtt_broker.py` (enkel `127.0.0.1` en `::1`) of Mosquitto uit `docker-compose.yml` | `start.py --mqtt-poort`, `mqtt_broker.py --poort`, `MQTT_POORT` (backend), `simulator.py --poort` | demo |
| 8883 | MQTT over TLS: Mosquitto (`deploy/mosquitto/mosquitto.conf`) | standaard van `MQTT_POORT` in de backend als `MQTT_TLS` aan staat | productie |
| 8000 | HTTP: uvicorn met de backend | `start.py --poort`; is 8000 bezet, dan zoekt `start.py` een vrije poort, tot 20 hoger | demo; in productie enkel op het interne Docker-netwerk |
| 3000 | Vite-ontwikkelserver (`npm run dev`) | `frontend/vite.config.js` | ontwikkelen |
| 443, 80 | Caddy (HTTPS; 80 enkel om door te sturen) | `deploy/docker-compose.prod.yml` | productie |

## MQTT-topics

Er is één soort topic: `gramiq/weegschaal/<nr>`, met `<nr>` 1 tot 3 cijfers. De backend publiceert zelf niets.

| Wie | Gebruiker | Publiceert | Abonneert op |
|---|---|---|---|
| Simulator | `simulator` | `gramiq/weegschaal/01` tot `04` (QoS 0, geen retain) | – |
| Echte weegschaal (productie) | `weegschaal-NN` | enkel `gramiq/weegschaal/NN` | – |
| `tests/belastingstest.py` | `--mqtt-gebruiker` | `gramiq/weegschaal/101` en hoger (QoS 1) | – |
| Backend | `backend` | – | `gramiq/weegschaal/+`, opnieuw na elke (her)verbinding (`on_connect()`) |

Een bericht van de simulator bevat `bak_id`, `product`, `gewicht_gram`, `capaciteit_gram`, `stuk_gewicht_gram`
en `timestamp`. De backend gebruikt enkel `bak_id`, `gewicht_gram` en `timestamp`; de rest negeert
`validatie.valideer()`.

**Rechten.** In de mini-broker beslissen `mqtt_broker.mag_publiceren()` en `mag_abonneren()`; in productie
doet `deploy/mosquitto/acl` hetzelfde (gemaakt door `deploy/maak_mqtt_gebruikers.sh`).

| Gebruiker | Mag publiceren op | Mag abonneren op |
|---|---|---|
| `backend` | niets | `gramiq/weegschaal/+` (de mini-broker aanvaardt ook `gramiq/weegschaal/#`) |
| `simulator` (enkel mini-broker) | elk `gramiq/weegschaal/<nr>` | niets |
| `weegschaal-NN` | enkel `gramiq/weegschaal/NN` | niets |
| zonder `MQTT_GEBRUIKERS` (mini-broker anoniem) | alles | alles |

Een publish zonder rechten negeert de mini-broker (met een logregel); een abonnement zonder rechten krijgt
code `0x80`. De mini-broker stuurt alles door met QoS 0.

`start.py` maakt bij elke start twee willekeurige wachtwoorden (`secrets.token_urlsafe(18)`) en geeft ze via
omgevingsvariabelen mee: `MQTT_GEBRUIKERS="backend:…,simulator:…"` aan de broker, `MQTT_GEBRUIKER`/
`MQTT_WACHTWOORD` aan backend en simulator. Draait er al een broker op de poort, dan krijgt de backend géén
`MQTT_GEBRUIKER`/`MQTT_WACHTWOORD` mee (ook niet uit je eigen omgeving: `start.py` haalt ze weg) en krijgt
de simulator je eigen omgeving.

## De reis van één meting

Het overzicht in gewone taal staat in [3.3 van de projectdocumentatie](GramIQ_Projectdocumentatie.md#33-de-reis-van-één-meting).
Hier dezelfde reis met de echte functies en threads:

```mermaid
sequenceDiagram
    autonumber
    participant S as simulator.py
    participant B as mqtt_broker.py
    participant M as MQTT-thread (main.py)
    participant V as validatie.py
    participant H as BakHistoriek
    participant AI as DraagbaarHGB
    participant O as AiMonitor
    participant Q as Database (wachtrij)
    participant W as db-schrijver
    S->>B: PUBLISH gramiq/weegschaal/01 (JSON)
    B->>B: mag_publiceren() en past()
    B->>M: PUBLISH QoS 0 (abonnement gramiq/weegschaal/+)
    M->>M: on_message() → verwerk_bericht()
    M->>V: valideer(topic, payload, grenzen uit INST)
    alt ongeldig
        V-->>M: OngeldigBericht(reden)
        M->>O: bericht_geweigerd(reden, topic)
        O->>Q: bewaar_geweigerd()
    else geldig
        V-->>M: Meting
        M->>M: verwerk() onder lock: config, tarra
        M->>H: voeg_toe(t, ruw − tarra)
        M->>O: bericht_ontvangen(bak)
        M->>Q: bewaar_meting()
        opt eerste bericht van een nieuwe minuut
            M->>H: features()
            M->>AI: voorspel() → predict() en pas_marges_toe()
            M->>Q: bewaar_voorspelling()
            M->>O: voorspelling()
        end
        M->>M: bepaal_status() → laatste_metingen[bak]
        M->>O: meting(bak, t, pct_vol, laatste_bijvulling_t)
    end
    W->>Q: _schrijf_lus() bundelt tot 5000 items of 1 s
    W->>W: _schrijf() in één transactie, commit
```

| Stap | Thread | Code | Wat er gebeurt |
|---|---|---|---|
| 1 | simulator | `simulator/simulator.py` → `main()` | `client.publish(topic, json.dumps(payload))`; elke weegschaal meet om de 10 s simulatietijd, elk op een eigen moment |
| 2 | broker | `mqtt_broker.py` → `Broker.lus()`, `mag_publiceren()`, `Broker.verdeel()`, `past()` | Rechten nakijken, doorsturen naar elke klant met een passend abonnement |
| 3 | MQTT | `backend/main.py` → `on_message()` | `MQTT_STATUS["berichten"] += 1`, dan `verwerk_bericht()` |
| 4 | MQTT | `main.py` → `verwerk_bericht()` → `validatie.py` → `valideer()` | Invoercontrole met de grenzen uit `INST`; de serverklok enkel als `GRAMIQ_TIJDCONTROLE` aan staat. Een fout bericht gaat naar `AiMonitor.bericht_geweigerd()`; `verwerk_bericht()` gooit nooit een fout |
| 5 | MQTT | `main.py` → `verwerk()` | Onder `lock`. Onbekende weegschaal: `herlaad_config()`, `db.registreer_onbekende_weegschaal()`, stop. Geen product of niet actief: stop. Tijd meer dan 60 s achteruit: in productie `OngeldigBericht("tijdstip_achteruit")`, in de demo een nieuwe `BakHistoriek` |
| 6 | MQTT | `ai/features.py` → `BakHistoriek.voeg_toe()` | Tarra eraf, mediaan over de laatste 7 metingen, afname per minuut (dalingen van minstens 50 g), bijvulling |
| 7 | MQTT | `main.py` → `dashboard_info()`, `db.bewaar_meting()` | Gegevens voor het dashboard; de meting gaat in de wachtrij |
| 8 | MQTT | `main.py` → `verwerk()` | Is de datum later dan `huidige_dag`, dan start een thread met `evalueer_bestelling()` voor de vorige dag |
| 9 | MQTT | `BakHistoriek.features()`, `voorspel()`, `tel_open_minuten_op()`, `db.bewaar_voorspelling()`, `AiMonitor.voorspelling()` | Eén keer per (gesimuleerde) minuut per bak, zodra `features()` iets teruggeeft (minstens 10 afgesloten minuten van die dag). Zonder model of zonder `ai_code`: de simpele berekening |
| 10 | MQTT | `bepaal_status()`, `AiMonitor.meting()` | Status, `laatste_metingen[bak] = info`, AI-Ops kijkt of de bak leeg raakte of bijgevuld werd |
| 11 | db-schrijver | `database.py` → `Database._schrijf_lus()`, `_schrijf()` | Bundelt wat in de wachtrij staat (tot 5000 items of `flush_interval` = 1 s) en schrijft het in één transactie |
| 12 | threadpool | `main.py` → `get_bakken()` | Het dashboard leest de toestand uit het geheugen, dus nog vóór de meting op schijf staat |

Alle tijd in deze keten komt uit de `timestamp` van de berichten (de *simulatietijd*), niet uit de klok van de
server. Ook "vandaag" voor het bestelvoorstel is de datum van de laatste meting. De serverklok telt enkel voor
de tijdcontrole, de minuut in `geweigerde_berichten`, stille weegschalen in AI-Ops, sessies en de rate limit.

## De reis van een dashboardverzoek

```mermaid
sequenceDiagram
    autonumber
    participant BR as Browser (App.jsx)
    participant MW as BeveiligingsMiddleware
    participant R as Route in main.py
    participant G as Geheugen
    participant DB as SQLite
    BR->>MW: GET / en /assets/*
    MW->>R: StaticFiles frontend/dist (zonder login)
    BR->>MW: GET /api/sessie
    MW->>R: get_sessie() (zonder login)
    R-->>BR: login_vereist, aangemeld
    BR->>MW: POST /api/login (JSON)
    Note over MW: zelfde herkomst, JSON, hoogstens 8 KB
    MW->>R: login()
    R->>G: controleer_aanmelding() en SESSIES.nieuw()
    R-->>BR: Set-Cookie gramiq_sessie (HttpOnly, SameSite=Strict)
    loop elke seconde
        BR->>MW: GET /api/bakken met cookie
        Note over MW: rate limit per IP en is_aangemeld()
        MW->>R: get_bakken()
        R->>G: laatste_metingen onder lock
        R-->>BR: JSON en beveiligingsheaders
        BR->>MW: GET /api/historiek/01
        MW->>R: get_historiek()
        R->>DB: historiek_per_minuut()
    end
```

1. **De pagina.** `GET /` en de bestanden van `frontend/dist/` komen zonder login: ze bevatten geen gegevens.
2. **Sessie.** `App()` in `frontend/src/App.jsx` vraagt `GET /api/sessie`. Is er een login nodig en ben je niet
   aangemeld, dan toont het `Login.jsx`.
3. **Aanmelden.** `Login.jsx` → `schrijf()` (`frontend/src/schrijf.js`) stuurt `POST /api/login` als JSON.
   `BeveiligingsMiddleware` kijkt voor elk schrijfverzoek of het van het dashboard zelf komt
   (`_zelfde_herkomst()`: `Sec-Fetch-Site` en `Origin` tegenover `Host`), of het JSON is (anders 415) en
   hoogstens 8 KB (anders 413). `login()` → `controleer_aanmelding()` vergelijkt in constante tijd en remt na 10
   fouten per minuut per IP; daarna maakt `SESSIES.nieuw()` een token. Enkel de SHA-256 ervan blijft in het
   geheugen van de backend.
4. **Elk volgend verzoek.** De middleware telt per IP (`RateLimiter`, venster van 60 s, `GRAMIQ_RATE_LIMIT`),
   en voor `/api/*` (behalve `/api/health`, `/api/sessie`, `/api/login`, `/api/logout`) en de docs kijkt
   `is_aangemeld()` naar de sessiecookie of een HTTP Basic-login. Op elk antwoord komen de
   beveiligingsheaders, op `/api/*` ook `Cache-Control: no-store`.
5. **Verlopen.** Geeft `/api/status` 401 (na 12 uur of na een herstart van de backend), dan gaat het dashboard
   terug naar de aanmeldpagina.

**Lagen.** `BeveiligingsMiddleware` is de buitenste laag. Enkel als `GRAMIQ_CORS_ORIGINS` gezet is, komt er een
`CORSMiddleware` binnenin (enkel `GET`, header `Authorization`). Een CORS-preflight (`OPTIONS`) gaat dus eerst
door de beveiligingslaag en krijgt met login aan 401, omdat een preflight geen login meestuurt (nagegaan met de
`TestClient`).

**Hoe vaak het dashboard vraagt** (`Dashboard()` in `App.jsx`; dat blijft lopen, ook op de tabbladen AI-lab en Beheer):

| Route | Interval | Leest uit |
|---|---|---|
| `GET /api/bakken` | 1 s | geheugen: `laatste_metingen` |
| `GET /api/historiek/{bak}` (geselecteerde bak, standaard 4 uur) | 1 s | geheugen (tijd van de laatste meting) + SQLite: `historiek_per_minuut()` |
| `GET /api/status` | 2 s | geheugen: `laatste_metingen`, `MQTT_STATUS`, `INST`, modellen |
| `GET /api/bestelling` | 5 s | geheugen (`config`, `laatste_metingen`, `BESTEL`), kassadata via `echte_data.transacties()` (in het geheugen na de eerste keer), SQLite: `bestellingen_van()` |
| `GET /api/aiops` | 10 s | SQLite (drie samenvattingen) + tellers van `AiMonitor` |
| `GET /api/model` | één keer | geheugen: `RAPPORT` |

Het AI-lab (`AiLab.jsx`) vraagt `/api/lab/leeg` pas als de invoer 160 ms stilstaat en breekt een oudere vraag af;
`/api/lab/*` rekent volledig in het geheugen. Het tabblad Beheer (`Beheer.jsx`) leest `/api/weegschalen`,
`/api/producten` en `/api/wijzigingen?limiet=20` uit SQLite. Alle routes staan in [API.md](API.md).

## Twee manieren van schrijven naar de database

| Pad | Wat | Hoe |
|---|---|---|
| Via de wachtrij en `db-schrijver` | metingen, voorspellingen, `ai_evaluaties`, `bestel_evaluaties`, `geweigerde_berichten` | `bewaar_*()` zet een item in de wachtrij; `_schrijf_lus()` bundelt en schrijft (hoogstens ~1 s later). Bij afsluiten (`sluit()`) wordt de wachtrij eerst leeggeschreven, hoogstens 10 s |
| Rechtstreeks, met een korte verbinding (`Database.verbinding()`) | schema, `vul_standaard()`, nieuwe weegschaal, bevestigde bestelling, beheer (weegschalen, producten, `wijzigingen`) en alle leesopdrachten | Meteen gecommit |

Het schema en de tabellen staan in [DATABASE.md](DATABASE.md).

## Wat staat waar: geheugen of database

| In het geheugen van de backend (weg na een herstart) | In SQLite |
|---|---|
| `config` (kopie van weegschalen + producten, `herlaad_config()`) | weegschalen, producten |
| `historiek` (`BakHistoriek` per bak), `laatste_metingen`, `laatste_voorspel_minuut`, `huidige_dag` | metingen, voorspellingen |
| `MODEL`, `RAPPORT`, `PROFIELEN`, `BESTEL` (modellen, dagcijfers, cache) | – |
| `SESSIES`, de rate limiters voor verzoeken, foute logins en foute beheerderscodes | – |
| tellers van `AiMonitor` (ontvangen, geweigerd, drift, open voorspellingen, stille weegschalen) | `ai_evaluaties`, `bestel_evaluaties`, `geweigerde_berichten`, `bestellingen`, `wijzigingen` |

### Na een herstart

`herstel_uit_database()` laadt per actieve, gekoppelde weegschaal alle metingen van de dag van de laatste meting
(`db.laatste_dag_metingen()`), speelt ze opnieuw door `BakHistoriek.voeg_toe()` en zet de laatste voorspelling
terug als die van dezelfde minuut is als de laatste meting. Sessies staan enkel in het geheugen: een herstart
meldt iedereen af (`beveiliging.Sessies`). De tellers van AI-Ops beginnen opnieuw bij nul.

## Afhankelijkheden tussen modules

```mermaid
flowchart LR
    subgraph backend["backend/"]
        main --> validatie
        main --> config
        main --> beveiliging
        main --> database
        main --> aiops
    end
    subgraph ai["ai/"]
        features --> weegschaal_model
        bestelmodel --> echte_data
        bestelmodel --> weegschaal_model
        draagbaar_model
    end
    main --> draagbaar_model
    main --> features
    main --> weegschaal_model
    main --> bestelmodel
    main --> echte_data
    aiops --> features
    sim["simulator/simulator.py"] --> echte_data
    sim --> weegschaal_model
    ops["ops/onderhoud.py"] --> database
    replay["tests/replay.py"] --> echte_data
    replay --> weegschaal_model
```

| Module | Importeert uit de eigen code | Hoe het pad gevonden wordt |
|---|---|---|
| `backend/main.py` | `validatie`, `config` (als `instellingen`), `beveiliging`, `database`, `aiops`; uit `ai/`: `draagbaar_model`, `features`, `weegschaal_model`, `bestelmodel`, `echte_data` | uvicorn draait in `backend/`; `main.py` zet `../ai` vooraan in `sys.path` |
| `backend/aiops.py` | `features` (`open_minuten_tussen`) | via het pad dat `main.py` zette |
| `backend/database.py`, `config.py`, `beveiliging.py`, `validatie.py` | niets (enkel de standaardbibliotheek) | – |
| `ai/features.py` | `weegschaal_model` | zelfde map |
| `ai/bestelmodel.py` | `echte_data`, `weegschaal_model`; `draagbaar_model` en scikit-learn enkel bij het trainen | zet zijn eigen map in `sys.path` |
| `ai/draagbaar_model.py` | niets; `joblib` en scikit-learn enkel om te exporteren of als terugval | – |
| `ai/genereer_dataset.py`, `train_model.py`, `vergelijk_sim_echt.py`, `visualiseer.py` | trainscripts, zie [AI_MODELLEN.md](AI_MODELLEN.md) | zetten hun eigen map in `sys.path` |
| `simulator/simulator.py` | `echte_data`, `weegschaal_model` (uit `ai/`) | zet `../ai` in `sys.path` |
| `ops/onderhoud.py` | `database` (uit `backend/`); leest `ai/model_rapport.json` en `ai/bestel_rapport.json` als bestand | zet `../backend` in `sys.path` |
| `mqtt_broker.py`, `start.py` | niets uit de eigen code | – |
| `tests/` | zie [TESTS_EN_CI.md](TESTS_EN_CI.md#conftestpy) | `conftest.py` zet `backend/`, `ai/`, `ops/`, `tests/` en de hoofdmap in `sys.path` |

Niets in `ai/` importeert iets uit `backend/`. De backend importeert `config` als `instellingen`, omdat
`config` in `main.py` de naam is van de weegschaalconfiguratie (`config = {}`).

Externe pakketten van de backend: FastAPI (met Starlette en Pydantic), uvicorn, paho-mqtt (versie 1.x), numpy
en pandas (`requirements.txt` in de hoofdmap). scikit-learn is enkel nodig om te trainen.

## Bestanden die tijdens het draaien gelezen en geschreven worden

| Bestand | Wie | Lezen/schrijven | Wanneer | In te stellen met |
|---|---|---|---|---|
| `ai/model_leeg.json`, `ai/model_bestelling.json` | backend | lezen | bij het opstarten (`laad_pakket()`) | – (map `ai/` naast `backend/`) |
| `ai/model_leeg.joblib`, `ai/model_bestelling.joblib` | backend | lezen (vingerafdruk) | `laad_pakket()` vergelijkt de SHA-256 van de `.joblib` met `bron_sha256` in de JSON. Verschillen ze, dan laadt het de `.joblib` (heeft `joblib` en scikit-learn nodig) en schrijft het een nieuwe `.json` | – |
| `ai/model_rapport.json`, `ai/bestel_rapport.json` | backend, `ops/onderhoud.py rapport` | lezen | opstarten, weekrapport | – |
| `data/vraagprofiel.json` | backend | lezen | opstarten (`laad_vraagprofiel()`); ontbreekt het, dan blijven de profielfeatures leeg | – |
| `annex1.csv` … `annex4.csv` | backend, simulator, `tests/replay.py`, trainscripts | lezen | backend: bij het opstarten (`bestelmodel.bouw_features()`) en voor `/api/bestelling`, `evalueer_bestelling()` en het AI-lab; simulator: bij de start | `GRAMIQ_DATA`; gezocht in die map, dan `data/`, dan `real_data_prototype/archive (1)/` (`echte_data._pad()`) |
| `frontend/dist/` | backend | lezen | geserveerd op `/` als `index.html` bestaat bij het opstarten | – |
| `data/gramiq.db` (+ `-wal`, `-shm`) | backend, `ops/onderhoud.py` | lezen en schrijven | altijd; `start.py --schoon` verwijdert de drie bestanden vóór de start | `GRAMIQ_DB` |
| `data/logs/gramiq.log` (+ `.1` … `.10`) | backend | schrijven | roterend, 5 MB per bestand, 10 oude bestanden | `GRAMIQ_LOG_MAP`, niveau `GRAMIQ_LOG_NIVEAU` |
| `data/backups/gramiq-JJJJMMDD-UUMMSS.db` | `ops/onderhoud.py backup` | schrijven | op afroep of gepland; enkel de laatste 14 blijven (`--bewaar`) | `GRAMIQ_BACKUP_MAP` of `--map` |
| `data/gramiq.db.voor-herstel` | `ops/onderhoud.py herstel` | schrijven | kopie van de huidige database vóór het terugzetten | `GRAMIQ_DB` |
| CA-certificaat | backend, simulator | lezen | bij TLS | `MQTT_CA` |
| certificaat, sleutel, gebruikersbestand | `mqtt_broker.py` | lezen | bij de start | `--cert`, `--sleutel`, `--gebruikers` (naast `MQTT_GEBRUIKERS`) |
| `.venv/.gramiq-pakketten`, `frontend/dist/.bron-sha256` | `start.py` | lezen en schrijven | vingerafdrukken: zijn de pakketten al geïnstalleerd, is het dashboard nog actueel? | – |

## Omgevingsvariabelen: wie leest wat

De betekenis en de grenzen van elke backendinstelling staan in [BACKEND.md](BACKEND.md); hier staat wie welke
variabele leest.

| Variabele | Gelezen door | Standaard |
|---|---|---|
| `GRAMIQ_MODUS`, `GRAMIQ_DASHBOARD_GEBRUIKER`, `GRAMIQ_DASHBOARD_WACHTWOORD`, `GRAMIQ_BEHEER_WACHTWOORD`, `GRAMIQ_CORS_ORIGINS`, `GRAMIQ_DOCS`, `GRAMIQ_RATE_LIMIT`, `GRAMIQ_TIJDCONTROLE`, `GRAMIQ_MAX_GEWICHT_GRAM`, `GRAMIQ_ALARM_WEBHOOK`, `GRAMIQ_LOG_MAP` | backend (`config.laad()`) | zie [BACKEND.md](BACKEND.md) |
| `GRAMIQ_LOG_NIVEAU` | backend (`config.stel_logging_in()`) | `INFO` |
| `GRAMIQ_BEWAAR_DAGEN` | `ops/onderhoud.py opruimen` (standaard van `--dagen`); de backend leest het ook in `Instellingen.bewaar_dagen`, maar gebruikt het niet | 400 |
| `GRAMIQ_DB` | backend en `ops/onderhoud.py` (`database.standaard_pad()`) | `data/gramiq.db` |
| `GRAMIQ_DATA` | alles wat `ai/echte_data.py` gebruikt | niet gezet |
| `GRAMIQ_BACKUP_MAP` | `ops/onderhoud.py backup` | `data/backups` |
| `GRAMIQ_GEEN_MQTT` | backend (`main.py`) | niet gezet; `1` = geen MQTT- en AI-Ops-thread |
| `MQTT_HOST` | backend; simulator (standaard van `--broker`) | `localhost` |
| `MQTT_POORT` | backend (de simulator gebruikt `--poort`) | 1883, of 8883 als `MQTT_TLS` aan staat |
| `MQTT_GEBRUIKER`, `MQTT_WACHTWOORD` | backend, simulator | niet gezet |
| `MQTT_TLS` | backend (`1`, `true`, `ja`, `yes`, `aan`, `on`), simulator (enkel `1`) | uit in demo, aan in productie (backend) |
| `MQTT_CA` | backend, simulator | de CA's van het systeem |
| `MQTT_GEBRUIKERS` | `mqtt_broker.py` | niet gezet = anoniem |
| `NO_COLOR` | `start.py` | kleuren aan in een terminal |
| `VITE_API_URL` | het dashboard, bij `npm run dev` of `npm run build` | leeg = hetzelfde adres |

`start.py` zet voor zijn kindprocessen `PYTHONUNBUFFERED=1`, `PYTHONIOENCODING=utf-8`, `MQTT_HOST=127.0.0.1` en
`MQTT_POORT`, plus de MQTT-logins hierboven; met `--login` ook `GRAMIQ_DASHBOARD_GEBRUIKER`/`_WACHTWOORD`
en met `--beheercode` `GRAMIQ_BEHEER_WACHTWOORD` voor de backend.

## Demo- en productiemodus

`GRAMIQ_MODUS` kiest de modus (`config.laad()`); `start.py` zet hem niet, dus de demo is de standaard.

| | Demo (standaard) | Productie (`GRAMIQ_MODUS=productie`) |
|---|---|---|
| Opstarten | `python start.py` of handmatig | `deploy/docker-compose.prod.yml` (zie [DEPLOY_EN_ONDERHOUD.md](DEPLOY_EN_ONDERHOUD.md)) |
| Onveilige instelling (`Instellingen.problemen()`) | enkel een logregel `(demo) niet geschikt voor productie: …` | de backend weigert te starten (`OngeldigeInstelling`) |
| MQTT | mini-broker op 1883, login met willekeurige wachtwoorden van `start.py` | Mosquitto op 8883 met TLS 1.2, login en ACL; login en TLS verplicht voor de backend |
| Dashboardlogin | enkel als beide `GRAMIQ_DASHBOARD_*` gezet zijn (`start.py --login`) | verplicht, wachtwoord minstens 12 tekens |
| `/docs`, `/redoc`, `/openapi.json` | aan | uit (404) |
| Tijdcontrole van metingen | uit (de simulator speelt 2023 af) | aan: hoogstens 5 min in de toekomst en 1 dag oud |
| Bericht meer dan 60 s ouder dan het vorige van die bak | de historiek van die bak begint opnieuw (simulator herstart) | geweigerd: `tijdstip_achteruit` |
| Beheerroutes zonder `GRAMIQ_BEHEER_WACHTWOORD` | toegelaten zonder code | 403: beheer uit |
| Sessiecookie | zonder `Secure` | met `Secure` |
| `GRAMIQ_ALARM_WEBHOOK` | `https://` of `http://` | enkel `https://` |
| HTTPS | nee | Caddy op 443 |
| Modellen | `.json`, of de `.joblib` als die nieuwer is | enkel de `.json`-bestanden zitten in het image (`deploy/Dockerfile`) |

In productie draaien vier containers op één intern Docker-netwerk; enkel 443 (en 80) en 8883 staan open:

```mermaid
flowchart LR
    W["Weegschalen<br/>weegschaal-NN"] -- "MQTT/TLS :8883" --> MQ["mosquitto"]
    T["Tablets"] -- "HTTPS :443" --> C["caddy"]
    subgraph intern["Docker-netwerk intern"]
        MQ -- "MQTT/TLS :8883<br/>gebruiker backend" --> BE["backend<br/>uvicorn :8000"]
        C -- "reverse_proxy backend:8000" --> BE
        BK["backup<br/>elke dag 23:00"]
    end
    BE --- V[("volume gramiq-data<br/>/var/lib/gramiq")]
    BK --- V
```

## Ontwerpkeuzes

| Keuze | Waarom (zoals in de code) | Waar |
|---|---|---|
| Eén backendproces, met threads voor MQTT, AI-Ops en schrijven | "Eén backendproces per winkel, dus geen gedeelde opslag nodig. Een herstart meldt iedereen af." Het dashboard draait op hetzelfde adres en heeft daarom geen CORS nodig | `backend/beveiliging.py` → `Sessies`, commentaar in `main.py` |
| SQLite in WAL-modus | Zit standaard in Python, geen extra server op de winkel-pc, één bestand om te back-uppen; met WAL kan de backend tegelijk schrijven (MQTT-thread) en lezen (API) | docstring van `backend/database.py` |
| Aparte schrijfthread die bundelt | De MQTT-verwerking moet nooit op de schijf wachten (max. ~1 s vertraging) | `Database._schrijf_lus()` |
| Geweigerde berichten per minuut geteld | Een aanvaller die rommel stuurt, kan zo de schijf niet vullen | schema van `geweigerde_berichten` in `database.py` |
| Draagbare JSON-modellen | Een `.joblib` laadt enkel met (ongeveer) dezelfde scikit-learn-versie als bij het trainen (1.5.1); de JSON heeft enkel numpy nodig en geeft exact dezelfde uitkomst | docstring van `ai/draagbaar_model.py`, commentaar in `requirements.txt` |
| Eigen mini-broker | Zodat `python start.py` overal werkt zonder Docker of een andere installatie; luistert enkel op de eigen computer; zelfde beveiligingsregels als Mosquitto in productie | docstring van `mqtt_broker.py` |
| Dezelfde featurecode bij training en live | Het model ziet in productie exact dezelfde features als tijdens de training | docstring van `ai/features.py` |
| Invoercontrole vóór elke verwerking | Een fout bericht mag de backend nooit laten crashen; elke weigering krijgt een reden die geteld wordt | `backend/validatie.py`, `main.verwerk_bericht()` |
| Tijd uit de berichten, als naïeve datetime | Zo kan de simulator 2023 afspelen; `_ts()` rekent "tijdzone-onafhankelijk, geen zomertijdproblemen" | `ai/weegschaal_model.py` → `_ts()`, `GRAMIQ_TIJDCONTROLE` |
| Voorspelling één keer per gesimuleerde minuut | Niet bij elke meting van 10 s | `main.verwerk()` |
| *Fail closed* in productie | De backend weigert te starten als een verplichte beveiligingsinstelling ontbreekt | docstring van `backend/config.py` |
| De database is de bron voor weegschalen en producten | `vul_standaard()` neemt enkel bij de eerste start de vaste lijst `PRODUCTEN` over; daarna is de database de bron | `Database.vul_standaard()` |
| Het vraagprofiel volgt het product, niet de bak | Na het omkoppelen van een weegschaal volgt het profiel mee | `main._PROFIEL_BAK_VAN_AI_CODE` |
| Eén koppelpunt met de kassa | Verkochte kg komt enkel uit `echte_data.transacties()` ("het enige koppelpunt met de kassa-export") | `main.verkocht_kg()` |
| Nieuwe MQTT-wachtwoorden bij elke start van de demo | Staan nergens op schijf; elke gebruiker krijgt enkel de rechten die hij nodig heeft | commentaar in `start.py` |
