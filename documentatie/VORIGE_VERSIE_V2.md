# Vorige versie: GramIQ_Project_v2_Met_Dashboard

`GramIQ_Project_v2_Met_Dashboard/` is de vorige versie van GramIQ: de eerste volledige keten met dashboard
(simulator → MQTT → backend met AI en SQLite → React-dashboard). De klanten komen er uit een verzonnen
kassabestand met tomaten, appels en bananen, en er is maar één AI-model (*wanneer is de bak leeg?*).
Dit document beschrijft wat er in v2 zit, hoe je het opstart en hoe het verschilt van de huidige versie in
`real_data_prototype/GramIQ_RealData/`.

> **Paden in dit document.** Anders dan in de rest van deze map zijn paden zonder map ervoor hier relatief
> tegenover `GramIQ_Project_v2_Met_Dashboard/`. In de vergelijkingstabellen hoort elk pad bij zijn eigen kolom.

## Status: waarom v2 nog in de repo staat

De bestaande documentatie noemt v2 de *vorige versie*: [README.md](../README.md) ("Vorige versie, met
gesimuleerde kassadata") en [GramIQ_Projectdocumentatie.md, 13.1 Versies](GramIQ_Projectdocumentatie.md#131-versies).
Ze zegt niet uitdrukkelijk dat v2 niet meer onderhouden wordt. In de code zie je wel dat alle verdere
ontwikkeling enkel in de huidige versie gebeurt:

| Waar | Wat je ziet |
|---|---|
| `start.py` (hoofdmap) | Start enkel `real_data_prototype/GramIQ_RealData` (`APP`) |
| `.github/workflows/tests.yml` | Test enkel `real_data_prototype/GramIQ_RealData` |
| v2 zelf | Geen tests, geen login, geen bestelmodel, en geen invoercontrole buiten de aanwezigheid van `bak_id` en `gewicht_gram` |

v2 blijft staan als **vergelijkingspunt** waarnaar andere documenten en code verwijzen:

- [GramIQ_RealData/README.md](../real_data_prototype/GramIQ_RealData/README.md) en
  [Projectdocumentatie 6.6](GramIQ_Projectdocumentatie.md#66-hoe-de-cijfers-te-lezen) vergelijken de fout van de
  huidige AI met de 15 minuten van v2.
- `real_data_prototype/GramIQ_RealData/ai/vergelijk_sim_echt.py` → `synthetische_klanten_v2()` bootst de
  v2-manier van klanten simuleren na, om te meten of gesimuleerde vraag volstaat om de AI te trainen.
  Het verslag daarvan (`Vergelijking_gesimuleerd_vs_echt.docx`, zie [PRESENTATIE.md](PRESENTATIE.md)) noemt
  `GramIQ_Project_v2_Met_Dashboard/data/kassa_data_groot.csv` als bron.
- [Projectdocumentatie 9.4](GramIQ_Projectdocumentatie.md#94-problemen-oplossen): zie je tomaten, appels of
  bananen op het dashboard, dan draait v2 in plaats van de huidige versie.

Nieuwe functies en fixes horen in de huidige versie. Gebruik v2 om na te lezen of te vergelijken.

## Wat zit erin

### ai/

| Bestand | Inhoud |
|---|---|
| `ai/weegschaal_model.py` | Model van een weegschaal onder een bak: `PRODUCTEN`, `PRODUCT_CODE`, openingsuren, `simuleer_bak()` (klanten, bijvullen, leunen, krat op de rand), `meet()` (ruis, drift, gemiste metingen), `meet_tijdstippen()`, `kassa_naar_klanten()` |
| `ai/features.py` | Ruisfilter en features, gedeeld door training en backend: `BakHistoriek`, `FEATURE_NAMEN` (15), `pas_marges_toe()`, `open_minuten_tussen()`, `tel_open_minuten_op()` |
| `ai/genereer_dataset.py` | Maakt `data/training_synthetisch.csv` (150 gesimuleerde dagen) en `data/test_kassa.csv` (de kassaperiode) |
| `ai/train_model.py` | Traint AI 1 en schrijft `ai/model_leeg.joblib` en `ai/model_rapport.json` |
| `ai/visualiseer.py` | Grafiek voor het verslag: `ai/voorbeeld_voorspelling.png` (opties `--bak`, standaard `07`, en `--dag`, standaard `2026-10-24`) |
| `ai/model_leeg.joblib` | Getraind model (pickle van scikit-learn 1.5.1, de versie die in het bestand staat) |
| `ai/model_rapport.json` | Features, foutmarges en resultaten van AI 1 |
| `ai/voorbeeld_voorspelling.png` | Bak 07 (Tomaten) op 2026-10-24: gewicht boven, voorspelling, echte waarde, marge en baseline onder |
| `ai/requirements.txt` | `numpy`, `pandas`, `scikit-learn`, `joblib`, `matplotlib` |

### backend/

| Bestand | Inhoud |
|---|---|
| `backend/main.py` | FastAPI-app, MQTT-client in een thread, verwerking van metingen (`verwerk()`), voorspelling (`voorspel()`), status (`bepaal_status()`), herstel na herstart (`herstel_uit_database()`), alle routes |
| `backend/database.py` | SQLite: `SCHEMA` (versie 1), klasse `Database` met schrijfthread, lees- en statistiekfuncties |
| `backend/requirements.txt` | `fastapi`, `uvicorn`, `paho-mqtt==1.6.1`, `influxdb-client`, `numpy`, `pandas`, `scikit-learn`, `joblib` |

### frontend/

| Bestand | Inhoud |
|---|---|
| `frontend/src/App.jsx` | Het hele dashboard in één bestand: `BakKaart`, de grafiek en de regel over het model |
| `frontend/src/main.jsx`, `frontend/src/index.css`, `frontend/index.html` | Start van de React-app, basisstijl, HTML-pagina |
| `frontend/vite.config.js` | Vite met de React-plugin, ontwikkelserver op poort 3000 |
| `frontend/package.json`, `frontend/package-lock.json` | `react` ^18.2.0, `react-dom` ^18.2.0, `recharts` ^2.12.0, `vite` ^5.2.0, `@vitejs/plugin-react` ^4.2.1 |

### simulator/

| Bestand | Inhoud |
|---|---|
| `simulator/simulator.py` | Speelt de kassadata af als weegschaalmetingen over MQTT |
| `simulator/requirements.txt` | `paho-mqtt==1.6.1`, `numpy`, `pandas` |

### data/

| Bestand | Inhoud |
|---|---|
| `data/kassa_data_groot.csv` | 6.434 verzonnen kassatransacties van 19 tot 31 oktober 2026 (12 dagen, zondag 25 oktober ontbreekt), kolommen `timestamp`, `kassa_id`, `bak_id`, `product_naam`, `aantal_verkocht` (1 tot 14 stuks), `geschat_gewicht_gram`. De code gebruikt `timestamp`, `bak_id` en `aantal_verkocht`. Er is geen script in de repo dat dit bestand maakt. |
| `data/test_kassa.csv` | 5.159 testvoorbeelden (features + `label_min`), gemaakt door `ai/genereer_dataset.py` |
| `data/.gitkeep` | Houdt de map in git |

Niet in de repo (zie `.gitignore`): `data/training_synthetisch.csv`, `data/gramiq.db` (+ `-wal`, `-shm`),
`node_modules/`, `__pycache__/`.

### Hoofdmap van v2

| Bestand | Inhoud |
|---|---|
| `README.md` | Uitleg en opstartstappen van v2 |
| `docker-compose.yml` | Dienst `mqtt` (`eclipse-mosquitto:latest`, poort 1883, met `./mosquitto.conf`) en dienst `influxdb` (`influxdb:2.0`, poort 8086, gebruiker `admin`, org `gramiq`, bucket `weegdata`). De v2-code gebruikt InfluxDB nergens. |
| `mosquitto.conf` | `listener 1883` en `allow_anonymous true`: iedereen mag verbinden zonder login |

## Hoe het werkt

### Weegschaalmodel en simulator

`ai/weegschaal_model.py` zet elke klant om in wat een load cell zou meten. De belangrijkste waarden:

| Instelling | Waarde in v2 |
|---|---|
| Bakken (`PRODUCTEN`) | 07 Tomaten (130 g ± 14 g per stuk, volle bak 20 kg), 08 Appels (180 g ± 18 g, 18 kg), 09 Bananen (200 g ± 20 g, 15 kg, per tros) |
| Openingsuren | 8u tot 20u, zondag gesloten (`OPENING_UUR`, `SLUITING_UUR`, `GESLOTEN_WEEKDAGEN`) |
| Ochtendvulling | 7u30 (`OCHTENDVULLING`) |
| Klant aan de bak | 2 tot 20 minuten vóór het afrekenen (`kassa_naar_klanten()`) |
| Sensor | ruis 1,5 g (`SENSOR_RUIS_SD`), drift 4 g (`DRIFT_AMPLITUDE`), 1% gemiste metingen (`meet()` → `uitval_kans`) |
| Bijvullen | als de bak onder 12–30% zakt, reactietijd lognormaal rond 14 min (maximaal 90 min), kratten van 1,8 tot 4,5 kg |
| Meten | elke 10 s, van 7u00 tot 20u30 (`meet_tijdstippen()`) |

`simulator/simulator.py` berekent eerst de hele periode van de kassadata voor de drie bakken en publiceert
dan elke meting op `gramiq/weegschaal/<bak_id>` met de velden `bak_id`, `product`, `gewicht_gram`,
`capaciteit_gram`, `stuk_gewicht_gram` en `timestamp`. Wachttijden van meer dan 1800 s (nacht, zondag)
worden overgeslagen.

| Optie | Standaard | Betekenis |
|---|---|---|
| `--broker` | `MQTT_HOST` of `localhost` | Adres van de broker |
| `--poort` | `1883` | Poort van de broker |
| `--snelheid` | `60` | 60 = 1 echte seconde is 1 gesimuleerde minuut |
| `--interval` | `10` | Meetinterval van de weegschaal in seconden |
| `--start` | begin van de kassadata | Starttijd, bv. `"2026-10-20 07:00"` |
| `--seed` | `7` | Toevalsgenerator |
| `--geen-mqtt` | uit | Niet publiceren, enkel printen |
| `--stil` | uit | Niet elke meting printen |

### Backend

`backend/main.py` → `verwerk()` doet per bericht:

1. `bak_id` aanvullen tot twee cijfers; zonder `bak_id` of `gewicht_gram` wordt het bericht genegeerd.
   Meer controle is er niet: een fout bericht geeft een uitzondering die `on_message()` opvangt en afdrukt.
2. Een onbekende weegschaal wordt geregistreerd zonder product; zolang er geen product gekoppeld is, gebeurt
   er niets met de metingen.
3. Gaat de tijd meer dan 60 s achteruit (simulator herstart), dan begint de bak opnieuw.
4. Tarra aftrekken, mediaanfilter over de laatste 7 metingen en verbruik per minuut (`ai/features.py` → `BakHistoriek`).
5. Meting opslaan via de schrijfthread.
6. Eén keer per gesimuleerde minuut: features berekenen en voorspellen met AI 1. Is het model niet geladen,
   dan gebruikt `voorspel()` de baseline *gewicht ÷ verbruik*.
7. Status met `bepaal_status()`: `leeg` onder 3%, `kritiek` bij leeg binnen 15 min of onder 10%, `laag` bij
   leeg binnen 45 min of onder 25%, anders `ok`.

MQTT: host uit `MQTT_HOST` (standaard `localhost`), poort vast op 1883, abonnement op `gramiq/weegschaal/#`.
`connect()` wordt één keer geprobeerd: draait de broker niet bij het starten, dan blijft de backend zonder
MQTT tot een herstart. Met `GRAMIQ_GEEN_MQTT=1` start de MQTT-thread niet.

### AI 1: wanneer is de bak leeg?

| Onderdeel | v2 |
|---|---|
| Label | Open minuten tot de bak leeg is als niemand bijvult, afgekapt op 600 (`MAX_HORIZON_MIN`) |
| Features | 15: `product_code`, `stuk_gewicht`, `gewicht`, `pct_vol`, `stuks`, `verbruik_10`, `verbruik_30`, `verbruik_60`, `verbruik_120`, `verbruik_vandaag`, `uur`, `weekdag`, `min_tot_sluiting`, `min_sinds_bijvulling`, `baseline_min` |
| Trainingsdata | 150 gesimuleerde dagen vanaf 2026-03-02 (`--dagen`, `--seed` 42). Klanten per uur volgens het gemiddelde uurprofiel uit de kassadata (weekdag of zaterdag), aantal stuks getrokken uit de kassadata, met een dagfactor en uurfactor. Elke 5 minuten een voorbeeld. |
| Model | `HistGradientBoostingRegressor` (`loss="absolute_error"`, `max_iter=400`, `learning_rate=0.06`, `max_leaf_nodes=48`, `min_samples_leaf=40`, `l2_regularization=1.0`) |
| Foutmarge | Per bereik van de voorspelling (grenzen 0, 10, 20, 40, 80, 160 min) het 10e en 90e percentiel van echt ÷ voorspeld |
| Validatie | Laatste 20% van de gesimuleerde dagen |
| Test | De kassaperiode 19–31 oktober 2026 (`data/test_kassa.csv`), door dezelfde weegschaalsimulatie |
| Finaal model | Opnieuw getraind op alle gesimuleerde dagen |

Resultaten uit `ai/model_rapport.json`:

| | Validatie (gesimuleerd) | Test (kassaperiode) |
|---|---|---|
| Rijen | 11.214 | 5.159 |
| Gemiddelde fout AI / baseline | 16,6 / 57,3 min | 14,8 / 45,6 min |
| Bak niet leeg (> 3%) | 19,2 / 66,7 min | 17,0 / 52,5 min |
| Bak binnen 60 min leeg | 11,8 / 36,8 min | 10,8 / 31,4 min |
| Echte waarde binnen de marge | 80,0% | 81,8% |

Ook de kassadata zelf is verzonnen, dus deze cijfers zijn op simulatie gemeten. Ze zijn niet vergelijkbaar
met die van de huidige versie (zie [PRESENTATIE.md](PRESENTATIE.md#vergelijking-gesimuleerd-vs-echt)).

### Database

SQLite in `data/gramiq.db`, of het pad in `GRAMIQ_DB`. WAL-modus; een schrijfthread bundelt metingen en
voorspellingen (`flush_interval` 1 s, hoogstens 5000 per keer).

| Tabel | Inhoud |
|---|---|
| `producten` | `naam`, `stuk_gewicht_gram`, `stuk_sd_gram`, `capaciteit_gram`, `per_tros`, `ai_code` |
| `weegschalen` | `id` (= bak_id), `naam`, `product_id`, `tarra_gram`, `actief`, `aangemaakt_op`, `laatst_gezien` |
| `metingen` | ruw en gefilterd gewicht, `pct_vol`, `stuks`; `UNIQUE (weegschaal_id, tijdstip)` en index `idx_metingen_weegschaal_tijd` |
| `voorspellingen` | één rij per weegschaal per minuut: `minuten`, `minuten_min`, `minuten_max`, `leeg_om`, `methode`, `verbruik_g_per_min` |
| `schema_info` | `versie` = 1 |

Bij de eerste start vult `Database.vul_standaard()` de drie producten en weegschalen 07, 08 en 09 in.
Per dag komen er ongeveer 14.400 metingen bij (3 bakken × 13,5 uur × 360 metingen per uur, min 1% uitval);
de v2-README noemt ±25.000.

### API

| Route | Antwoord |
|---|---|
| `GET /` | `status`, `ai_model` en het volledige databasepad |
| `GET /api/bakken` | Per bak gewicht, `pct_vol`, `stuks`, `status` en `voorspelling` |
| `GET /api/historiek/{bak_id}?uren=4` | Gefilterd gewicht en voorspelling per minuut (`uren` > 0 en ≤ 744) |
| `GET /api/metingen/{bak_id}?van=&tot=&limiet=1000` | Ruwe opgeslagen metingen (`limiet` ≤ 100000) |
| `GET /api/producten`, `GET /api/weegschalen` | Configuratie uit de database |
| `GET /api/database` | Pad, grootte, aantallen per tabel, eerste en laatste meting, wachtrij |
| `GET /api/model` | `geladen` en het rapport van het model |

Geen login, CORS met `allow_origins=["*"]`, en `/docs` staat open (standaard van FastAPI).

### Dashboard

`frontend/src/App.jsx` vraagt `GET /api/model` één keer op, en `GET /api/bakken` en
`GET /api/historiek/{bak}` elke seconde, rechtstreeks op `http://localhost:8000` (vast in `API`). Je ziet:

- per bak een kaart met status (*In orde*, *Binnenkort bijvullen*, *Nu bijvullen!*, *LEEG*), vulniveau,
  gewicht, geschat aantal stuks, verbruik over 30 min en *leeg om* met marge, of *Nog te weinig data (min. 10 min)*;
- een grafiek van het gefilterde gewicht en de voorspelling van de laatste 4 uur voor de gekozen bak
  (standaard bak 07);
- onderaan de testfout van het model, of een waarschuwing als er geen model geladen is.

## Opstarten

Draai v2 niet tegelijk met de huidige versie: beide gebruiken poort 1883 voor de broker en 8000 voor de
backend. Werk vanuit `GramIQ_Project_v2_Met_Dashboard/` en start de broker vóór de backend.

1. **Broker**

   ```bash
   docker-compose up -d
   ```

   Dat start ook InfluxDB, die v2 niet gebruikt; `docker-compose up -d mqtt` start enkel de broker.
   Zonder Docker kan de mini-broker van de huidige versie: zonder `MQTT_GEBRUIKERS` laat die iedereen toe.

   ```bash
   python ../real_data_prototype/GramIQ_RealData/mqtt_broker.py
   ```

2. **Backend** (poort 8000)

   ```bash
   cd backend
   pip install -r requirements.txt
   uvicorn main:app --reload
   ```

   Het model is een pickle van scikit-learn 1.5.1. Met een andere versie kan het laden mislukken: de
   backend meldt dan `!! AI-model niet geladen (...)` en rekent met de baseline (zo getest met
   scikit-learn 1.9.1). Hertrain dan (stap 5), zoals de v2-README aanraadt.

3. **Dashboard** (Node.js nodig), daarna http://localhost:3000

   ```bash
   cd frontend
   npm install
   npm run dev
   ```

4. **Simulator**

   ```bash
   cd simulator
   pip install -r requirements.txt
   python simulator.py --snelheid 60
   ```

   Zonder broker testen: `python simulator.py --geen-mqtt`, en de backend met `GRAMIQ_GEEN_MQTT=1`.

5. **AI opnieuw trainen** (optioneel)

   ```bash
   cd ai
   pip install -r requirements.txt
   python genereer_dataset.py     # data/training_synthetisch.csv en data/test_kassa.csv
   python train_model.py          # ai/model_leeg.joblib en ai/model_rapport.json
   python visualiseer.py          # ai/voorbeeld_voorspelling.png
   ```

   `data/test_kassa.csv`, `ai/model_leeg.joblib`, `ai/model_rapport.json` en `ai/voorbeeld_voorspelling.png`
   staan in git: deze stap overschrijft ze.

Opnieuw beginnen: stop de backend en verwijder `data/gramiq.db` (met `-wal` en `-shm`).

## Vergelijking met de huidige versie

Paden in de kolom *Huidige versie* zijn relatief tegenover `real_data_prototype/GramIQ_RealData/`.
Details van de huidige versie: [ARCHITECTUUR.md](ARCHITECTUUR.md), [BACKEND.md](BACKEND.md), [API.md](API.md),
[DATABASE.md](DATABASE.md), [AI_MODELLEN.md](AI_MODELLEN.md), [FRONTEND.md](FRONTEND.md),
[TESTS_EN_CI.md](TESTS_EN_CI.md).

### Overzicht

| Onderwerp | v2 | Huidige versie |
|---|---|---|
| Databron | `data/kassa_data_groot.csv`: 6.434 verzonnen kassatransacties, 19–31 oktober 2026 | 878.503 echte verkopen (Kaggle, `annex1`–`annex4`), 1 juli 2020 – 30 juni 2023, ingelezen door `ai/echte_data.py` |
| Bakken | 07 Tomaten, 08 Appels, 09 Bananen (per stuk) | 01 Broccoli, 02 Lotuswortel, 03 Aubergine, 04 Groene paprika (per kg, met `item_code`) |
| Openingsuren | 8u–20u, zondag gesloten, ochtendvulling 7u30 | 9u–22u, elke dag open, ochtendvulling 8u30 |
| Klant aan de bak | 2–20 min vóór het afrekenen, aantal stuks uit de kassa | 2–15 min vóór het afrekenen, exact het gekochte gewicht, verdeeld over stuks |
| Features AI 1 | 15 | 20: dezelfde 15 plus `verwacht_60`, `verwacht_120`, `verwacht_rest_vandaag`, `drukte`, `profiel_min` uit `data/vraagprofiel.json` |
| Training AI 1 | 150 gesimuleerde dagen; validatie = laatste 20%; test = kassaperiode; finaal model op alle dagen | Train jul 2020 – jun 2022, validatie jul–dec 2022, test jan–jun 2023; finaal model op train + validatie |
| Modellen | Enkel AI 1 (`ai/model_leeg.joblib`) | AI 1 en AI 2 (`ai/model_bestelling.joblib`, bestelvoorstel voor 57 producten), allebei ook als JSON (`ai/draagbaar_model.py`) |
| Model laden | `joblib.load`, enkel met een passende scikit-learn | `laad_pakket()`: de JSON-versie met enkel numpy, anders de `.joblib` |
| Testfout AI 1 | 14,8 min (baseline 45,6), op simulatie | 80 min (baseline 123); bij een bak onder 25%: 50 min (baseline 81) |
| Backend-modules | `main.py`, `database.py` | ook `validatie.py`, `beveiliging.py`, `config.py`, `aiops.py` |
| MQTT in de backend | Poort vast 1883, één verbindingspoging, abonnement `gramiq/weegschaal/#` | Host en poort via `MQTT_HOST`/`MQTT_POORT`, blijft opnieuw proberen, abonnement `gramiq/weegschaal/+`, login en TLS mogelijk |
| Broker | Mosquitto via `docker-compose.yml`, anoniem | Mosquitto (`docker-compose.yml`, `deploy/mosquitto/`) of `mqtt_broker.py` met login en rechten per weegschaal |
| Dashboard | Eén pagina, gestart met `npm run dev` op poort 3000 | Aanmeldpagina en tabbladen Live winkel, AI-lab en Beheer; de gebouwde versie (`frontend/dist`) wordt door de backend geserveerd |
| Opstarten | Vier terminals en Docker | `python start.py` in de hoofdmap, of handmatig |
| Tests en CI | Geen | `tests/` (9 testbestanden) en `.github/workflows/tests.yml` |
| Onderhoud en productie | Geen | `ops/onderhoud.py`, `deploy/` |

### Beveiliging

| | v2 | Huidige versie |
|---|---|---|
| Invoercontrole | Enkel: zijn `bak_id` en `gewicht_gram` aanwezig? | `backend/validatie.py` → `valideer()`: grootte, JSON, bak-nummer gelijk aan het topic, gewicht binnen de grenzen, tijdstip |
| Login dashboard en API | Geen | `backend/beveiliging.py`: sessiecookie of HTTP Basic, rate limit, beveiligingsheaders |
| Wijzigingen aan de configuratie | Niet via de API | Beheerderscode in de header `X-GramIQ-Beheer` |
| CORS | `allow_origins=["*"]` | Enkel origins uit `GRAMIQ_CORS_ORIGINS`, enkel `GET` |
| `/docs` | Open | Standaard uit in productiemodus (`GRAMIQ_DOCS`) |
| Databasepad in antwoorden | In `GET /` en `GET /api/database` | Niet: `/api/database` geeft enkel de bestandsnaam |
| Productiemodus | Geen | `GRAMIQ_MODUS=productie` weigert te starten als een instelling onveilig is (`backend/config.py`) |

### API-routes

| Route | v2 | Huidige versie |
|---|---|---|
| `GET /` | Status als JSON, met databasepad | Het dashboard (`frontend/dist`); zonder `dist` de status zonder databasepad |
| `GET /api/bakken`, `/api/historiek/{bak_id}`, `/api/metingen/{bak_id}`, `/api/producten`, `/api/weegschalen`, `/api/database`, `/api/model` | Ja | Ja, met strengere controle van `bak_id`, `van` en `tot`; `/api/model` geeft ook `bron` |
| `GET /api/sessie`, `POST /api/login`, `POST /api/logout` | Nee | Ja |
| `GET /api/status`, `GET /api/health`, `GET /api/aiops` | Nee | Ja |
| `GET /api/bestelling`, `POST /api/bestelling/{bak_id}` | Nee | Ja |
| `GET /api/wijzigingen`, `PUT /api/weegschalen/{bak_id}`, `POST /api/producten` | Nee | Ja |
| `GET /api/lab/leeg`, `GET /api/lab/producten`, `GET /api/lab/bestelling` | Nee | Ja |

### Databasetabellen

| Tabel | v2 | Huidige versie |
|---|---|---|
| `producten` | Ja | Ja, plus kolom `kassa_code` |
| `weegschalen`, `metingen`, `voorspellingen`, `schema_info` | Ja | Ja |
| `ai_evaluaties`, `bestel_evaluaties`, `geweigerde_berichten`, `bestellingen`, `wijzigingen` | Nee | Ja |
| Schemaversie | 1 | 3 |
| Index `idx_metingen_weegschaal_tijd` | Aangemaakt | Verwijderd (`UNIQUE (weegschaal_id, tijdstip)` volstaat) |

### Wat hetzelfde bleef

- Mediaanfilter over 7 metingen, dalingen onder 50 g per minuut als ruis, vensters van 10, 30, 60 en 120 min,
  horizon van 600 min, bijvulling bij een stijging van minstens 1 kg of 10% van de capaciteit (`ai/features.py`).
- De instellingen van het model en de grenzen van de foutmarge in `ai/train_model.py`.
- `voorspel()`, `bepaal_status()` en de statusdrempels in `backend/main.py`.
- MQTT-topic `gramiq/weegschaal/<bak_id>` en de velden van het bericht van de simulator.
- De schrijfthread en de tabellen `producten`, `weegschalen`, `metingen` en `voorspellingen`.
