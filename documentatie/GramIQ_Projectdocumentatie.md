# GramIQ – Projectdocumentatie

**Slimme weegschalen onder groentebakken, met AI die voorspelt wanneer een bak leeg raakt en hoeveel er besteld moet worden.**

| | |
|---|---|
| Versie | 1.1 (backend `1.0.0-mvp`) |
| Datum | 18 december 2026 |
| Status | Werkend prototype op echte verkoopdata, klaargemaakt voor een pilot in één filiaal |
| Doelgroep | Docenten, opdrachtgever, nieuwe teamleden en ontwikkelaars |
| Code | `real_data_prototype/GramIQ_RealData/` (huidige versie), `start.py` (opstarten) |

Dit document geeft in één geheel een overzicht van het project: welk probleem GramIQ oplost, hoe het systeem
in elkaar zit, hoe de twee AI-modellen werken en hoe goed ze zijn, en hoe je alles opstart, test en verder
ontwikkelt. Hoofdstuk 1 tot 13 geven het overzicht. Hoofdstuk 14 tot 25 zijn de technische naslag voor ontwikkelaars, per
onderdeel van de code: elke functie, route, tabel, instelling en test. De andere documenten in de repo staan in
[hoofdstuk 26](#26-overzicht-van-de-documentatie).

---

## Inhoud

1. [Samenvatting](#1-samenvatting)
2. [Probleem en oplossing](#2-probleem-en-oplossing)
3. [Architectuur](#3-architectuur)
4. [De data](#4-de-data)
5. [Onderdelen van het systeem](#5-onderdelen-van-het-systeem)
6. [AI 1: wanneer is de bak leeg?](#6-ai-1-wanneer-is-de-bak-leeg)
7. [AI 2: hoeveel moet er besteld worden?](#7-ai-2-hoeveel-moet-er-besteld-worden)
8. [Draagbare modellen](#8-draagbare-modellen)
9. [Installeren en gebruiken](#9-installeren-en-gebruiken)
10. [Kwaliteit en testen](#10-kwaliteit-en-testen)
11. [Van prototype naar productie](#11-van-prototype-naar-productie)
12. [Beperkingen en volgende stappen](#12-beperkingen-en-volgende-stappen)
13. [Projectstructuur](#13-projectstructuur)

*Technische naslag*

14. [Architectuur in detail](#14-architectuur-in-detail)
15. [Backend](#15-backend)
16. [REST-API van de backend](#16-rest-api-van-de-backend)
17. [Database](#17-database)
18. [AI-modellen: data, weegschaalsimulatie, features en training](#18-ai-modellen-data-weegschaalsimulatie-features-en-training)
19. [Frontend: het React-dashboard](#19-frontend-het-react-dashboard)
20. [De 3D-demo en het spel](#20-de-3d-demo-en-het-spel)
21. [Opstarten en simulatie](#21-opstarten-en-simulatie)
22. [Deploy en onderhoud](#22-deploy-en-onderhoud)
23. [Tests en CI](#23-tests-en-ci)
24. [Vorige versie v2](#24-vorige-versie-v2)
25. [Presentatiemateriaal](#25-presentatiemateriaal)

*Bijlagen*

26. [Overzicht van de documentatie](#26-overzicht-van-de-documentatie)
27. [Woordenlijst](#27-woordenlijst)

---

## 1. Samenvatting

In een supermarkt ziet niemand op tijd dat een groentebak bijna leeg is. Personeel vult bij op gevoel,
klanten vinden soms een lege bak, en de dagelijkse bestelling bij de groothandel is een schatting.

**GramIQ** plaatst een weegschaal onder elke groentebak. Elke tien seconden stuurt die het gewicht naar
een computer in de winkel. Daar filtert een backend de ruis weg, slaat alles op en laat twee AI-modellen rekenen:

| | Vraag | Resultaat op een testperiode die de AI nooit zag (jan–jun 2023) |
|---|---|---|
| **AI 1** | Wanneer is deze bak leeg als niemand bijvult? | Bij een bak onder 25%: gemiddeld **50 min** fout, tegenover **81 min** voor de simpele berekening *gewicht ÷ verbruik* (39% minder fout). Het echte moment valt in **84%** van de gevallen binnen de getoonde marge. |
| **AI 2** | Hoeveel kg moet de winkel vandaag bestellen? | Gemiddeld **4,7 kg** fout per product per dag, tegenover **6,6 kg** voor *zelfde dag vorige week*. De voorgestelde bestelling volstond op **78%** van de dagen. |

Een dashboard toont de medewerkers per bak het gewicht, een status (in orde, binnenkort bijvullen, nu
bijvullen, leeg), het voorspelde moment waarop de bak leeg is en het bestelvoorstel van de dag.

De klanten in het prototype komen uit **878.503 echte verkopen** van een supermarkt (Kaggle-dataset, juli 2020 –
juni 2023). De weegschalen zelf zijn nog gesimuleerd: een realistisch model zet elke echte aankoop om in de
metingen die een weegschaal zou doen. Alles start met één commando: `python start.py`.

---

## 2. Probleem en oplossing

### 2.1 Het probleem

| Probleem | Gevolg |
|---|---|
| Lege of bijna lege bakken worden te laat opgemerkt | Gemiste verkoop, ontevreden klanten, een minder verzorgde afdeling |
| Bijvullen gebeurt op gevoel of op vaste rondes | Personeel loopt onnodig, of komt net te laat tijdens een piek |
| De bestelling bij de groothandel is een schatting | Te veel bestellen geeft bederf en afval, te weinig geeft lege bakken |
| Er is geen zicht op het verloop doorheen de dag | Moeilijk om piekuren of verspilling te analyseren |

### 2.2 De oplossing

1. **Meten**: een weegschaal (load cell) onder elke bak meet continu het gewicht.
2. **Verzamelen**: de metingen gaan via MQTT, een licht berichtenprotocol voor sensoren, naar de winkel-pc.
3. **Begrijpen**: de backend filtert ruis (een hand in de bak, iemand die leunt), herkent bijvullingen en
   berekent het verbruik.
4. **Voorspellen**: AI 1 voorspelt wanneer elke bak leeg is; AI 2 stelt elke ochtend de bestelling voor.
5. **Handelen**: het dashboard zegt welke bak eerst moet worden bijgevuld. Een medewerker bevestigt of past
   het bestelvoorstel aan. De AI beslist dus niets zelf (menselijk toezicht).

### 2.3 Wat het prototype aantoont

- De volledige keten werkt van begin tot eind: weegschaal → MQTT → backend → AI → database → dashboard.
- De AI is eerlijk getest op echte verkopen uit een periode die tijdens het trainen nooit gebruikt werd.
- De AI is beter dan de eenvoudige regels die een winkel vandaag zou gebruiken.
- Het systeem is klaargemaakt voor een pilot: beveiliging, tests, monitoring van de AI, back-ups en een
  installatie met Docker (zie [hoofdstuk 11](#11-van-prototype-naar-productie)).

---

## 3. Architectuur

### 3.1 Overzicht

```mermaid
flowchart LR
    S["Simulator<br/>echte verkopen als<br/>weegschaalmetingen"] -- "MQTT<br/>gramiq/weegschaal/NN" --> M(("MQTT-broker<br/>Mosquitto of<br/>mini-broker"))
    W["Echte weegschaal<br/>(later)"] -. MQTT/TLS .-> M
    M --> B
    subgraph B["Backend (FastAPI, één proces)"]
        V["Invoercontrole"] --> F["Ruisfilter en<br/>features"]
        F --> AI1["AI 1<br/>leeg om …"]
        F --> DB[("SQLite")]
        AI2["AI 2<br/>bestelvoorstel"] --> DB
        AI1 --> DB
        O["AI-Ops<br/>kwaliteit bewaken"]
    end
    B -- "REST /api/*" --> D["Dashboard (React)<br/>Live winkel · AI-lab · Beheer"]
```

### 3.2 Componenten

| Component | Technologie | Rol |
|---|---|---|
| **Weegschaal** | Load cell + microcontroller (nu gesimuleerd) | Stuurt elke 10 s het brutogewicht van de bak |
| **Simulator** | Python | Speelt echte verkopen af als metingen van vier weegschalen |
| **MQTT-broker** | Mosquitto (productie) of `mqtt_broker.py` (demo) | Verdeelt de berichten van de weegschalen naar de backend |
| **Backend** | Python, FastAPI, uvicorn, pandas, numpy | Ontvangt, controleert en filtert metingen, voorspelt, bewaart, biedt de API aan en serveert het dashboard |
| **Database** | SQLite (WAL-modus) | Metingen, voorspellingen, bestellingen, AI-Ops-evaluaties, logboek |
| **AI-modellen** | scikit-learn Gradient Boosting, uitgevoerd als JSON met numpy | AI 1 (leeg om) en AI 2 (bestelvoorstel) |
| **Dashboard** | React + Vite | Live overzicht, AI-lab en beheerpagina |
| **Opstartscript** | `start.py` | Installeert alles en start de volledige keten met één commando |
| **3D-demo** | HTML + three.js (`docs/`) | Speelt een verkoopdag af in een 3D-winkel, met en zonder GramIQ, en als spel |

### 3.3 De reis van één meting

Wat er gebeurt met één bericht van weegschaal 01:

1. De weegschaal publiceert op topic `gramiq/weegschaal/01`:
   `{"bak_id": "01", "gewicht_gram": 5234.5, "timestamp": "2023-06-01 14:03:20"}`
2. De broker controleert de login en of deze weegschaal op dit topic mag schrijven, en geeft het bericht door.
3. **Invoercontrole** (`backend/validatie.py`): is het geldige JSON, kleiner dan 2 KB, met een geldig
   bak-nummer dat overeenkomt met het topic, een getal als gewicht binnen de grenzen en een geldig tijdstip?
   Zo niet, dan wordt het bericht geweigerd en de reden geteld. Een slecht bericht kan de backend nooit doen crashen.
4. **Koppeling**: aan welk product is weegschaal 01 gekoppeld? Een onbekende weegschaal wordt automatisch
   geregistreerd en wacht tot een beheerder er een product aan koppelt.
5. **Tarra**: het gewicht van de lege bak wordt afgetrokken.
6. **Ruisfilter**: de mediaan van de laatste 7 metingen. Korte pieken (een hand in de bak, iemand die leunt)
   verdwijnen zo.
7. **Per minuut**: de daling per minuut wordt het verbruik (dalingen onder 50 g gelden als ruis). Een stijging
   van minstens 1 kg én minstens 10% van de capaciteit (het grootste van de twee) is een **bijvulling**.
8. **Features en voorspelling**: eenmaal per minuut berekent de backend 20 kenmerken en laat AI 1 voorspellen
   binnen hoeveel open minuten de bak leeg is, met een marge.
9. **Status**: op basis van % vol en de voorspelling (zie [5.4](#54-dashboard)).
10. **Opslag**: meting en voorspelling gaan naar SQLite via een aparte schrijfthread, zodat de verwerking nooit
    op de schijf hoeft te wachten.
11. **AI-Ops**: de voorspelling wordt bewaard om later te vergelijken met wat er echt gebeurde.
12. Het dashboard vraagt elke seconde `GET /api/bakken` op en toont het resultaat.

---

## 4. De data

### 4.1 Bron

**Supermarket Sales Data** (Kaggle, <https://www.kaggle.com/datasets/yapwh1208/supermarket-sales-data>):
de groenteafdeling van één supermarkt, 1 juli 2020 tot 30 juni 2023, 251 producten in 6 categorieën.

| Bestand | Inhoud |
|---|---|
| `annex1.csv` | Productcode, naam en categorie |
| `annex2.csv` | **Elke verkoop** (878.503): datum, tijdstip, product, kg, verkoopprijs per kg, verkoop of retour, korting |
| `annex3.csv` | Groothandelsprijs per product per dag |
| `annex4.csv` | Verliespercentage (bederf) per product |

De ruwe download staat in `real_data_prototype/archive (1)/`. De code leest hem via `ai/echte_data.py`;
een andere map kiezen kan met de omgevingsvariabele `GRAMIQ_DATA`.

Opvallend in de data: de winkel is elke dag open van ongeveer 9u tot 22u, met pieken rond 10–11u en 16–18u en
ongeveer 40% meer verkoop in het weekend. Een klant koopt meestal 0,3 tot 0,7 kg (mediaan 0,44 kg).

### 4.2 De vier bakken

| Bak | Product | Gem. verkoop per dag | Verlies | Stukgewicht (aanname) | Volle bak (aanname) |
|---|---|---|---|---|---|
| 01 | Broccoli | 25,6 kg | 9,3% | 400 g | 15 kg |
| 02 | Lotuswortel | 25,7 kg | 5,5% | 450 g | 15 kg |
| 03 | Aubergine | 13,3 kg | 6,1% | 250 g | 10 kg |
| 04 | Groene paprika | 32,8 kg | 5,7% | 60 g | 12 kg |

Het zijn losse groenten die per kg verkocht worden en bijna elke dag in de verkoop zijn. Stukgewicht en
capaciteit staan niet in de data; ze zijn aangenomen in `ai/weegschaal_model.py` → `PRODUCTEN`.

### 4.3 Wat is echt en wat is gesimuleerd?

| Echt (uit de data) | Gesimuleerd of aangenomen |
|---|---|
| Tijdstip en gewicht van elke aankoop | De klant staat 2–15 min vóór het afrekenen aan de bak |
| Op welke dagen een product verkocht werd | Het product wordt stuk per stuk uit de bak genomen |
| Groothandelsprijs en verlies | Sensorruis (±1,5 g), temperatuurdrift, een hand in de bak, iemand die leunt, gemiste metingen |
| Drukte per uur, weekdag en seizoen | Personeel dat bijvult (om 8u30 en wanneer de bak onder 12–30% zakt) |
| | Grootte van de bak en gewicht per stuk |

### 4.4 Eerlijk testen: drie periodes

| Periode | Maanden | Gebruik |
|---|---|---|
| Training | juli 2020 – juni 2022 | De AI leert hieruit |
| Validatie | juli – december 2022 | Instellen van de foutmarge (AI 1) en vergelijken van varianten |
| **Test** | **januari – juni 2023** | **Eindcijfers.** Deze maanden ziet de AI nooit tijdens het trainen |

De simulator speelt standaard een week vanaf 1 juni 2023 af, dus ook in de demo voorspelt de AI over dagen
die hij nooit gezien heeft. Ook het vraagprofiel (zie 6.3) is enkel uit de trainingsperiode berekend.

---

## 5. Onderdelen van het systeem

Alle code van de huidige versie staat in `real_data_prototype/GramIQ_RealData/`. Elk Python-bestand begint
met een docstring die uitlegt wat het doet en waarom.

### 5.1 Weegschaalmodel en simulator

**`ai/weegschaal_model.py`** beschrijft hoe een echte weegschaal zich gedraagt. Een eerdere versie stuurde
elke kassatransactie door als één grote gewichtssprong; zo werkt een weegschaal niet. Het model simuleert:

- elke 10 s het absolute nettogewicht van de bak;
- klanten die producten stuk per stuk wegnemen, met enkele seconden tussen elke greep;
- tijdelijk méér gewicht terwijl een hand op de bak drukt, en af en toe iemand die leunt;
- sensorruis, een trage temperatuurdrift en af en toe een gemiste meting;
- personeel dat stapsgewijs bijvult, soms pas als de bak al even leeg is.

Hetzelfde model wordt gebruikt voor de live demo (**`simulator/simulator.py`**) en om trainingsdata te maken
(**`ai/genereer_dataset.py`**). Zo leert de AI op precies het soort signaal dat hij later live ziet.

Opties van de simulator: `--start "2023-03-11 08:30"`, `--dagen 3`, `--snelheid 300` (1 echte seconde =
300 seconden in de winkel), `--stil`, `--geen-mqtt` (enkel printen), `--tls`.

### 5.2 MQTT-broker

| | Demo | Productie |
|---|---|---|
| Broker | `mqtt_broker.py`: mini-broker in pure Python, enkel bereikbaar vanaf de eigen computer | Mosquitto (`deploy/mosquitto/`) |
| Poort | 1883 | 8883 met TLS |
| Login | Willekeurige wachtwoorden, bij elke start opnieuw gemaakt door `start.py` | Eigen wachtwoord per weegschaal (`deploy/maak_mqtt_gebruikers.sh`) |
| Rechten | `backend` leest `gramiq/weegschaal/+`; elke weegschaal schrijft enkel op haar eigen topic | Zelfde regels via een ACL-bestand |

Draait er al een broker op poort 1883, dan gebruikt `start.py` die.

### 5.3 Backend

**Technologie**: FastAPI met uvicorn, één proces. De MQTT-client draait in een eigen thread.

| Bestand | Verantwoordelijkheid |
|---|---|
| `backend/main.py` | MQTT-client, verwerking van metingen, voorspellen, alle API-routes, serveert het dashboard |
| `backend/validatie.py` | Regels voor een geldig weegschaalbericht |
| `backend/database.py` | SQLite-schema, schrijfthread, back-up, bewaartermijn, integriteitscontrole |
| `backend/aiops.py` | Live evaluatie van de voorspellingen, alarmen |
| `backend/beveiliging.py` | Login, rate limit, beveiligingsheaders, `/docs` uit in productie |
| `backend/config.py` | Alle instellingen via omgevingsvariabelen; demo- of productiemodus |
| `ai/features.py` | Ruisfilter en features, **gedeeld** door training en backend |

**Database** (`data/gramiq.db`):

| Tabel | Inhoud |
|---|---|
| `producten` | Wat er in een bak ligt: stukgewicht, capaciteit |
| `weegschalen` | Elke fysieke weegschaal, gekoppeld aan één product, met eigen tarra |
| `metingen` | Elke meting: ruw en gefilterd gewicht, % vol, geschat aantal stuks |
| `voorspellingen` | Eén voorspelling per weegschaal per minuut |
| `bestellingen` | Wat een medewerker bevestigde, naast het AI-voorstel en een eventuele reden |
| `ai_evaluaties`, `bestel_evaluaties` | AI-Ops: voorspelling naast de echte uitkomst |
| `geweigerde_berichten` | Aantal geweigerde MQTT-berichten per reden (nooit de inhoud) |
| `wijzigingen` | Logboek van elke wijziging aan producten en weegschalen |

Er staan geen persoonsgegevens in de database: een weegschaal meet groenten, geen mensen.

**Waarom SQLite?** Het zit standaard in Python, vraagt geen aparte databaseserver op de winkel-pc en is één
bestand dat eenvoudig te back-uppen is. Dankzij de WAL-modus kan de backend tegelijk schrijven en lezen.

**Belangrijkste API-routes** (volledige lijst: [productie/TECHNISCH.md](../productie/TECHNISCH.md#api),
interactief op http://127.0.0.1:8000/docs in demomodus):

| Route | Doel |
|---|---|
| `GET /api/bakken` | Huidige toestand en voorspelling per bak |
| `GET /api/historiek/{bak}?uren=4` | Gewicht en voorspelling per minuut, voor de grafiek |
| `GET /api/bestelling` · `POST /api/bestelling/{bak}` | Bestelvoorstel van vandaag · bevestigen of aanpassen |
| `GET /api/lab/leeg`, `/api/lab/bestelling` | AI-lab: zelf scenario's doorrekenen |
| `GET /api/aiops` | Kwaliteit van de AI, datakwaliteit, alarmen |
| `GET /api/status`, `/api/health` | Status van modellen en MQTT; health check voor monitoring |
| `PUT /api/weegschalen/{bak}`, `POST /api/producten` | Beheer: weegschaal koppelen, product toevoegen |

Zijn de AI-modellen niet beschikbaar, dan valt de backend terug op de simpele berekening
*gewicht ÷ verbruik*, en meldt `/api/status` dat.

### 5.4 Dashboard

React-applicatie (`frontend/`). De gebouwde versie (`frontend/dist/`) zit in de repository en wordt door de
backend zelf geserveerd op http://127.0.0.1:8000, dus Node.js is niet nodig om het te gebruiken.

| Tabblad | Inhoud |
|---|---|
| **Live winkel** | Een kaart per bak (gewicht, % vol, geschat aantal stuks, verbruik, *leeg om* met marge, status), een grafiek van de laatste 4 uur, het bestelvoorstel van de dag met bevestigen of aanpassen, en een paneel *Kwaliteit van de AI* |
| **AI-lab** | Zelf waarden invullen (bak, gewicht, uur, dag, drukte) en zien wat AI 1 voorspelt naast de simpele berekening; het bestelvoorstel bekijken voor elk van de 57 producten op elke dag van 2020–2023, naast de echte verkoop |
| **Beheer** | Weegschalen aan een product koppelen, producten toevoegen, logboek. Vraagt een aparte beheerderscode als die ingesteld is |

**Statusregels per bak** (`bepaal_status` in `backend/main.py`):

| Status | Kleur | Wanneer |
|---|---|---|
| In orde | groen | Geen van de regels hieronder |
| Binnenkort bijvullen | oranje | Leeg binnen 45 min, of minder dan 25% vol |
| Nu bijvullen! | rood | Leeg binnen 15 min, of minder dan 10% vol |
| LEEG | donkerrood | Minder dan 3% vol |

Een uitleg van elk getal op het dashboard staat in
[UITLEG_DASHBOARD.md](../real_data_prototype/GramIQ_RealData/UITLEG_DASHBOARD.md); een handleiding voor de
medewerkers in [productie/GEBRUIKERSHANDLEIDING.md](../productie/GEBRUIKERSHANDLEIDING.md).

### 5.5 Opstartscript (`start.py`)

`start.py` in de hoofdmap zet de volledige keten op, zodat enkel Python 3.10+ nodig is (geen Docker, geen Node.js):

1. maakt een eigen Python-omgeving `.venv` en installeert de pakketten uit `requirements.txt` (enkel de eerste keer);
2. controleert of het dashboard gebouwd is, en bouwt het opnieuw als de broncode veranderde en Node.js aanwezig is;
3. gebruikt een draaiende MQTT-broker, of start de ingebouwde mini-broker;
4. start de backend met de twee AI-modellen en de database;
5. start de simulator met echte verkopen van juni 2023;
6. opent de browser op http://127.0.0.1:8000 (een andere poort als 8000 bezet is).

`start.bat` (Windows) en `start.sh` (macOS/Linux) roepen enkel `start.py` aan. De opties staan in
[9.1](#91-snel-starten).

### 5.6 3D-demo (`docs/`)

Een losstaande webpagina (`docs/index.html`, online via GitHub Pages) die een echte verkoopdag afspeelt in een
3D-winkel, twee keer tegelijk: één winkel met GramIQ en één zonder. Met **Speel zelf** word je de
medewerker en vul je zelf de bakken bij, om te vergelijken met de AI. Er is niets voor te installeren.
Zie [docs/README.md](../docs/README.md).

---

## 6. AI 1: wanneer is de bak leeg?

### 6.1 De vraag

> Binnen hoeveel **open minuten** is deze bak leeg als niemand bijvult?

Er wordt in openingsminuten geteld (9u–22u): een bak die om 21u30 nog 3 kg bevat, raakt vandaag niet leeg
maar morgen in de loop van de ochtend. Het dashboard rekent het antwoord om naar een kloktijd (*leeg om 14:20*)
met een marge (*tussen 13:55 en 14:50*).

### 6.2 Het label

Voor elk moment in de trainingsdata is het juiste antwoord exact te berekenen, omdat we de echte toekomstige
verkopen kennen: tel vanaf dat moment de echte aankopen op tot de huidige inhoud op is. Elke 5 minuten
gesimuleerde tijd wordt zo een voorbeeld gemaakt (features + label), over drie jaar en vier bakken.
Voorspellingen worden afgekapt op 600 minuten.

### 6.3 De features (20)

De features worden berekend door `ai/features.py`, **dezelfde code** bij het trainen en live in de backend.
Zo ziet het model in productie exact wat het tijdens de training zag.

| Groep | Features | Betekenis |
|---|---|---|
| Product | `product_code`, `stuk_gewicht` | Welke bak, en hoe groot één stuk is |
| Inhoud | `gewicht`, `pct_vol`, `stuks` | Gefilterd gewicht, % van een volle bak, geschat aantal stuks |
| Recent verbruik | `verbruik_10`, `_30`, `_60`, `_120`, `verbruik_vandaag` | Gram per minuut over de laatste 10, 30, 60, 120 min en sinds opening |
| Tijd | `uur`, `weekdag`, `min_tot_sluiting`, `min_sinds_bijvulling` | Waar in de dag en de week we zitten |
| Simpele berekening | `baseline_min` | Gewicht ÷ verbruik van het laatste uur; het model mag dit als vertrekpunt gebruiken |
| Vraagprofiel | `verwacht_60`, `verwacht_120`, `verwacht_rest_vandaag`, `drukte`, `profiel_min` | Wat er normaal verkocht wordt in de komende uren, hoe druk het vandaag is in vergelijking met normaal, en wanneer de bak leeg zou zijn bij een normaal verloop |

Het **vraagprofiel** (`data/vraagprofiel.json`) geeft per product en per weekdag hoeveel er gemiddeld per minuut
verkocht wordt. Zo weet het model dat er om 17u een piek komt, iets wat de simpele berekening niet kan weten.
`drukte` = het echte verbruik van vandaag gedeeld door wat het profiel verwachtte (1 = een gewone dag).

### 6.4 Het model

- **Algoritme**: Gradient Boosting (`HistGradientBoostingRegressor` van scikit-learn). Een reeks kleine
  beslisbomen die elk de fouten van de vorige corrigeren. Goed in tabeldata, snel, en kan omgaan met
  ontbrekende waarden.
- **Foutmarge**: op de validatieperiode wordt per voorspellingsbereik (0–10, 10–20, 20–40, 40–80, 80–160 en
  meer dan 160 min) gemeten hoe ver de echte waarde afwijkt (10e en 90e percentiel van *echt ÷ voorspeld*).
  Die factoren geven de marge rond elke nieuwe voorspelling. Bedoeling: in 80% van de gevallen valt het echte
  moment erbinnen.
- **Bestanden**: `ai/train_model.py` → `ai/model_leeg.joblib`, `ai/model_leeg.json` en `ai/model_rapport.json`.
- De AI heeft minstens 10 minuten metingen nodig; daarvoor toont het dashboard *Nog te weinig data*.

### 6.5 Resultaten

Testperiode januari – juni 2023 (110.437 voorbeelden, nooit gezien tijdens het trainen):

| Maatstaf | AI | Simpele berekening (gewicht ÷ verbruik) |
|---|---|---|
| Gemiddelde fout, alle momenten | 80 min | 123 min |
| Gemiddelde fout als de bak **< 25% vol** is | **50 min** | 81 min |
| Echte moment binnen de foutmarge | 84% | – |

De belangrijkste maatstaf is de fout bij een bak onder 25%: dat is het moment waarop een medewerker beslist om
bij te vullen. Daar maakt de AI 39% minder fout.

**Kalibratie**: kloppen de voorspellingen gemiddeld?

| Als de AI zegt… | …is de bak echt leeg na (mediaan) | De helft van de gevallen ligt tussen |
|---|---|---|
| 0–30 min | 24 min | 11 – 43 min |
| 30–60 min | 51 min | 33 – 80 min |
| 60–120 min | 102 min | 70 – 149 min |

### 6.6 Hoe de cijfers te lezen

*50 minuten fout* klinkt veel, maar het gaat om voorspellingen tot uren vooruit, en echte klanten komen in
golven: soms koopt één klant 5 kg in één keer. Dat is niet te voorspellen. Een vorige versie van het project,
op verzonnen kassadata, haalde 15 minuten; die cijfers waren mooier maar niet realistisch. De huidige cijfers
zijn eerlijk gemeten op echte verkopen, en de AI is goed gekalibreerd: de marge is betrouwbaar en de
voorspellingen zitten gemiddeld juist.

---

## 7. AI 2: hoeveel moet er besteld worden?

### 7.1 De vraag

> Hoeveel kg van dit product moet de winkel vandaag bij de groothandel bestellen?

De groothandel levert 's ochtends vroeg; de bestelling gebeurt rond 3–4u. Op dat moment kennen we alle
verkopen tot en met gisteren en de inkoopprijs van vandaag. Meer gebruikt het model niet.

### 7.2 Het model

- **Algoritme**: Gradient Boosting, één model voor de **57 producten** met minstens 300 verkoopdagen (meer
  producten geven het model meer voorbeelden om patronen uit te leren).
- **Twee voorspellingen** per product per dag:
  - **verwacht** = de mediaan: de helft van de dagen wordt er meer verkocht, de helft minder;
  - **veilig** = het 80%-kwantiel: volstaat op ongeveer 80% van de dagen.
- **Bestelvoorstel** = veilig ÷ (1 − verliespercentage). Het verlies (bederf, afval) komt uit `annex4.csv`.
- **Kost** = bestelvoorstel × inkoopprijs van vandaag.
- Bestand: `ai/bestelmodel.py` → `ai/model_bestelling.joblib`, `.json` en `ai/bestel_rapport.json`.

**Voorbeeld (broccoli, 1 juni 2023)**: verwacht 11,5 kg, veilig 15,9 kg, verlies 9,3%
→ bestellen 15,9 ÷ (1 − 0,093) = **17,5 kg**.

**Waarom 80%?** Het is een afweging tussen een lege bak (te weinig besteld) en weggooien (te veel besteld).
De waarde is aan te passen via `KWANTIEL` in `ai/bestelmodel.py`.

### 7.3 De features (18)

| Groep | Features |
|---|---|
| Product | `categorie_code` |
| Kalender | `weekdag`, `maand`, `dag_van_maand` |
| Recente verkoop | `lag1` (gisteren), `lag2` (eergisteren), `lag7` (zelfde dag vorige week) |
| Gemiddelden | `gem7`, `gem14`, `gem28`, `std7`, `zelfde_weekdag_gem4` |
| Beschikbaarheid | `aangeboden_7` (dagen in de verkoop vorige week), `dagen_sinds_verkoop` |
| Prijs en promotie | `korting_gem7`, `verkoopprijs_lag1`, `inkoopprijs`, `inkoopprijs_rel28` |

### 7.4 Resultaten

Testperiode januari – juni 2023 (nooit gezien tijdens het trainen):

| | Gem. fout AI | Zelfde dag vorige week | Gem. laatste 7 dagen | Bestelling volstond |
|---|---|---|---|---|
| **Alle 57 producten** | **4,7 kg** | 6,6 kg | 5,5 kg | 78% van de dagen |
| Broccoli | 4,9 kg | 7,8 kg | 6,4 kg | 82% |
| Lotuswortel | 4,8 kg | 6,7 kg | 5,9 kg | 81% |
| Aubergine | 4,4 kg | 6,3 kg | 5,7 kg | 74% |
| Groene paprika | 6,7 kg | 10,9 kg | 9,0 kg | 82% |

De AI is voor elk van de vier producten beter dan beide eenvoudige regels.

### 7.5 Menselijk toezicht

Het bestelvoorstel is een advies. In het dashboard bevestigt een medewerker de bestelling of past ze aan. Wijkt
de bestelling meer dan 0,5 kg én meer dan 10% af van het voorstel, dan is een reden verplicht, gekozen uit een
vaste lijst (bv. *feestdag, actie of evenement*, *weer*, *nog voorraad in het magazijn*). Een vaste lijst in plaats
van vrije tekst voorkomt dat er persoonsgegevens in terechtkomen en maakt de redenen bruikbaar om het model te
verbeteren. AI-Ops volgt hoe vaak het voorstel aangepast wordt.

---

## 8. Draagbare modellen

Een `.joblib`-bestand laadt enkel met dezelfde versie van scikit-learn als waarmee getraind werd (hier 1.5.1).
Wie het project op een andere computer opent, zou dan *AI-model niet geladen* krijgen.

Daarom zet `ai/draagbaar_model.py` de beslisbomen om naar gewone JSON (`model_leeg.json`,
`model_bestelling.json`) en voert ze zelf uit met enkel numpy. De voorspellingen zijn exact gelijk aan die van
scikit-learn (controle: `python draagbaar_model.py --controleer`). De backend gebruikt de JSON-versie, waardoor
scikit-learn enkel nodig is om opnieuw te trainen. De train-scripts schrijven de JSON automatisch mee weg.

---

## 9. Installeren en gebruiken

### 9.1 Snel starten

Vereiste: **Python 3.10 of nieuwer** (op Windows *Add python.exe to PATH* aanvinken).

| Windows | macOS / Linux | Overal |
|---|---|---|
| dubbelklik op `start.bat` | `./start.sh` | `python start.py` |

De eerste keer duurt de installatie enkele minuten. Daarna opent http://127.0.0.1:8000. Stoppen: <kbd>Ctrl</kbd>+<kbd>C</kbd>.

| Optie | Effect |
|---|---|
| `--snelheid 180` | 1 seconde = 3 minuten in de winkel (standaard 60) |
| `--start "2023-01-20 08:30"` | Een andere dag afspelen (juli 2020 – juni 2023) |
| `--dagen 3` | Aantal dagen dat de simulator afspeelt (standaard 7) |
| `--schoon` | Beginnen met een lege database |
| `--geen-simulator` | Enkel broker en backend, bv. om echte weegschalen aan te sluiten |
| `--login gebruiker:wachtwoord`, `--beheercode …` | Zoals in productie: aanmeldpagina en beheerderscode |
| `--poort`, `--mqtt-poort` | Andere poorten |
| `--bouw` | Het dashboard altijd opnieuw bouwen (Node.js nodig) |
| `--opnieuw` | `.venv` opnieuw aanmaken |
| `--installeer` | Enkel installeren, niets starten |

### 9.2 Handmatig opstarten

Zo draait het op de winkel-pc, in aparte terminals, vanuit `real_data_prototype/GramIQ_RealData/`:

```bash
docker-compose up -d                          # MQTT-broker (Mosquitto), of: python mqtt_broker.py
cd backend && uvicorn main:app --reload       # backend + dashboard op :8000
cd simulator && python simulator.py           # simulator
cd frontend && npm install && npm run dev     # optioneel: dashboard met live herladen op :3000
```

### 9.3 De AI opnieuw trainen

De getrainde modellen zitten al in `ai/`. Opnieuw trainen is enkel nodig na een wijziging aan de data of de features.

```bash
cd real_data_prototype/GramIQ_RealData/ai
pip install -r requirements.txt     # scikit-learn, enkel nodig om te trainen
python genereer_dataset.py          # ±9 min: 3 jaar weegschaalmetingen + vraagprofiel
python train_model.py               # ±1 min: AI 1
python bestelmodel.py               # ±7 min: AI 2
python draagbaar_model.py --controleer
cd .. && python -m pytest           # regressie- en kwaliteitstests
```

### 9.4 Problemen oplossen

| Wat je ziet | Oplossing |
|---|---|
| *Python is niet gevonden* | Python 3.10+ installeren via python.org en *Add to PATH* aanvinken |
| Installeren mislukt | Internetverbinding controleren; `python start.py --opnieuw` |
| Dashboard blijft op *Wachten op metingen* | De simulator heeft enkele seconden nodig om de week voor te bereiden |
| Je ziet tomaten, appels of bananen | Dan draait de oude versie (v2). De huidige versie toont broccoli, lotuswortel, aubergine en groene paprika in 2023 |
| `permission denied: ./start.sh` | `sh start.sh` of eenmalig `chmod +x start.sh` |

---

## 10. Kwaliteit en testen

| Soort test | Waar | Wat |
|---|---|---|
| Functioneel en security | `tests/test_validatie.py`, `test_beveiliging.py`, `test_login.py`, `test_mqtt_broker.py` | Invoercontrole, login, rate limit, headers, rechten op de broker |
| Menselijk toezicht en beheer | `tests/test_toezicht_beheer.py` | Bestelling bevestigen, redenen, beheerderscode, logboek |
| Regressie | `tests/test_regressie.py` + `regressie_snapshot.json` | De AI-uitvoer verandert niet onbedoeld, en het model blijft beter dan de simpele regel |
| AI-Ops en onderhoud | `tests/test_aiops.py`, `test_onderhoud.py` | Evaluatie van voorspellingen, alarmen, back-up en bewaartermijn (herstel wordt nog niet automatisch getest) |
| Performantie | `tests/test_performance.py`, `belastingstest.py` | Verwerkingssnelheid en belasting met veel weegschalen |

```bash
cd real_data_prototype/GramIQ_RealData
python -m pytest                    # alle tests behalve de performantietests (170)
python -m pytest -m performance     # performantietests (9)
```

Bij elke push draait GitHub Actions (`.github/workflows/tests.yml`) de tests, de performantietests, een
kwetsbaarheidsscan van de pakketten (pip-audit, npm audit) en een statische securityscan (bandit). Een rode
build betekent: niet uitrollen. Het volledige testplan staat in [productie/TESTPLAN.md](../productie/TESTPLAN.md).

---

## 11. Van prototype naar productie

Het prototype is klaargemaakt voor een pilot in één filiaal. Kort samengevat:

| Domein | Wat er klaar is |
|---|---|
| **Beveiliging** | MQTT met login, TLS en rechten per weegschaal; strikte invoercontrole; login op dashboard en API; rate limit; beveiligingsheaders; productiemodus die weigert te starten als een instelling onveilig is |
| **Infrastructuur** | Docker Compose voor de winkel-pc (`deploy/`): Mosquitto, backend, Caddy voor HTTPS en een nachtelijke back-up |
| **AI-Ops** | Elke voorspelling wordt achteraf getoetst aan wat er echt gebeurde; waarschuwing of alarm bij te grote fout, te veel geweigerde berichten of een stille weegschaal; weekrapport |
| **Onderhoud** | `ops/onderhoud.py`: back-up, herstel, opruimen volgens bewaartermijn, integriteitscontrole, AI-Ops-rapport |
| **Regelgeving** | Analyse van AVG en AI Act, menselijk toezicht op de bestelling, geen persoonsgegevens |
| **Organisatie** | SLA, RACI, incidentprocedure, gebruikershandleiding, acceptatietest |

Wat nog moet gebeuren vóór de livegang (echte weegschalen kiezen en kalibreren, hertrainen op eigen
kassadata, pentest, opleiding, …) staat met de go/no-go-criteria in [productie/README.md](../productie/README.md).

---

## 12. Beperkingen en volgende stappen

### 12.1 Beperkingen

- **De weegschalen zijn gesimuleerd.** Het gedrag is realistisch gemodelleerd, maar nog niet getoetst aan echte hardware.
- **Eén supermarkt, één land.** De modellen zijn getraind op een Chinese supermarkt (prijzen in yuan). Voor een
  ander filiaal moet opnieuw getraind worden op eigen kassadata.
- **Aangenomen productgegevens.** Stukgewicht en capaciteit van een bak staan niet in de data.
- **Feestdagen en promoties** zitten niet expliciet in de modellen; drukke uitzonderingsdagen zijn de bekende zwakte.
- **Geen restvoorraad** in het bestelvoorstel: het model gaat ervan uit dat elke dag met een lege voorraad begint.
- **Klant pakt vóór het afrekenen.** De weegschaal ziet een aankoop 2–15 minuten vroeger dan de kassa; in de
  simulatie is dat een aanname.

### 12.2 Volgende stappen

1. Testopstelling met 2–3 echte weegschalen; kalibratie en firmware volgens het contract in
   [productie/TECHNISCH.md](../productie/TECHNISCH.md#firmware-contract-weegschaal--backend).
2. Koppeling met de echte kassa-export en hertrainen op eigen data.
3. Feestdagen, promoties en restvoorraad toevoegen aan het bestelmodel.
4. Pilot in één filiaal, met acceptatietest door de medewerkers.
5. Later: meldingen op gsm of smartwatch, vergelijking tussen winkels, verschil tussen verkocht en verdwenen
   gewicht (verspilling of diefstal).

---

## 13. Projectstructuur

```text
Ai_Business_prototype/
├── start.py · start.bat · start.sh     Alles installeren en opstarten
├── requirements.txt                    Pakketten voor de demo (zonder scikit-learn)
├── README.md                           Startpunt: proberen, opstarten, testen
├── documentatie/                       Dit document
├── productie/                          Dossier POC → MVP (test, infra, SLA, AVG, AI Act, …)
├── docs/                               3D-demo en spel (GitHub Pages)
├── presentatie/                        Video's, demoscript en materiaal practicum 1
├── .github/workflows/tests.yml         CI: tests en kwetsbaarheidsscans
├── GramIQ_Project_v2_Met_Dashboard/    Vorige versie, op verzonnen kassadata
└── real_data_prototype/
    ├── archive (1)/                    Ruwe Kaggle-dataset (annex1–4)
    └── GramIQ_RealData/                HUIDIGE VERSIE
        ├── ai/                         Data inlezen, weegschaalmodel, features, training, modellen
        ├── backend/                    FastAPI, validatie, database, AI-Ops, beveiliging, config
        ├── frontend/                   React-dashboard (src/) en gebouwde versie (dist/)
        ├── simulator/                  Echte verkopen als weegschaalmetingen over MQTT
        ├── mqtt_broker.py              Mini-broker voor de demo
        ├── ops/onderhoud.py            Back-up, herstel, opruimen, rapport
        ├── deploy/                     Docker, Mosquitto, Caddy, scripts voor de winkel-pc
        ├── tests/                      Geautomatiseerde tests
        ├── data/                       Dataset, vraagprofiel, database, logs
        ├── README.md                   Technische uitleg van deze versie
        └── UITLEG_DASHBOARD.md         Elk getal op het dashboard uitgelegd
```

### 13.1 Versies

| Versie | Map | Verschil |
|---|---|---|
| v2 | `GramIQ_Project_v2_Met_Dashboard/` | Eerste volledige keten met dashboard; klanten uit verzonnen kassadata (tomaten, appels, bananen); alleen AI 1 |
| Echte data | `real_data_prototype/GramIQ_RealData/` | Klanten uit 878.503 echte verkopen, vraagprofiel, AI 2 (bestelvoorstel), AI-lab, draagbare modellen |
| MVP | idem | Beveiliging, AI-Ops, menselijk toezicht, beheer, tests, CI en productie-opstelling |

---

---

## 14. Architectuur in detail

Voor ontwikkelaars die willen weten wat er precies draait als GramIQ aan staat: welke processen en threads,
welke poorten en MQTT-topics, hoe één meting en één dashboardverzoek door de code reizen, welke modules elkaar
importeren, welke bestanden gelezen en geschreven worden, en waarom het zo gebouwd is. Het grote plaatje staat
in [hoofdstuk 3](#3-architectuur); dit hoofdstuk gaat
een niveau dieper. Paden zonder map ervoor zijn relatief tegenover `real_data_prototype/GramIQ_RealData/`.

### 14.1 Processen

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
Alle opties staan in [hoofdstuk 21](#21-opstarten-en-simulatie).

#### Threads in de backend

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

#### Opstartvolgorde van de backend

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

### 14.2 Poorten

| Poort | Wie luistert | Ingesteld met | Waar |
|---|---|---|---|
| 1883 | MQTT zonder TLS: `mqtt_broker.py` (enkel `127.0.0.1` en `::1`) of Mosquitto uit `docker-compose.yml` | `start.py --mqtt-poort`, `mqtt_broker.py --poort`, `MQTT_POORT` (backend), `simulator.py --poort` | demo |
| 8883 | MQTT over TLS: Mosquitto (`deploy/mosquitto/mosquitto.conf`) | standaard van `MQTT_POORT` in de backend als `MQTT_TLS` aan staat | productie |
| 8000 | HTTP: uvicorn met de backend | `start.py --poort`; is 8000 bezet, dan zoekt `start.py` een vrije poort, tot 20 hoger | demo; in productie enkel op het interne Docker-netwerk |
| 3000 | Vite-ontwikkelserver (`npm run dev`) | `frontend/vite.config.js` | ontwikkelen |
| 443, 80 | Caddy (HTTPS; 80 enkel om door te sturen) | `deploy/docker-compose.prod.yml` | productie |

### 14.3 MQTT-topics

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

### 14.4 De reis van één meting

Het overzicht in gewone taal staat in [3.3](#33-de-reis-van-één-meting).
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

### 14.5 De reis van een dashboardverzoek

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
`/api/producten` en `/api/wijzigingen?limiet=20` uit SQLite. Alle routes staan in [hoofdstuk 16](#16-rest-api-van-de-backend).

### 14.6 Twee manieren van schrijven naar de database

| Pad | Wat | Hoe |
|---|---|---|
| Via de wachtrij en `db-schrijver` | metingen, voorspellingen, `ai_evaluaties`, `bestel_evaluaties`, `geweigerde_berichten` | `bewaar_*()` zet een item in de wachtrij; `_schrijf_lus()` bundelt en schrijft (hoogstens ~1 s later). Bij afsluiten (`sluit()`) wordt de wachtrij eerst leeggeschreven, hoogstens 10 s |
| Rechtstreeks, met een korte verbinding (`Database.verbinding()`) | schema, `vul_standaard()`, nieuwe weegschaal, bevestigde bestelling, beheer (weegschalen, producten, `wijzigingen`) en alle leesopdrachten | Meteen gecommit |

Het schema en de tabellen staan in [hoofdstuk 17](#17-database).

### 14.7 Wat staat waar: geheugen of database

| In het geheugen van de backend (weg na een herstart) | In SQLite |
|---|---|
| `config` (kopie van weegschalen + producten, `herlaad_config()`) | weegschalen, producten |
| `historiek` (`BakHistoriek` per bak), `laatste_metingen`, `laatste_voorspel_minuut`, `huidige_dag` | metingen, voorspellingen |
| `MODEL`, `RAPPORT`, `PROFIELEN`, `BESTEL` (modellen, dagcijfers, cache) | – |
| `SESSIES`, de rate limiters voor verzoeken, foute logins en foute beheerderscodes | – |
| tellers van `AiMonitor` (ontvangen, geweigerd, drift, open voorspellingen, stille weegschalen) | `ai_evaluaties`, `bestel_evaluaties`, `geweigerde_berichten`, `bestellingen`, `wijzigingen` |

#### Na een herstart

`herstel_uit_database()` laadt per actieve, gekoppelde weegschaal alle metingen van de dag van de laatste meting
(`db.laatste_dag_metingen()`), speelt ze opnieuw door `BakHistoriek.voeg_toe()` en zet de laatste voorspelling
terug als die van dezelfde minuut is als de laatste meting. Sessies staan enkel in het geheugen: een herstart
meldt iedereen af (`beveiliging.Sessies`). De tellers van AI-Ops beginnen opnieuw bij nul.

### 14.8 Afhankelijkheden tussen modules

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
| `ai/genereer_dataset.py`, `train_model.py`, `vergelijk_sim_echt.py`, `visualiseer.py` | trainscripts, zie [hoofdstuk 18](#18-ai-modellen-data-weegschaalsimulatie-features-en-training) | zetten hun eigen map in `sys.path` |
| `simulator/simulator.py` | `echte_data`, `weegschaal_model` (uit `ai/`) | zet `../ai` in `sys.path` |
| `ops/onderhoud.py` | `database` (uit `backend/`); leest `ai/model_rapport.json` en `ai/bestel_rapport.json` als bestand | zet `../backend` in `sys.path` |
| `mqtt_broker.py`, `start.py` | niets uit de eigen code | – |
| `tests/` | zie [hoofdstuk 23.5](#235-conftestpy) | `conftest.py` zet `backend/`, `ai/`, `ops/`, `tests/` en de hoofdmap in `sys.path` |

Niets in `ai/` importeert iets uit `backend/`. De backend importeert `config` als `instellingen`, omdat
`config` in `main.py` de naam is van de weegschaalconfiguratie (`config = {}`).

Externe pakketten van de backend: FastAPI (met Starlette en Pydantic), uvicorn, paho-mqtt (versie 1.x), numpy
en pandas (`requirements.txt` in de hoofdmap). scikit-learn is enkel nodig om te trainen.

### 14.9 Bestanden die tijdens het draaien gelezen en geschreven worden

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

### 14.10 Omgevingsvariabelen: wie leest wat

De betekenis en de grenzen van elke backendinstelling staan in [hoofdstuk 15](#15-backend); hier staat wie welke
variabele leest.

| Variabele | Gelezen door | Standaard |
|---|---|---|
| `GRAMIQ_MODUS`, `GRAMIQ_DASHBOARD_GEBRUIKER`, `GRAMIQ_DASHBOARD_WACHTWOORD`, `GRAMIQ_BEHEER_WACHTWOORD`, `GRAMIQ_CORS_ORIGINS`, `GRAMIQ_DOCS`, `GRAMIQ_RATE_LIMIT`, `GRAMIQ_TIJDCONTROLE`, `GRAMIQ_MAX_GEWICHT_GRAM`, `GRAMIQ_ALARM_WEBHOOK`, `GRAMIQ_LOG_MAP` | backend (`config.laad()`) | zie [hoofdstuk 15](#15-backend) |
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

### 14.11 Demo- en productiemodus

`GRAMIQ_MODUS` kiest de modus (`config.laad()`); `start.py` zet hem niet, dus de demo is de standaard.

| | Demo (standaard) | Productie (`GRAMIQ_MODUS=productie`) |
|---|---|---|
| Opstarten | `python start.py` of handmatig | `deploy/docker-compose.prod.yml` (zie [hoofdstuk 22](#22-deploy-en-onderhoud)) |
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

### 14.12 Ontwerpkeuzes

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

---

## 15. Backend

Naslag voor ontwikkelaars die de kern van `backend/` willen begrijpen of aanpassen: wat er gebeurt bij het
opstarten, hoe één meting door de code loopt, het bestelvoorstel en de bevestiging door een medewerker, het
AI-lab, alle instellingen, de beveiliging van de HTTP-kant, de invoercontrole en AI-Ops. Paden zonder map
ervoor zijn relatief tegenover `real_data_prototype/GramIQ_RealData/`. Elke route staat uitgewerkt in
[hoofdstuk 16](#16-rest-api-van-de-backend), het databaseschema in [hoofdstuk 17](#17-database), de features en modellen in
[hoofdstuk 18](#18-ai-modellen-data-weegschaalsimulatie-features-en-training).

### 15.1 Bestanden

| Bestand | Verantwoordelijkheid |
|---|---|
| `backend/main.py` | Opstarten, globale toestand, MQTT-client, verwerking van metingen, voorspellen, bestelvoorstel, AI-lab, alle API-routes, serveert `frontend/dist` |
| `backend/config.py` | Alle instellingen uit omgevingsvariabelen, demo- of productiemodus, *fail closed*, logging |
| `backend/beveiliging.py` | Eén ASGI-middleware: rate limit, CSRF-controle, login (sessiecookie of HTTP Basic), beveiligingsheaders, docs uit; plus de beheerderscode |
| `backend/validatie.py` | Regels voor een geldig weegschaalbericht en de weigerredenen |
| `backend/aiops.py` | Voorspellingen achteraf toetsen, alarmen, webhook |
| `backend/database.py` | SQLite en de schrijfthread, zie [hoofdstuk 17](#17-database) |
| `ai/features.py` | Ruisfilter en features (`BakHistoriek`), gedeeld met de training, zie [hoofdstuk 18](#18-ai-modellen-data-weegschaalsimulatie-features-en-training) |

### 15.2 Opstarten

Er is geen aparte startfunctie: alles gebeurt bij het importeren van `main.py` (dus als uvicorn `main:app`
laadt), in deze volgorde.

1. `ai/` wordt aan `sys.path` toegevoegd; `VERSIE = "1.0.0-mvp"`.
2. `INST = instellingen.laad()` (`config.py`). In productiemodus met een onveilige instelling gooit dit
   `OngeldigeInstelling` en start de backend niet (zie [Fail closed](#fail-closed-in-productiemodus)).
3. `log = instellingen.stel_logging_in(INST)`. In demomodus wordt elk probleem uit `INST.problemen()`
   gelogd als `(demo) niet geschikt voor productie: …`.
4. `app = FastAPI(title="GramIQ backend", version=VERSIE, lifespan=levensloop)`. Als `INST.cors_origins`
   niet leeg is, komt er een `CORSMiddleware` bij; daarna `BeveiligingsMiddleware` (als laatste toegevoegd,
   dus de buitenste laag). Een eigen handler voor `RequestValidationError` geeft 422 zonder de ingestuurde
   waarde terug te sturen: `{"detail": [{"veld": "body.besteld_kg", "fout": "..."}]}`.
5. **Leeg-model**: `laad_pakket("model_leeg", AI_MAP)` geeft `MODEL` en `MODEL_BRON` (bv.
   `model_leeg.json (draagbaar)`), daarna `RAPPORT` uit `ai/model_rapport.json`. Mislukt dat, dan is
   `MODEL = None` en rekent de backend met de simpele regel (zie [`voorspel()`](#voorspelf)).
6. **Vraagprofiel**: `PROFIELEN = laad_vraagprofiel()` leest `data/vraagprofiel.json` (`{}` als het
   bestand ontbreekt).
7. **Bestelmodel**: `import bestelmodel, echte_data`, `laad_pakket("model_bestelling", AI_MAP)`,
   `ai/bestel_rapport.json`, en `bestelmodel.bouw_features()` met index `(item_code, datum)`. Alles komt
   in de dict `BESTEL` (`model`, `bron`, `rapport`, `features`, `cache`). Mislukt één stap (bv. de
   kassadata ontbreekt), dan is `BESTEL = None` en zijn het bestelvoorstel en de bestel-evaluatie uit.
8. **Database**: `db = Database()` (pad uit `GRAMIQ_DB`, standaard `data/gramiq.db`; start de
   schrijfthread). `db.vul_standaard(PRODUCTEN, PRODUCT_CODE)` vult producten en weegschalen 01–04 bij een
   lege database; `db.vul_kassa_codes(PRODUCTEN)` vult ontbrekende kassacodes aan. `atexit` roept
   `db.sluit()` op.
9. **AI-Ops**: `MONITOR = AiMonitor(db, ...)` met als referentie `RAPPORT["Test (jan-jun 2023)"]` en
   `BESTEL["rapport"]["test (jan-jun 2023)"]["alle_producten"]`, en `INST.alarm_webhook`.
10. **Herstel**: onder `lock` zet `herstel_uit_database()` de toestand van na een herstart terug
    (zie [Herstel na een herstart](#herstel-na-een-herstart)).
11. **Threads**: tenzij `GRAMIQ_GEEN_MQTT=1` starten `start_mqtt` en `aiops_lus` als daemon-thread.
    De tests zetten `GRAMIQ_GEEN_MQTT=1` (`tests/conftest.py`).
12. `START_TIJD` (voor `uptime_s` in `/api/health`), daarna de routes, en als laatste het dashboard
    (zie [Dashboard serveren](#158-dashboard-serveren)).

Bij het afsluiten roept `levensloop()` `db.sluit()` op: de schrijfthread schrijft de wachtrij leeg.

#### Threads

| Thread | Gestart door | Wat |
|---|---|---|
| MQTT | `start_mqtt()`, bij het opstarten | `loop_forever()` van paho-mqtt; elk bericht gaat naar `on_message()` |
| AI-Ops | `aiops_lus()`, bij het opstarten | Wacht 60 s, roept `MONITOR.rapport()` op, opnieuw; zo komt een alarm ook als niemand kijkt |
| `db-schrijver` | `Database()` | Bundelt metingen, voorspellingen en evaluaties en schrijft ze weg ([hoofdstuk 17](#17-database)) |
| bestel-evaluatie | `verwerk()`, bij de eerste meting van een nieuwe dag | `evalueer_bestelling(vorige datum)` |
| webhook | `AiMonitor._meld_overgang()` | POST naar `GRAMIQ_ALARM_WEBHOOK` |

De routes zijn gewone `def`-functies; FastAPI voert ze uit in zijn threadpool. Gedeelde toestand wordt
daarom beschermd met `lock`.

#### Globale toestand in `main.py`

| Naam | Inhoud |
|---|---|
| `INST` | `config.Instellingen`; de middleware leest dit per verzoek |
| `MODEL`, `MODEL_BRON`, `RAPPORT` | Leeg-model, waar het vandaan kwam, `model_rapport.json` |
| `PROFIELEN` | Vraagprofiel per bak (`01`–`04`) |
| `BESTEL` | Bestelmodel, rapport, dagfeatures, `cache` met berekende voorstellen; `producten` na de eerste `/api/lab/producten` |
| `db`, `MONITOR` | `Database` en `AiMonitor` (elk met eigen thread of lock) |
| `lock` | `threading.Lock` rond de vijf variabelen hieronder |
| `config` | `weegschaal_id` → rij uit `db.weegschaal_config()`: product, tarra, `actief`, `ai_code`, `kassa_code` |
| `historiek` | `bak_id` → `BakHistoriek` (ruisfilter, verbruik, features) |
| `laatste_metingen` | `bak_id` → de dict die `GET /api/bakken` teruggeeft |
| `laatste_voorspel_minuut` | `bak_id` → minuutnummer van de laatste voorspelling |
| `huidige_dag` | `{"datum": "JJJJ-MM-DD"}` van de laatste meting, om een dagwissel te zien |
| `MQTT_STATUS` | `verbonden`, `broker`, `berichten` (elk ontvangen MQTT-bericht, ook geweigerde) |

### 15.3 MQTT-client

`start_mqtt()` maakt één client voor de hele backend.

| Instelling | Waarde in de code |
|---|---|
| Client-id | `gramiq-backend-<pid>` |
| Broker | `INST.mqtt_host`:`INST.mqtt_poort` |
| Login | `username_pw_set(MQTT_GEBRUIKER, MQTT_WACHTWOORD)` als `MQTT_GEBRUIKER` ingevuld is |
| TLS | als `MQTT_TLS` aan staat: `tls_set(ca_certs=MQTT_CA, cert_reqs=ssl.CERT_REQUIRED, tls_version=ssl.PROTOCOL_TLS_CLIENT)`; zonder `MQTT_CA` de CA's van het systeem |
| Verbinden | `connect_async(host, poort, 60)` en `loop_forever(retry_first_connection=True)`: blijft proberen tot de broker er is |
| Herverbinden | `reconnect_delay_set(min_delay=1, max_delay=10)` |
| Topic | `gramiq/weegschaal/+`, opnieuw geabonneerd in `on_connect()` na elke (her)verbinding |

| Callback | Wat |
|---|---|
| `on_connect(rc=0)` | `MQTT_STATUS["verbonden"] = True`, abonneren, log `MQTT verbonden met …` |
| `on_connect(rc≠0)` | Foutlog `MQTT-broker weigert de verbinding (code …)`; bij code 4 of 5 met `: login fout` |
| `on_disconnect()` | Waarschuwing `MQTT-verbinding verbroken, opnieuw proberen ...` (als er een verbinding was), `verbonden = False` |
| `on_message()` | `MQTT_STATUS["berichten"] += 1`, dan `verwerk_bericht(msg.topic, msg.payload)` |

**Bij uitval.** Valt de broker weg, dan probeert paho-mqtt zelf opnieuw te verbinden, met 1 tot 10 s
tussen de pogingen; na het herverbinden wordt opnieuw geabonneerd. Ook bij een geweigerde login blijft de
client het opnieuw proberen en logt hij elke weigering. Zolang er geen verbinding is, geeft
`GET /api/health` 503 met `"mqtt": false`; het dashboard toont de laatst bekende toestand. Een fout bij
`connect_async()` of `loop_forever()` wordt gelogd als `Kan niet verbinden met MQTT: …`.

### 15.4 Verwerking van één meting

```mermaid
flowchart TD
    A["on_message()"] --> B["verwerk_bericht()"]
    B --> C{"validatie.valideer()"}
    C -- "OngeldigBericht" --> X["MONITOR.bericht_geweigerd(reden)"]
    C -- "Meting" --> D{"bak in config?"}
    D -- "nee" --> E["registreer_onbekende_weegschaal(), stop"]
    D -- "ja" --> F{"actief en product gekoppeld?"}
    F -- "nee" --> G["stop"]
    F -- "ja" --> H{"> 60 s terug in de tijd?"}
    H -- "productie" --> X
    H -- "demo: nieuwe BakHistoriek" --> I
    H -- "nee" --> I["tarra eraf, ruisfilter, verbruik"]
    I --> J["dashboard_info(), bewaar_meting()"]
    J --> K{"nieuwe minuut?"}
    K -- "ja" --> L["features(), voorspel(), bewaar_voorspelling(), MONITOR.voorspelling()"]
    K -- "nee" --> M
    L --> M["bepaal_status(), MONITOR.meting()"]
```

#### `verwerk_bericht(topic, payload) -> bool`

Het enige ingangspunt voor MQTT-berichten. Roept `valideer()` op met de grenzen uit `INST`
(`min_gewicht_gram`, `max_gewicht_gram`, `max_bericht_bytes`, `max_toekomst_s`, `max_verleden_s`) en
`nu=datetime.now()` als `INST.tijdcontrole` aan staat, anders `nu=None`. Daarna `verwerk(m)`. Geeft
`True` als het bericht aanvaard werd en gooit **nooit** een fout:

- `OngeldigBericht` → `MONITOR.bericht_geweigerd(e.reden, topic)` en een debuglog;
- elke andere fout → `MONITOR.bericht_geweigerd("interne_fout", topic)` en `log.exception(...)`.

#### `verwerk(m: Meting)`

Alles gebeurt onder `lock`. `t = _ts(m.tijd)` is het tijdstip in seconden (naïeve lokale tijd).

1. **Koppeling.** Staat `bak_id` niet in `config`, dan eerst `herlaad_config()` (misschien net toegevoegd
   in de database).
2. **Nieuwe weegschaal.** Nog altijd onbekend: `db.registreer_onbekende_weegschaal(bak_id, timestamp)`
   (naam `Bak <id>`, zonder product), `herlaad_config()`, log
   `Nieuwe weegschaal … geregistreerd; koppel er nog een product aan.`,
   `MONITOR.bericht_ontvangen(bak_id, gekoppeld=False)`. De meting zelf wordt niet bewaard.
3. **Niet actief of geen product.** `MONITOR.bericht_ontvangen(bak_id, gekoppeld=False)` en stoppen.
4. **Klok achteruit.** Ligt `t` meer dan 60 s vóór de laatste meting van deze bak: in productiemodus
   `OngeldigBericht("tijdstip_achteruit")` (replay of fout); in demomodus wordt de `BakHistoriek`
   weggegooid (de simulator is herstart) en begint de bak opnieuw.
5. **Nieuwe historiek** indien nodig: `nieuwe_historiek(bak_id)` met het product uit de database
   (`product_van()`), `ai_code` als productcode en het vraagprofiel dat bij die `ai_code` hoort. Het
   profiel volgt dus het product, niet het nummer van de bak.
6. **Tarra en ruisfilter.** `h.voeg_toe(t, ruw - tarra_gram)`. In `BakHistoriek` (`ai/features.py`):
   - op een nieuwe kalenderdag begint de historiek opnieuw;
   - `gefilterd` = mediaan van de laatste `MEDIAAN_VENSTER = 7` metingen;
   - bij elke nieuwe minuut: een daling van minstens `MIN_AFNAME_GRAM = 50` g telt als verbruik, een
     kleinere daling als ruis; een stijging van minstens `max(1000, 0,1 × capaciteit)` gram is een
     bijvulling (`laatste_bijvulling_t`). Bijvullen telt nooit als verbruik.
7. `MONITOR.bericht_ontvangen(bak_id)`.
8. **Dashboard en opslag.** `dashboard_info()` (zie hieronder) werkt de dict in `laatste_metingen` bij;
   `db.bewaar_meting(...)` zet de meting in de schrijfwachtrij met ruw gewicht, gefilterd gewicht
   (afgerond op 0,1 g, nooit negatief), `pct_vol` en `stuks`.
9. **Dagwissel.** Is de datum van deze meting later dan `huidige_dag["datum"]`, dan start een thread met
   `evalueer_bestelling(vorige datum)`.
10. **Voorspelling**, één keer per minuut meettijd (`int(t // 60)` verschilt van
    `laatste_voorspel_minuut`):
    - `f = h.features()`; dat geeft `None` zolang er minder dan 10 minuten in de historiek zitten
      (`BakHistoriek.klaar()`), en dan is `voorspelling = None`;
    - anders `v = voorspel(f)`, aangevuld met `leeg_om` (`JJJJ-MM-DD UU:MM`), `leeg_vroegst` en
      `leeg_laatst` (`UU:MM`), berekend met `tel_open_minuten_op()` (enkel openingsuren
      `OPENING_UUR = 9` tot `SLUITING_UUR = 22` tellen), en `verbruik_g_per_min` = `verbruik_30`;
    - `db.bewaar_voorspelling(bak_id, "JJJJ-MM-DD UU:MM", v)` en `MONITOR.voorspelling(...)`.
11. **Status.** `bepaal_status(pct_vol, voorspelling["minuten"] of None)`, bij elke meting opnieuw.
12. `MONITOR.meting(bak_id, t, pct_vol, h.laatste_bijvulling_t)`.

#### `dashboard_info(bak_id, h, ruw, timestamp)`

Met `g = max(h.gefilterd, 0)` en de productgegevens uit `config`:

| Veld | Waarde |
|---|---|
| `bak_id`, `product`, `timestamp` | Nummer, productnaam, tijdstip van de meting |
| `gewicht_ruw_gram` | Zoals ontvangen (vóór tarra) |
| `gewicht_gram` | `round(g)` |
| `pct_vol` | `round(100 * g / capaciteit_gram, 1)` |
| `stuks` | `int(round(g / stuk_gewicht_gram))` |
| `capaciteit_gram` | Uit het product |

`verwerk()` voegt er `voorspelling` en `status` aan toe.

#### `voorspel(f)`

| | Leeg-model geladen en `f["product_code"]` niet `None` | Anders |
|---|---|---|
| Voorspelling | `MODEL["hoofd"].predict(...)`, begrensd tot 0–`MAX_HORIZON_MIN` (600) | `f["baseline_min"]` (gewicht ÷ verbruik) |
| Marge | `pas_marges_toe([m], MODEL["marges"])`: factoren per voorspellingsbereik uit `ai/model_leeg.json` | Geen: `minuten_min = minuten_max = minuten` |
| `methode` | `AI (gradient boosting)` | `baseline (gewicht / verbruik)` |

Daarna wordt alles begrensd tot 0–600, met `minuten_min ≤ minuten ≤ minuten_max`, en afgerond op 0,1.
Een product zonder `ai_code` (toegevoegd via beheer, met een kassacode die het model niet kent) krijgt
dus altijd de simpele regel.

#### `bepaal_status(pct, minuten)`

De eerste regel die klopt, wint. `minuten` is `None` als er nog geen voorspelling is.

| Code | Label op het dashboard | Voorwaarde |
|---|---|---|
| `leeg` | LEEG | `pct < 3` |
| `kritiek` | Nu bijvullen! | `minuten <= 15` of `pct < 10` |
| `laag` | Binnenkort bijvullen | `minuten <= 45` of `pct < 25` |
| `ok` | In orde | anders |

#### Herstel na een herstart

`herstel_uit_database()` doet voor elke actieve weegschaal met een product:

1. `db.laatste_dag_metingen(bak_id)`: alle metingen van de dag van de laatste meting;
2. een nieuwe `BakHistoriek` en elke meting opnieuw door `voeg_toe()` (met de huidige tarra), zodat
   filter en verbruik kloppen;
3. `dashboard_info()` voor de laatste meting;
4. de laatste voorspelling uit de database, maar enkel als ze van dezelfde minuut is als de laatste
   meting; anders `voorspelling = None` tot de volgende minuut;
5. `status`, en een log `Bak … hersteld uit database (… metingen van …)`.

Wat niet hersteld wordt: de tellers en open voorspellingen van `MONITOR`, `huidige_dag` en de sessies.

### 15.5 Bestelvoorstel en menselijk toezicht

#### `bestelvoorstel(item_code, datum) -> dict | None`

Het voorstel voor één product op één dag, zoals berekend om 4u 's ochtends: de features gebruiken enkel
verkopen tot en met gisteren en de inkoopprijs van die dag. Het resultaat wordt bewaard in
`BESTEL["cache"]` met sleutel `(item_code, datum)`. `None` als er geen featurerij is voor die sleutel.

| Veld | Berekening |
|---|---|
| `verwacht_kg` | `max(mediaanmodel, 0)` |
| `veilig_kg` | `max(kwantielmodel, verwacht)`; kwantiel = `BESTEL["model"]["kwantiel_niveau"]` (0,8) |
| `verlies_pct` | Uit de featurerij |
| `bestel_kg` | `bestelmodel.bestel_kg(veilig, verlies)` = veilig ÷ (1 − verlies/100) |
| `inkoopprijs_per_kg` | Inkoopprijs van die dag, of `None` |
| `kost` | `bestel_kg × inkoopprijs`, of `None` |
| `vorige_week_kg` | `lag7`, of `None` |

Bedragen in kg zijn afgerond op 0,1, prijzen op 0,01; `kost` wordt berekend met de niet-afgeronde
bestelling.

#### `GET /api/bestelling` → `get_bestelling()`

"Vandaag" is de datum van de meest recente meting over alle bakken (de simulatietijd). Per actieve bak
met een product én een `kassa_code` komt er een voorstel, met `product`, `verkocht_tot_nu_kg` (echte
verkopen van vandaag tot de laatste meting, zonder retours) en `bevestigd` (de bevestiging van vandaag of
`None`). Verder in het antwoord: `datum`, `tijd`, `kwantiel`, `test` (testresultaten uit
`bestel_rapport.json`) en `redenen`. Zonder bestelmodel: `{"beschikbaar": false}`.

#### `POST /api/bestelling/{bak_id}` → `bevestig_bestelling()`

GramIQ bestelt zelf niets: dit bewaart de beslissing van de medewerker naast het voorstel. Dezelfde dag
opnieuw bevestigen overschrijft de vorige keuze.

1. Body `BevestigIn`: `besteld_kg` (0–1000, geen NaN of oneindig) en `reden` (een code uit `REDENEN`
   of `null`); andere velden geven 422.
2. Geen bestelmodel → 503. Nog geen metingen → 409. Bak onbekend, niet actief, zonder product of zonder
   kassacode → 404. Geen voorstel voor vandaag → 404.
3. `besteld = round(besteld_kg, 1)`.
4. **Reden verplicht** als `afwijking_groot(voorstel, besteld)`:
   `abs(besteld - voorstel) > max(0.5, 0.1 * voorstel)`, dus meer dan 0,5 kg **en** meer dan 10% naast
   `bestel_kg`. Zonder reden: 422 `Je wijkt af van het voorstel (… kg): kies een reden`. Een reden bij
   een kleine afwijking mag en wordt ook bewaard.
5. `db.bevestig_bestelling(...)` en een logregel; het antwoord is de rij uit de tabel `bestellingen`.

De vaste lijst `REDENEN` (geen vrije tekst, zodat er geen namen of opmerkingen over collega's in komen):

| Code | Tekst |
|---|---|
| `feestdag_of_actie` | Feestdag, actie of evenement |
| `weer` | Weer |
| `voorraad_magazijn` | Nog voorraad in het magazijn |
| `levering` | Levering of leverancier |
| `kwaliteit` | Kwaliteit van het product |
| `ander` | Andere reden |

#### `evalueer_bestelling(datum)` en `verkocht_kg(item_code, datum)`

Bij de eerste meting van een nieuwe dag legt `evalueer_bestelling()` voor elke actieve bak met product en
kassacode het voorstel van de vorige dag naast de echte verkoop:
`MONITOR.bestelling_geevalueerd(datum, bak_id, verwacht_kg, veilig_kg, verkocht_kg)`. Fouten worden
gelogd, nooit doorgegeven.

`verkocht_kg()` telt de kg van alle transacties van dat product op die dag uit `echte_data.transacties()`,
zonder retours. In de demo is dat de kassadata van de dataset; in productie is dit het enige koppelpunt met
de kassa-export van de winkel (zie [productie/TECHNISCH.md](../productie/TECHNISCH.md#koppeling-met-de-kassa)).

### 15.6 Beheer

`PUT /api/weegschalen/{bak_id}` (`wijzig_weegschaal()`) en `POST /api/producten` (`nieuw_product()`)
hebben de dependency `beheer()`, die `controleer_beheer()` oproept (zie [Beheerderscode](#beheerderscode)).

- `wijzig_weegschaal()` verandert enkel de meegestuurde velden (`naam`, `product_id`, `tarra_gram`,
  `actief`; `product_id: null` = ontkoppelen), roept `herlaad_config()` op en schrijft een regel
  `weegschaal_gewijzigd` in de tabel `wijzigingen`. Verandert `product_id`, `tarra_gram` of `actief`, dan
  worden `historiek`, `laatste_metingen` en `laatste_voorspel_minuut` van die bak gewist: filter en
  voorspelling beginnen opnieuw bij de volgende meting.
- `nieuw_product()` geeft een nieuw product de `ai_code` van een getraind product als de `kassa_code`
  overeenkomt met een product uit `PRODUCTEN`, anders `None`. Een bestaande naam geeft 409. Logregel
  `product_toegevoegd`.

### 15.7 AI-lab

Zelf waarden invullen en de echte modellen laten rekenen. De parameters staan in [hoofdstuk 16](#16-rest-api-van-de-backend).

**`lab_leeg()`** (`GET /api/lab/leeg`) bouwt dezelfde 20 features op als de live verwerking, maar uit het
vraagprofiel in plaats van uit metingen:

- de bak moet in `PRODUCTEN` staan (01–04); stukgewicht en capaciteit komen uit `PRODUCTEN`, niet uit de
  database;
- de dag is `LAB_MAANDAG = datetime(2023, 6, 5)` plus `weekdag` dagen (0 = maandag); het uur wordt
  begrensd tot de openingsuren;
- gewicht = `min(kg × 1000, capaciteit × 1,2)`;
- verbruik over 10, 30, 60 en 120 minuten en de verkoop van vandaag tot nu = vraagprofiel × `drukte`; de
  weegschaal meet vanaf 8u;
- de profielfeatures komen uit `BakHistoriek._profiel_features()`, zoals live en tijdens het trainen;
- `voorspel(f)` en `bepaal_status()` zoals live; `verloop` is het verwachte gewicht om de 5 minuten
  volgens het vraagprofiel × `drukte`.

**`lab_producten()`** (`GET /api/lab/producten`) geeft de producten van het bestelmodel: de vier bakken
eerst, daarna volgens aantal verkoopdagen. Categorieën worden vertaald met `CATEGORIE_NL`; dubbele namen
krijgen `#2`, `#3`, …. De lijst wordt bewaard in `BESTEL["producten"]`.

**`lab_bestelling()`** (`GET /api/lab/bestelling`) geeft `bestelvoorstel()` voor één product en dag,
naast de echte verkoop, plus een reeks van 28 dagen (de gekozen dag en de 27 dagen ervoor).
`gezien_tijdens_training` is waar voor een dag vóór `echte_data.VAL_TOT` (`2023-01-01`): het bestelmodel
is getraind op training plus validatie.

### 15.8 Dashboard serveren

Bestaat `frontend/dist/index.html`, dan wordt `frontend/dist` als laatste gemount op `/`
(`StaticFiles(..., html=True)`), zodat dashboard en API op één adres draaien. Bestaat het niet, dan geeft
`GET /` hetzelfde als `/api/status`. De bestanden van het dashboard laden zonder login: ze bevatten geen
gegevens, die komen pas via de API.

### 15.9 Configuratie (`config.py`)

#### Omgevingsvariabelen

Gelezen door `config.laad()`:

| Variabele | Standaard | Betekenis | In productiemodus |
|---|---|---|---|
| `GRAMIQ_MODUS` | `demo` | `demo` of `productie`; een andere waarde geeft `OngeldigeInstelling` | `productie` |
| `GRAMIQ_DASHBOARD_GEBRUIKER` | leeg | Gebruikersnaam van de filiaallogin. De login staat aan als gebruiker én wachtwoord ingevuld zijn | Verplicht |
| `GRAMIQ_DASHBOARD_WACHTWOORD` | leeg | Wachtwoord van de filiaallogin | Verplicht, minstens 12 tekens |
| `GRAMIQ_BEHEER_WACHTWOORD` | leeg | Beheerderscode (header `X-GramIQ-Beheer`). Leeg in demo = beheer zonder code | Leeg = beheer uit (403). Ingevuld: minstens 12 tekens en niet gelijk aan het dashboardwachtwoord |
| `GRAMIQ_CORS_ORIGINS` | leeg | Komma-lijst van toegelaten origins; leeg = geen CORS-middleware | Mag geen `*` bevatten |
| `GRAMIQ_DOCS` | aan in demo, uit in productie | `/docs`, `/redoc` en `/openapi.json` tonen | Moet uit staan |
| `GRAMIQ_RATE_LIMIT` | `1200` | Verzoeken per minuut per IP-adres; `0` = uit | – |
| `GRAMIQ_TIJDCONTROLE` | uit in demo, aan in productie | Tijdstip van een meting vergelijken met de klok van de server | – (standaard aan) |
| `GRAMIQ_MAX_GEWICHT_GRAM` | `100000` | Grootste aanvaarde gewicht (geheel getal) | – |
| `GRAMIQ_BEWAAR_DAGEN` | `400` | Komt in `INST.bewaar_dagen`, maar de backend gebruikt het zelf niet: `ops/onderhoud.py opruimen` leest de variabele rechtstreeks | – |
| `GRAMIQ_ALARM_WEBHOOK` | leeg | URL die een POST krijgt bij een AI-Ops-alarm | Moet met `https://` beginnen. In demo mag ook `http://`; elk ander schema wordt in beide modi geweigerd |
| `GRAMIQ_LOG_MAP` | `data/logs` | Map voor `gramiq.log` | – |
| `MQTT_HOST` | `localhost` | Broker | – |
| `MQTT_POORT` | `8883` als `MQTT_TLS` aan staat, anders `1883` | Poort van de broker | – |
| `MQTT_GEBRUIKER` | leeg | Login bij de broker | Verplicht |
| `MQTT_WACHTWOORD` | leeg | Wachtwoord bij de broker | Verplicht |
| `MQTT_TLS` | uit in demo, aan in productie | Versleuteld verbinden | Moet aan staan |
| `MQTT_CA` | leeg | Pad naar het CA-certificaat van de broker; leeg = CA's van het systeem | – |

Elders gelezen door het backendproces:

| Variabele | Standaard | Waar | Betekenis |
|---|---|---|---|
| `GRAMIQ_LOG_NIVEAU` | `INFO` | `config.stel_logging_in()` | Logniveau; een onbekende naam geeft een `ValueError` bij het opstarten |
| `GRAMIQ_GEEN_MQTT` | niet gezet | `main.py` | `1` = geen MQTT- en AI-Ops-thread, en `/api/health` telt MQTT als in orde (tests) |
| `GRAMIQ_DB` | `data/gramiq.db` | `database.standaard_pad()` | Databasebestand |
| `GRAMIQ_DATA` | niet gezet | `ai/echte_data.py` | Map die als eerste doorzocht wordt naar `annex1`–`annex4.csv` |

`GRAMIQ_BACKUP_MAP` (enkel `ops/onderhoud.py`) staat in [hoofdstuk 22](#22-deploy-en-onderhoud);
de variabelen van de mini-broker en de simulator in [hoofdstuk 21](#21-opstarten-en-simulatie).

**Inlezen.** Aan/uit-variabelen (`_bool`) zijn waar voor `1`, `true`, `ja`, `yes`, `aan` of `on`
(hoofdletters maken niet uit); leeg of niet gezet = standaard; al de rest = uit. Getallen (`_int`) moeten
gehele getallen zijn, anders `OngeldigeInstelling("… moet een geheel getal zijn")`. Een lege waarde bij de
gebruikers, wachtwoorden, `GRAMIQ_ALARM_WEBHOOK`, `GRAMIQ_LOG_MAP` en `MQTT_CA` telt als niet ingevuld.

**Vaste waarden** (niet via de omgeving in te stellen, velden van `Instellingen`):

| Veld | Waarde | Betekenis |
|---|---|---|
| `max_toekomst_s` | `300` | Meting hoogstens 5 min in de toekomst (met tijdcontrole) |
| `max_verleden_s` | `24 * 3600` | Meting hoogstens 1 dag oud (met tijdcontrole) |
| `min_gewicht_gram` | `-1000.0` | Kleine negatieve waarden = tarra-drift, lager = defect |
| `max_bericht_bytes` | `2048` | Grootste MQTT-bericht |

#### Fail closed in productiemodus

`Instellingen.problemen()` geeft een lijst van wat ontbreekt voor een veilige installatie:

1. geen dashboardlogin, of een dashboardwachtwoord korter dan 12 tekens;
2. een beheerderscode korter dan 12 tekens, of gelijk aan het dashboardwachtwoord;
3. geen `MQTT_GEBRUIKER` of `MQTT_WACHTWOORD`;
4. `MQTT_TLS` uit;
5. `*` in `GRAMIQ_CORS_ORIGINS`;
6. `GRAMIQ_DOCS` aan.

`laad()` controleert eerst `GRAMIQ_MODUS` en het schema van `GRAMIQ_ALARM_WEBHOOK` (in beide modi). Is de
modus `productie` en is de lijst niet leeg, dan gooit `laad()` één `OngeldigeInstelling` met alle problemen
(`Productiemodus geweigerd, de installatie is niet veilig: …`). Omdat `main.py` `laad()` oproept bij het
importeren, start de backend dan niet. In demomodus worden dezelfde problemen enkel gelogd.

Productiemodus verandert ook het gedrag: tijdcontrole, TLS en poort 8883 staan standaard aan, docs
standaard uit, een meting die terug in de tijd gaat wordt geweigerd (`tijdstip_achteruit`), de sessiecookie
krijgt `Secure`, en zonder beheerderscode is beheer uit.

#### Logging

`stel_logging_in()` zet de logger `gramiq` op (de modules loggen via `gramiq.beveiliging` en
`gramiq.aiops`): een console-uitvoer met enkel de boodschap, en een roterend bestand `gramiq.log` in
`GRAMIQ_LOG_MAP` (5.000.000 bytes, 10 reservebestanden, UTF-8, met tijdstip, niveau en naam). Kan de map
niet aangemaakt worden, dan enkel de console.

### 15.10 Beveiliging van de HTTP-kant (`beveiliging.py`)

#### Volgorde per verzoek

`BeveiligingsMiddleware` is de buitenste laag. Voor elk HTTP-verzoek:

| Stap | Controle | Antwoord als het niet klopt |
|---|---|---|
| 1 | `/api/health` gaat meteen door: geen rate limit, geen login | – |
| 2 | Pad in `DOCS_PADEN` (`/docs`, `/redoc`, `/openapi.json`, `/docs/oauth2-redirect`) terwijl docs uit staan | 404 `{"detail":"Not Found"}` |
| 3 | Rate limit per IP-adres: `GRAMIQ_RATE_LIMIT` verzoeken per glijdend venster van 60 s | 429 `Te veel verzoeken, probeer zo opnieuw`, header `Retry-After: 60` |
| 4a | Schrijfverzoek (`POST`, `PUT`, `PATCH`, `DELETE`) van een andere herkomst (zie [CSRF](#csrf-en-herkomst)) | 403 `Enkel vanaf het dashboard zelf` |
| 4b | Schrijfverzoek zonder `Content-Type: application/json` | 415 `Enkel application/json` |
| 4c | Schrijfverzoek met `Content-Length` boven `MAX_BODY_BYTES` (8 × 1024) of `Transfer-Encoding: chunked` | 413 `Verzoek te groot` |
| 5 | Login voor alles onder `/api/` behalve `OPEN_API` (`/api/health`, `/api/sessie`, `/api/login`, `/api/logout`), en voor de docs | 401 `Login vereist`, bewust zonder `WWW-Authenticate` (geen pop-up van de browser) |
| 6 | Daarna de CORS-middleware (indien ingesteld) en de route | – |

In de route volgen nog: het JSON-formaat van de body (422), de beheerderscode op de beheerroutes (403 of
429; vóór de controle van de velden), de velden van de body (422 via `ongeldige_invoer()`), en de controles
van de route zelf.

#### Beveiligingsheaders

Op elk antwoord, ook op de weigeringen van de middleware:

| Header | Waarde |
|---|---|
| `X-Content-Type-Options` | `nosniff` |
| `X-Frame-Options` | `DENY` |
| `Referrer-Policy` | `no-referrer` |
| `Permissions-Policy` | `camera=(), microphone=(), geolocation=()` |
| `Cross-Origin-Opener-Policy` | `same-origin` |
| `Content-Security-Policy` | `CSP`: enkel eigen bronnen (`'self'`, plus `data:` voor afbeeldingen), `style-src` met `'unsafe-inline'` voor de inline stijlen van React, `frame-ancestors 'none'`. Op de docs-paden `CSP_DOCS`, die de scripts van Swagger UI van `cdn.jsdelivr.net` toelaat |
| `Cache-Control` | `no-store`, enkel onder `/api/` |

#### Login

Twee manieren, allebei gecontroleerd door `is_aangemeld()`. Staat er geen login ingesteld, dan is iedereen
aangemeld.

**Sessiecookie (het dashboard).** `GET /api/sessie` zegt of er een login nodig is en of je aangemeld bent;
de aanmeldpagina `frontend/src/Login.jsx` stuurt dan `POST /api/login` met `{"gebruiker", "wachtwoord"}`
(model `LoginIn`: hoogstens 100 en 200 tekens, geen andere velden). `main.login()`:

1. zonder ingestelde login: `{"aangemeld": true}`;
2. `controleer_aanmelding()`: na `LOGIN_MAX_FOUTEN` (10) foute pogingen in 60 s van hetzelfde IP-adres
   429, ook met het juiste wachtwoord; gebruiker en wachtwoord worden allebei vergeleken met
   `secrets.compare_digest`; fout = 401 `Gebruikersnaam of wachtwoord klopt niet` (dezelfde melding voor
   allebei), de fout wordt geteld en gelogd;
3. een eventuele oude sessie wordt beëindigd en er komt altijd een nieuw token (geen session fixation);
4. cookie `gramiq_sessie`: `Max-Age` 12 uur (`SESSIE_DUUR_S`), `HttpOnly`, `SameSite=Strict`, `Path=/`,
   `Secure` enkel in productiemodus.

`Sessies` houdt de sessies in het geheugen van het proces: enkel de SHA-256 van het token
(`secrets.token_urlsafe(32)`) met een vervaltijd die bij het aanmelden vastligt. Een token langer dan 100
tekens is nooit geldig; boven 5000 sessies worden de verlopen opgeruimd. `POST /api/logout` maakt de sessie
meteen ongeldig en wist de cookie. Een herstart van de backend meldt iedereen af. Krijgt het dashboard een
401, dan toont het opnieuw de aanmeldpagina.

**HTTP Basic (scripts en monitoring).** Een `Authorization: Basic …`-header met dezelfde filiaallogin.
`_basic_ok()` vergelijkt gebruiker en wachtwoord allebei in constante tijd; een kapotte header geeft 401,
nooit 500.

`/api/login` en `/api/logout` zijn schrijfverzoeken en vallen dus ook onder stap 4 (herkomst, JSON,
grootte).

#### Beheerderscode

`controleer_beheer()` voor `PUT /api/weegschalen/{bak_id}` en `POST /api/producten`, met de code uit de
header `X-GramIQ-Beheer`. Dit komt bovenop de login (least privilege: de filiaallogin leest en bevestigt
bestellingen, enkel de beheerder wijzigt de configuratie).

| Situatie | Resultaat |
|---|---|
| Geen `GRAMIQ_BEHEER_WACHTWOORD`, demomodus | Toegelaten |
| Geen `GRAMIQ_BEHEER_WACHTWOORD`, productiemodus | 403 `Beheer is uitgeschakeld: stel GRAMIQ_BEHEER_WACHTWOORD in` |
| `BEHEER_MAX_FOUTEN` (10) foute codes in 60 s van dit IP-adres | 429, ook met de juiste code |
| Code ontbreekt of is fout | 403 `Beheerderscode vereist of fout`; de fout wordt geteld en gelogd |

#### CSRF en herkomst

De browser stuurt een cookie of Basic-login ook mee vanaf een andere website. Daarom aanvaardt
`_zelfde_herkomst()` een schrijfverzoek enkel als:

- `Sec-Fetch-Site` ontbreekt of `same-origin` of `none` is, **en**
- `Origin` ontbreekt, of (zonder het schema) gelijk is aan `X-Forwarded-Host` of, zonder die header,
  `Host`. `Origin: null` wordt altijd geweigerd.

Samen met *enkel JSON* (een HTML-formulier op een andere site kan geen JSON sturen) en `SameSite=Strict`
op de cookie. Achter een reverse proxy moet uvicorn met `--proxy-headers` draaien, anders deelt iedereen
één IP-adres voor de rate limits.

#### CORS

Enkel als `GRAMIQ_CORS_ORIGINS` gezet is: `CORSMiddleware` met die origins, `allow_methods=["GET"]`,
`allow_headers=["Authorization"]` en `allow_credentials=True`. Het dashboard zelf draait op hetzelfde adres
en heeft geen CORS nodig. Let op: de CORS-middleware zit binnen `BeveiligingsMiddleware`, dus met een login
krijgt een CORS-preflight (`OPTIONS`, zonder login) 401.

### 15.11 Invoercontrole (`validatie.py`)

`valideer(topic, payload, ...) -> Meting` controleert één bericht in deze volgorde en gooit bij de eerste
fout `OngeldigBericht(reden, detail)`. `reden` is een vaste code voor tellingen en alarmen; `detail` komt
enkel in de log.

Een geldig bericht:

```json
{"bak_id": "07", "gewicht_gram": 5234.5, "timestamp": "2026-12-04 14:03:20"}
```

| Reden | Wanneer |
|---|---|
| `te_groot` | Het bericht is groter dan `max_bytes` (2048) |
| `geen_json` | Geen geldige UTF-8 of geen geldige JSON |
| `geen_object` | De JSON is geen object (een lijst, getal, `null`, …) |
| `bak_id_ongeldig` | `bak_id` ontbreekt, is `true`/`false`, geen tekst of geheel getal, of na het wegknippen van spaties geen 1 tot 3 cijfers |
| `topic_ongeldig` | Het topic begint niet met `gramiq/weegschaal/` |
| `topic_bak_verschilt` | Het laatste deel van het topic is geen 1 tot 3 cijfers, of verschilt van `bak_id` (een weegschaal mag enkel over haar eigen bak berichten) |
| `gewicht_geen_getal` | `gewicht_gram` ontbreekt, is `true`/`false`, tekst, `null` of een lijst |
| `gewicht_niet_eindig` | `NaN` of oneindig |
| `gewicht_buiten_bereik` | Kleiner dan `min_gewicht` (−1000) of groter dan `max_gewicht` (`GRAMIQ_MAX_GEWICHT_GRAM`, standaard 100000) |
| `tijdstip_ongeldig` | `timestamp` ontbreekt, is geen tekst, niet exact `JJJJ-MM-DD UU:MM:SS`, of geen bestaande datum en tijd (bv. `2023-02-29 10:00:00`) |
| `tijdstip_toekomst` | Met tijdcontrole: meer dan `max_toekomst_s` (300 s) na de klok van de server |
| `tijdstip_te_oud` | Met tijdcontrole: meer dan `max_verleden_s` (24 × 3600 s) vóór de klok van de server |

Twee redenen komen uit `main.py`, niet uit `valideer()`:

| Reden | Wanneer |
|---|---|
| `tijdstip_achteruit` | Productiemodus: meer dan 60 s vóór de laatste meting van die bak (`verwerk()`) |
| `interne_fout` | Elke andere fout tijdens het controleren of verwerken (`verwerk_bericht()`) |

Meer details:

- `bak_id` wordt aangevuld tot minstens 2 cijfers (`zfill(2)`): `7` en `"07"` zijn dezelfde bak, `"007"`
  is een andere.
- Met `topic=None` (rechtstreekse aanroep, tests) wordt het topic niet vergeleken; een `dict` als
  `payload` slaat de controle op grootte en JSON over.
- Het resultaat is een `Meting` (`bak_id`, `gewicht_gram` als `float`, `timestamp`, `tijd` als
  `datetime`).
- Een geweigerd bericht verandert niets aan de toestand. `MONITOR.bericht_geweigerd()` telt de reden en
  bewaart per minuut de reden en het topic, nooit de inhoud; een topic dat niet de vorm
  `gramiq/weegschaal/<1-3 cijfers>` heeft, wordt bewaard als `(ander topic)`.

### 15.12 AI-Ops (`aiops.py`)

`AiMonitor` meet live, met de echte uitkomst, hoe goed de voorspellingen waren. De procesuitleg (wat je
doet bij een alarm, wanneer hertrainen) staat in [productie/AIOPS.md](../productie/AIOPS.md); hier staat
hoe de code het berekent.

#### Wat `main.py` doorgeeft

| Methode | Opgeroepen in | Doet |
|---|---|---|
| `bericht_ontvangen(bak_id, gekoppeld)` | `verwerk()` | Telt aanvaarde berichten; enkel voor gekoppelde weegschalen wordt het tijdstip (echte klok) bijgehouden voor *stil gevallen* |
| `bericht_geweigerd(reden, topic)` | `verwerk_bericht()` | Telt per reden en bewaart in `geweigerde_berichten` |
| `voorspelling(...)` | `verwerk()`, één keer per minuut | Drifttellers; bij een bak onder `LAAG_PCT` (25%) die niet al leeg was, komt de voorspelling in een lijst open voorspellingen (hoogstens 2000 per bak) |
| `meting(bak_id, t, pct, laatste_bijvulling_t)` | `verwerk()`, na elke meting | Beslist of de open voorspellingen getoetst, gecensureerd of *zeker gemist* zijn |
| `bestelling_geevalueerd(...)` | `evalueer_bestelling()` | Bewaart `volstond = veilig_kg >= verkocht_kg` in `bestel_evaluaties` |

#### "Wanneer is de bak leeg?" toetsen

Bij elke meting, in deze volgorde (`meting()`):

1. **Nieuwe dag**: zijn de open voorspellingen van een andere dag, dan zijn ze gecensureerd (uitkomst
   onbekend) en vallen ze weg.
2. **Bijgevuld** (een nieuwe `laatste_bijvulling_t`): was de bak niet leeg, dan telt elke open voorspelling
   waarvan de bovengrens van de marge meer dan 2 minuten vóór de bijvulling lag
   (`hi_t + 60 < bijvulling - 60`) als **zeker gemist**: de AI riep te vroeg *leeg*. Daarna zijn alle open
   voorspellingen gecensureerd.
3. Vanaf `WEER_VOL_PCT` (10%) kan de bak opnieuw *leeg raken*.
4. **Echt leeg** (onder `LEEG_PCT`, 3%): voor elke open voorspelling berekent `_fout()` de afstand tussen
   het voorspelde en het echte moment in **open minuten** (`open_minuten_tussen()`, de nacht telt niet),
   voor het model en voor de simpele regel, en of het echte moment binnen de marge viel (met 60 s speling
   aan beide kanten). De rijen gaan naar `ai_evaluaties`.

#### Rapport en drempels

`rapport()` draait elke 60 s in `aiops_lus()` en bij elke `GET /api/aiops`. De fout, de bestelling en het
menselijk toezicht komen uit de database, over een venster van `VENSTER_DAGEN` (7) dagen terug vanaf de
laatste evaluatie (tijd van de data). De datakwaliteit en de drift zijn tellers in het geheugen sinds de
start van de backend.

| Onderdeel | Pas een oordeel vanaf | Waarschuwing | Alarm |
|---|---|---|---|
| Leeg-model | `n >= 30` (`MIN_WAARNEMINGEN`), `leeg_momenten >= 5` (`MIN_LEEG_MOMENTEN`) en een referentie | fout `> 1,2 ×` referentie, of dekking `< 0,75` | fout `> 1,5 ×` referentie, dekking `< 0,65`, of fout model `>=` fout simpele regel |
| Bestelling | `dagen >= 7` (`MIN_DAGEN`) | `volstond < 0,70` | `volstond < 0,60` |
| Datakwaliteit | altijd | meer dan 20% van de voorspellingen op een dag die minstens 2× drukker is dan normaal (vanaf 100 voorspellingen) | meer dan 5% geweigerd (vanaf 100 berichten), of een gekoppelde weegschaal die al meer dan `STIL_NA_S` (120 s, echte tijd) niets stuurde |
| Menselijk toezicht | `bevestigd >= 14` (`MIN_BEVESTIGD`) | meer dan de helft van de voorstellen aangepast (> 0,5 kg én > 10%) | – |

Zonder genoeg waarnemingen is de status `onvoldoende_data`, wat even zwaar weegt als `ok`. De referenties
komen uit de testrapporten: `MAE_model_bak_laag`, `MAE_baseline_bak_laag` en `dekking_marge` uit
`ai/model_rapport.json`, `genoeg_met_bestelling` en `MAE_model_kg` uit `ai/bestel_rapport.json`. De
drift telt ook voorspellingen die afgekapt zijn op de horizon (600 min) en dagen die veel rustiger zijn
dan normaal (`drukte <= 0.4`); die geven geen status.

De totale status is de zwaarste van de vier (`NIVEAU`: `ok` en `onvoldoende_data` 0, `waarschuwing` 1,
`alarm` 2). Bij elke stijging ten opzichte van het vorige rapport logt `_meld_overgang()` een WARNING
`AI-Ops status … -> …` met de alarmen. Enkel als de nieuwe status `alarm` is en `GRAMIQ_ALARM_WEBHOOK`
ingesteld is, stuurt een aparte thread een POST met `{"text": "GramIQ AI-Ops alarm: …"}`
(`Content-Type: application/json`, time-out 5 s); een mislukte webhook wordt enkel gelogd.

Het antwoord van `rapport()` (en dus van `GET /api/aiops`) heeft de onderdelen `status`, `venster_dagen`,
`alarmen`, `leeg_model`, `bestelmodel`, `menselijk_toezicht`, `datakwaliteit` en `drift`; zie
[hoofdstuk 16](#16-rest-api-van-de-backend).

#### Weekrapport

`python ops/onderhoud.py rapport [--dagen 7]` leest dezelfde samenvattingen uit de database (kan terwijl de
backend draait), toont ze naast de testcijfers, en somt de geweigerde berichten per reden op. Exitcode 1
(`ALARM: plan hertrainen`) als er minstens 30 voorspellingen getoetst zijn met een fout boven 1,5 × de
testfout, of minstens 7 dagen met een bestelling die op minder dan 60% van de dagen volstond; anders 0.
Dat is een deel van de regels van `rapport()`: dekking, het minimum aantal leeg-momenten, de simpele regel,
de datakwaliteit en het menselijk toezicht tellen hier niet mee. Meer in
[hoofdstuk 22](#22-deploy-en-onderhoud).

### 15.13 Waar pas je wat aan?

| Je wil… | Plaats |
|---|---|
| de drempels van de status op het dashboard veranderen | `backend/main.py` → `bepaal_status()` |
| bepalen wanneer een reden verplicht is | `backend/main.py` → `afwijking_groot()` (en dezelfde grens in `database.py` → `bestelling_samenvatting()`) |
| een reden toevoegen aan de lijst | `backend/main.py` → `REDENEN` |
| een regel voor weegschaalberichten toevoegen | `backend/validatie.py` → `valideer()`, met een test in `tests/test_validatie.py` |
| een nieuwe instelling toevoegen | `backend/config.py` → `Instellingen` en `laad()`; voor een veiligheidseis ook `problemen()` |
| een route toevoegen | `backend/main.py`, vóór het mounten van het dashboard (dat moet de laatste route blijven) |
| AI-Ops-drempels bijstellen | `backend/aiops.py`: de constanten bovenaan, `_oordeel_leeg()`, `_oordeel_bestel()` en `rapport()` |

---

## 16. REST-API van de backend

Voor ontwikkelaars die het dashboard, een script of monitoring op de backend aansluiten. Je vindt hier
elke route van `backend/main.py` met parameters, antwoord en foutcodes, plus de algemene regels uit
`backend/beveiliging.py` en `backend/config.py` (login, CSRF, rate limit, `/docs`). De voorbeeldantwoorden
zijn echt opgehaald met een afgespeelde verkoopdag (2–3 juni 2023) en waar nodig ingekort met `…`.

Code: [`backend/main.py`](../real_data_prototype/GramIQ_RealData/backend/main.py) ·
[`backend/beveiliging.py`](../real_data_prototype/GramIQ_RealData/backend/beveiliging.py) ·
[`backend/config.py`](../real_data_prototype/GramIQ_RealData/backend/config.py).
De database achter de routes staat in [hoofdstuk 17](#17-database).

### 16.1 Overzicht

Basisadres in de demo: `http://127.0.0.1:8000` (`python start.py`; is 8000 bezet, dan kiest `start.py` een
volgende vrije poort). In productie: `https://<winkel-pc>` via Caddy.

| Methode en pad | Doel | Toegang |
|---|---|---|
| `GET /api/health` | Werkt alles? (monitoring) | open, geen rate limit |
| `GET /api/status` | Versie, modus, modellen, MQTT, simulatietijd | login |
| `GET /api/sessie` | Login nodig? Ben ik aangemeld? | open |
| `POST /api/login` | Aanmelden, zet de sessiecookie | open |
| `POST /api/logout` | Afmelden | open |
| `GET /api/bakken` | Huidige toestand en voorspelling per bak | login |
| `GET /api/historiek/{bak_id}` | Gewicht en voorspelling per minuut | login |
| `GET /api/metingen/{bak_id}` | Ruwe opgeslagen metingen | login |
| `GET /api/bestelling` | Bestelvoorstel van vandaag per bak | login |
| `POST /api/bestelling/{bak_id}` | Medewerker bevestigt of past de bestelling aan | login |
| `GET /api/lab/leeg` | AI-lab: wanneer is de bak leeg? | login |
| `GET /api/lab/producten` | AI-lab: producten van het bestelmodel | login |
| `GET /api/lab/bestelling` | AI-lab: bestelvoorstel op een gekozen dag | login |
| `GET /api/aiops` | Kwaliteit van de AI, datakwaliteit, drift, alarmen | login |
| `GET /api/weegschalen` | Alle weegschalen | login |
| `PUT /api/weegschalen/{bak_id}` | Weegschaal koppelen, hernoemen, tarra, (de)activeren | login + beheerderscode |
| `GET /api/producten` | Alle producten | login |
| `POST /api/producten` | Nieuw product | login + beheerderscode |
| `GET /api/wijzigingen` | Logboek van beheerwijzigingen | login |
| `GET /api/model` | Leeg-model: geladen? testrapport | login |
| `GET /api/database` | Aantallen en grootte van de database | login |
| `GET /docs`, `/redoc`, `/openapi.json` | Interactieve documentatie van FastAPI | enkel als docs aan staan; login |
| `GET /` en de rest | Het gebouwde dashboard (`frontend/dist`) | open |

"Login" betekent: enkel als er een login ingesteld is (zie hieronder). Zonder login (standaard in de demo)
is alles open. De beheerderscode is een tweede, aparte drempel.

### 16.2 Algemene regels

#### Volgorde van de controles

Elk verzoek gaat eerst door `BeveiligingsMiddleware` (de buitenste laag), dan door FastAPI.

| Stap | Regel | Antwoord bij een fout |
|---|---|---|
| 1 | `/api/health` gaat meteen door: geen docs-, rate-limit- of logincontrole | – |
| 2 | `/docs`, `/redoc`, `/openapi.json`, `/docs/oauth2-redirect` als docs uit staan | `404 {"detail":"Not Found"}` |
| 3 | Rate limit per IP-adres | `429 {"detail":"Te veel verzoeken, probeer zo opnieuw"}` + `Retry-After: 60` |
| 4 | Schrijfverzoek (`POST`, `PUT`, `PATCH`, `DELETE`) van een andere herkomst | `403 {"detail":"Enkel vanaf het dashboard zelf"}` |
| 5 | Schrijfverzoek zonder `Content-Type: application/json` | `415 {"detail":"Enkel application/json"}` |
| 6 | Schrijfverzoek groter dan 8 KB (of `Transfer-Encoding: chunked`) | `413 {"detail":"Verzoek te groot"}` |
| 7 | Login, voor alles onder `/api/` behalve de vier open routes, en voor de docs-paden | `401 {"detail":"Login vereist"}` |
| 8 | Beheerderscode (enkel `PUT /api/weegschalen/{bak_id}` en `POST /api/producten`) | `403` of `429`, zie [Beheer](#169-beheer) |
| 9 | Validatie van pad, query en body | `422` met een lijst fouten |
| 10 | Controles in de route zelf | `404`, `409`, `422` of `503` met een tekst |

#### Login

De login staat aan als `GRAMIQ_DASHBOARD_GEBRUIKER` én `GRAMIQ_DASHBOARD_WACHTWOORD` ingesteld zijn
(`Instellingen.login_aan`). In productie is dat verplicht, anders weigert de backend te starten. Er zijn
twee manieren om aangemeld te zijn (`beveiliging.is_aangemeld()`):

| Manier | Voor wie | Hoe |
|---|---|---|
| Sessiecookie `gramiq_sessie` | Het dashboard | `POST /api/login`; cookie `HttpOnly`, `SameSite=Strict`, `Path=/`, `Max-Age=43200` (12 uur, niet verlengd), `Secure` in productie |
| HTTP Basic | Scripts en monitoring | header `Authorization: Basic base64(gebruiker:wachtwoord)` bij elk verzoek |

- Sessies staan enkel in het geheugen van de backend (enkel de SHA-256 van het token). Een herstart meldt iedereen af.
- Gebruikersnaam en wachtwoord worden in constante tijd vergeleken (`secrets.compare_digest`).
- Een `401` heeft bewust geen `WWW-Authenticate`-header: de browser toont geen eigen loginvenster.
- Elke aanmelding geeft een nieuw token; een oud token in de browser wordt eerst ongeldig gemaakt.

#### Schrijfverzoeken: herkomst, JSON en grootte (CSRF)

Een schrijfverzoek wordt enkel aanvaard als het van het dashboard zelf komt (`_zelfde_herkomst()`):

- `Sec-Fetch-Site`, als die header er is, moet `same-origin` of `none` zijn;
- `Origin`, als die header er is, mag niet `null` zijn en moet (zonder `http://` of `https://`) gelijk zijn
  aan `X-Forwarded-Host` of anders `Host`.

`curl` stuurt geen van beide headers mee en wordt dus aanvaard. Verder: `Content-Type` moet
`application/json` zijn (een `; charset=…` erachter mag) en de body hoogstens 8192 bytes. Dat geldt ook voor
`/api/login` en `/api/logout`.

#### Rate limit

Per IP-adres, schuivend venster van 60 seconden, standaard 1200 verzoeken per minuut
(`GRAMIQ_RATE_LIMIT`, `0` = uit). Alles telt mee (ook het dashboard zelf, ook verzoeken die daarna geweigerd
worden), behalve `/api/health` en de docs-paden als de docs uit staan. Achter een reverse proxy moet uvicorn met `--proxy-headers` draaien, anders
deelt iedereen het IP-adres van de proxy (de Dockerfile doet dat).

Daarnaast zijn er twee aparte remmen tegen raden, ook per IP en per minuut:

| Rem | Na | Antwoord |
|---|---|---|
| Foute aanmeldingen op `POST /api/login` | 10 fouten | `429 {"detail":"Te veel foute pogingen, probeer over een minuut opnieuw"}`, ook met het juiste wachtwoord |
| Foute beheerderscodes | 10 fouten | `429 {"detail":"Te veel foute beheerderscodes, probeer over een minuut opnieuw"}`, ook met de juiste code |

#### Beveiligingsheaders

Op elk antwoord: `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`,
`Permissions-Policy: camera=(), microphone=(), geolocation=()`, `Cross-Origin-Opener-Policy: same-origin` en een
`Content-Security-Policy` zonder externe bronnen. Op de docs-paden geldt een ruimere CSP die
`https://cdn.jsdelivr.net` toelaat (Swagger UI). Onder `/api/` komt er `Cache-Control: no-store` bij.

#### CORS

Standaard uit: het dashboard draait op hetzelfde adres. Met `GRAMIQ_CORS_ORIGINS` (komma-lijst, nooit `*`)
komt er een `CORSMiddleware` bij die enkel `GET` en de header `Authorization` toelaat. Die middleware wordt
enkel bij het opstarten toegevoegd.

#### `/docs`

`GRAMIQ_DOCS`: standaard aan in demomodus, uit in productie (en in productie weigert de backend te starten
als ze aan staan). Staan ze aan en is er een login, dan vragen ook `/docs`, `/redoc` en `/openapi.json` een
login. Demo: <http://127.0.0.1:8000/docs>.

#### Foutformaat

| Bron | Vorm |
|---|---|
| Middleware en `HTTPException` in de routes | `{"detail": "tekst"}` |
| Validatie van pad, query of body (`ongeldige_invoer()`) | `{"detail": [{"veld": "body.besteld_kg", "fout": "Input should be greater than or equal to 0"}]}` |

De validatiefout stuurt de ingestuurde waarde bewust niet terug (FastAPI doet dat standaard wel). `veld`
begint met `path.`, `query.` of `body.`. Let op: `POST /api/bestelling/{bak_id}` kan ook een `422` met een
tekst geven (reden ontbreekt), zie verder.

### 16.3 Gezondheid en status

#### `GET /api/health`

Voor uptime-checks en de Docker-healthcheck. Zonder login, zonder rate limit, zonder details.

| Veld | Betekenis |
|---|---|
| `status` | `ok` of `degraded` |
| `database` | de database antwoordt op `SELECT 1` (`Database.integriteit_snel()`) |
| `mqtt` | verbonden met de broker, of `GRAMIQ_GEEN_MQTT=1` (tests) |
| `ai_model` | leeg-model geladen (telt niet mee voor de status) |
| `uptime_s` | seconden sinds de backend klaar was met opstarten |

HTTP `200` als `database` en `mqtt` allebei `true` zijn, anders `503`.

```json
{"status": "degraded", "database": true, "mqtt": false, "ai_model": true, "uptime_s": 17}
```

#### `GET /api/status`

```json
{"status": "GramIQ Backend is online", "versie": "1.0.0-mvp", "modus": "demo", "ai_model": true,
 "ai_model_bron": "model_leeg.json (draagbaar)", "bestelmodel": true,
 "mqtt": {"verbonden": false, "berichten": 0, "tls": false, "login": false},
 "simulatietijd": "2023-06-03 17:29:57"}
```

| Veld | Betekenis |
|---|---|
| `modus` | `demo` of `productie` (`GRAMIQ_MODUS`) |
| `ai_model`, `ai_model_bron` | leeg-model geladen, en uit welk bestand |
| `bestelmodel` | bestelmodel geladen (anders geen bestelvoorstel) |
| `mqtt.berichten` | aantal ontvangen MQTT-berichten sinds de start, ook geweigerde |
| `mqtt.tls`, `mqtt.login` | `MQTT_TLS` aan; `MQTT_GEBRUIKER` ingesteld |
| `simulatietijd` | het laatste tijdstip van alle bakken in `/api/bakken`, of `null` |

Bewust geen databasepad, gebruikersnaam of wachtwoord in het antwoord.

### 16.4 Login

#### `GET /api/sessie`

Zonder login bereikbaar. `{"login_vereist": true, "aangemeld": false}`. Zonder ingestelde login altijd
`{"login_vereist": false, "aangemeld": true}`.

#### `POST /api/login`

Body (onbekende velden = `422`):

| Veld | Type | Regel |
|---|---|---|
| `gebruiker` | string | hoogstens 100 tekens |
| `wachtwoord` | string | hoogstens 200 tekens |

| Status | Wanneer |
|---|---|
| `200 {"aangemeld": true}` + `Set-Cookie: gramiq_sessie=…` | juist |
| `200 {"aangemeld": true}`, zonder cookie | er is geen login ingesteld |
| `401 {"detail":"Gebruikersnaam of wachtwoord klopt niet"}` | fout (zelfde melding voor gebruiker en wachtwoord) |
| `429` | 10 foute pogingen in de laatste minuut vanaf dit IP-adres |

#### `POST /api/logout`

Geen body nodig, wel `Content-Type: application/json`. Maakt de sessie meteen ongeldig op de server en
wist de cookie. Antwoord: `{"aangemeld": false}`.

### 16.5 Bakken en historiek

`bak_id` in het pad: 1 tot 3 cijfers (`^\d{1,3}$`), anders `422`. Deze routes vullen aan tot twee cijfers,
dus `1` en `01` zijn dezelfde bak.

#### `GET /api/bakken`

De toestand per bak uit het geheugen van de backend (geen databasevraag), gesorteerd op `bak_id`. Een bak
staat erin zodra er sinds de start een meting van verwerkt is; na een herstart worden de bakken hersteld uit
de metingen van de laatste dag in de database. Een weegschaal zonder product of die niet actief is, staat er
niet in. Het dashboard vraagt dit elke seconde op.

```json
{"01": {"bak_id": "01", "product": "Broccoli", "gewicht_ruw_gram": 6312.0, "gewicht_gram": 6312,
        "pct_vol": 42.1, "stuks": 16, "capaciteit_gram": 15000.0, "timestamp": "2023-06-03 17:29:55",
        "voorspelling": {"minuten": 174.4, "minuten_min": 96.4, "minuten_max": 279.2,
                         "methode": "AI (gradient boosting)", "leeg_om": "2023-06-03 20:23",
                         "leeg_vroegst": "19:05", "leeg_laatst": "09:08", "verbruik_g_per_min": 83.7},
        "status": "ok"},
 "04": {"bak_id": "04", "product": "Groene paprika", "gewicht_gram": 3147, "pct_vol": 26.2, "stuks": 52, …}}
```

| Veld | Betekenis |
|---|---|
| `gewicht_ruw_gram` | laatste ontvangen gewicht, zonder aftrek van de tarra |
| `gewicht_gram` | na tarra en mediaanfilter, afgerond, minstens 0 |
| `pct_vol`, `stuks` | `gewicht_gram` t.o.v. de capaciteit (0,1 %), en gedeeld door het stukgewicht |
| `timestamp` | tijdstip van de laatste meting volgens de weegschaal |
| `voorspelling` | `null` zolang er van vandaag nog geen 10 minuten met metingen zijn; eenmaal per minuut herberekend |
| `voorspelling.minuten`, `minuten_min`, `minuten_max` | open minuten tot leeg, met marge, afgekapt op 600 |
| `voorspelling.methode` | `AI (gradient boosting)` of `baseline (gewicht / verbruik)` (geen model of geen AI-code voor dit product) |
| `voorspelling.leeg_om` | `JJJJ-MM-DD UU:MM`; de nacht telt niet mee (open van 9u tot 22u) |
| `voorspelling.leeg_vroegst`, `leeg_laatst` | enkel `UU:MM`, zonder dag: kan morgen zijn (zie het voorbeeld) |
| `voorspelling.verbruik_g_per_min` | gemiddelde afname over de laatste 30 minuten |
| `status` | `leeg` (< 3 %), `kritiek` (≤ 15 min of < 10 %), `laag` (≤ 45 min of < 25 %), anders `ok` (`bepaal_status()`) |

#### `GET /api/historiek/{bak_id}`

Per minuut het laatste gefilterde gewicht en de voorspelling van die minuut, voor de grafiek.

| Parameter | Type | Standaard | Grenzen |
|---|---|---|---|
| `uren` (query) | getal | `4` | > 0 en ≤ 744 (31 dagen) |

Het venster loopt van `uren` vóór de laatste meting van die bak tot die meting.

```json
[{"tijd": "17:28", "gewicht": 3448, "voorspelling_min": 73.0},
 {"tijd": "17:29", "gewicht": 3147, "voorspelling_min": 71.2}]
```

`tijd` is enkel `UU:MM`, ook als het venster meer dan een dag beslaat. `voorspelling_min` is `null` als er
die minuut geen voorspelling was. `404 {"detail":"Onbekende bak of nog geen metingen"}` als de bak niet in
`/api/bakken` staat.

#### `GET /api/metingen/{bak_id}`

Ruwe rijen uit de tabel `metingen`.

| Parameter | Type | Standaard | Regel |
|---|---|---|---|
| `van` | tekst | geen | `JJJJ-MM-DD`, `JJJJ-MM-DD UU:MM` of `JJJJ-MM-DD UU:MM:SS`; `tijdstip >= van` |
| `tot` | tekst | geen | zelfde vorm; `tijdstip <= tot` |
| `limiet` | geheel getal | `1000` | > 0 en ≤ 100000 |

Je krijgt de **laatste** `limiet` metingen binnen het venster, oud naar nieuw gesorteerd. De vergelijking is
tekst: `tot=2023-06-03` sluit de hele 3 juni uit; gebruik `tot=2023-06-03 23:59:59`. Een onbekende bak
geeft `[]`, geen `404`. Een spatie in de URL moet gecodeerd worden (`%20`).

```json
[{"id": 33494, "weegschaal_id": "04", "product_id": 4, "tijdstip": "2023-06-03 17:29:57",
  "gewicht_ruw_gram": 3147.0, "gewicht_gefilterd_gram": 3147.0, "pct_vol": 26.2, "stuks": 52,
  "ontvangen_op": "2026-12-18 16:38:53"}]
```

`ontvangen_op` is de klok van de server, `tijdstip` die van de weegschaal (in de demo speelt de simulator 2023 af).

### 16.6 Bestelling

#### `GET /api/bestelling`

Het bestelvoorstel van "vandaag" per bak. Vandaag = de datum van de laatste meting (`simulatietijd`).
Een bak krijgt enkel een voorstel als de weegschaal actief is, gekoppeld aan een product met een
`kassa_code`, en het bestelmodel gegevens heeft voor die dag.

```json
{"beschikbaar": true, "datum": "2023-06-03", "tijd": "17:29",
 "bakken": {"01": {"verwacht_kg": 17.4, "veilig_kg": 22.0, "verlies_pct": 9.3, "bestel_kg": 24.2,
                   "inkoopprijs_per_kg": 10.22, "kost": 247.49, "vorige_week_kg": 22.7,
                   "product": "Broccoli", "verkocht_tot_nu_kg": 20.7, "bevestigd": null}, …},
 "kwantiel": 0.8,
 "test": {"dagen": 4474, "MAE_model_kg": 4.652882416192697, "MAE_vorige_week_kg": 6.553895589330949, …,
          "genoeg_met_bestelling": 0.7814036656236031, …},
 "redenen": {"feestdag_of_actie": "Feestdag, actie of evenement", "weer": "Weer",
             "voorraad_magazijn": "Nog voorraad in het magazijn", "levering": "Levering of leverancier",
             "kwaliteit": "Kwaliteit van het product", "ander": "Andere reden"}}
```

| Veld | Betekenis |
|---|---|
| `verwacht_kg` | voorspelde verkoop vandaag (mediaan) |
| `veilig_kg` | 80 %-kwantiel (`kwantiel`) |
| `bestel_kg` | `veilig_kg / (1 − verlies_pct / 100)` |
| `inkoopprijs_per_kg`, `kost` | inkoopprijs van die dag en `bestel_kg × prijs`; `null` zonder prijs |
| `vorige_week_kg` | verkoop dezelfde weekdag vorige week, of `null` |
| `verkocht_tot_nu_kg` | wat er vandaag tot `tijd` echt verkocht is, uit de kassadata (in de demo de Kaggle-dataset) |
| `bevestigd` | `null`, of `{besteld_kg, reden, bevestigd_op}` als een medewerker al bevestigde |
| `test` | testrapport van het bestelmodel, alle producten (`ai/bestel_rapport.json`) |
| `redenen` | de vaste lijst redenen voor een afwijking (`main.REDENEN`) |

Zonder bestelmodel: `{"beschikbaar": false}`. Nog geen metingen: `{"beschikbaar": true, "datum": null, "bakken": {}}`.

#### `POST /api/bestelling/{bak_id}`

Een medewerker bevestigt of past de bestelling van vandaag aan. GramIQ bestelt zelf niets. Opnieuw
bevestigen op dezelfde dag overschrijft de vorige keuze.

| Veld | Type | Regel |
|---|---|---|
| `besteld_kg` | getal | 0 tot 1000, geen `NaN`/`Infinity`; wordt afgerond op 0,1 |
| `reden` | tekst of `null` | een sleutel uit `redenen`; verplicht als de afwijking groot is |

Groot = meer dan `max(0,5 kg; 10 % van het voorstel)` naast `bestel_kg` (`afwijking_groot()`).

```json
{"datum": "2023-06-03", "weegschaal_id": "04", "product_id": 4, "voorstel_kg": 31.7, "besteld_kg": 40.0,
 "reden": "feestdag_of_actie", "bevestigd_op": "2026-12-18 16:41:44"}
```

| Status | Wanneer |
|---|---|
| `422 {"detail":"Je wijkt af van het voorstel (31.7 kg): kies een reden"}` | grote afwijking zonder reden |
| `422` met lijst | ongeldige body (onbekend veld, negatief, onbekende reden, …) |
| `404 {"detail":"Geen bestelvoorstel voor bak 999"}` | onbekende of niet-actieve weegschaal, geen product of geen kassacode |
| `404 {"detail":"Geen bestelvoorstel voor bak 04 vandaag"}` | geen gegevens voor die dag |
| `409 {"detail":"Nog geen metingen: de datum van vandaag is onbekend"}` | nog geen enkele meting |
| `503 {"detail":"Bestelmodel niet geladen"}` | bestelmodel ontbreekt |

### 16.7 AI-lab

Zelf waarden invullen en de echte modellen laten rekenen (tabblad *AI-lab* van het dashboard). Deze routes lezen
of schrijven niets in de database.

#### `GET /api/lab/leeg`

| Parameter | Type | Standaard | Grenzen |
|---|---|---|---|
| `bak` | tekst | `01` | 1–3 cijfers, aangevuld tot 2; enkel `01` tot `04` (anders `404 Onbekende bak 09`) |
| `kg` | getal | `6.0` | 0 tot 60; gewicht wordt begrensd op 120 % van de capaciteit |
| `tijd` | `UU:MM` | `14:00` | max. 5 tekens; begrensd tot de openingsuren (09:00 tot 21:59) |
| `weekdag` | geheel getal | `5` | 0 (maandag) tot 6 (zondag) |
| `drukte` | getal | `1.0` | 0,2 tot 5; 1 = een gewone dag voor die weekdag |
| `bijgevuld` | `UU:MM` | `08:30` | max. 5 tekens; voor `min_sinds_bijvulling` |

Een tijd die niet als `UU:MM` te lezen is: `422 {"detail":"Ongeldig tijdstip 'ab:cd'; gebruik UU:MM"}`.

```json
{"bak": "04", "product": "Groene paprika", "capaciteit_kg": 12.0, "stuk_gewicht_gram": 60.0,
 "invoer": {"kg": 2.5, "tijd": "17:30", "weekdag": 5, "weekdag_naam": "zaterdag", "drukte": 1.2, "bijgevuld": "08:30"},
 "pct_vol": 20.8, "stuks": 42, "status": "laag",
 "voorspelling": {"minuten": 26.7, "minuten_min": 11.2, "minuten_max": 74.4, "methode": "AI (gradient boosting)",
                  "leeg": {"tijd": "17:56", "dag": 0, "tekst": "17:56"}, "vroegst": {…}, "laatst": {…},
                  "binnen_horizon": true},
 "baseline_min": …, "kenmerken": {"product_code": 3.0, …, "drukte": …, "profiel_min": …},
 "verloop": [{"min": 0, "kg": 2.5, "tijd": "17:30", "dag": 0, "tekst": "17:30"}, …],
 "test": {"MAE_model_min": …, "MAE_baseline_min": …, "MAE_model_bak_laag": …, "MAE_baseline_bak_laag": …, "dekking_marge": …}}
```

| Veld | Betekenis |
|---|---|
| `invoer.tijd` | de tijd na begrenzing tot de openingsuren |
| `voorspelling.leeg`, `vroegst`, `laatst` | `{tijd, dag, tekst}`: `dag` = dagen na de gekozen dag; `tekst` is `UU:MM`, `morgen UU:MM` of `<weekdag> UU:MM` |
| `voorspelling.binnen_horizon` | `minuten` < 600 |
| `baseline_min` | de simpele regel gewicht ÷ verbruik |
| `kenmerken` | de 20 features die het model zag, afgerond op 2 decimalen (`NaN` wordt `null`) |
| `verloop` | verwacht gewicht om de 5 minuten volgens het vraagprofiel × `drukte`, voor de grafiek |
| `test` | cijfers uit het testrapport (`ai/model_rapport.json`) |

#### `GET /api/lab/producten`

Producten waarvoor het bestelmodel kan voorspellen, de vier bakken eerst, daarna op aantal verkoopdagen.

```json
{"beschikbaar": true,
 "producten": [{"item_code": 102900005116714, "naam": "Broccoli", "naam_dataset": "Broccoli", "categorie": "Kool",
                "verlies_pct": 9.26, "verkoopdagen": 1076, "bak": "01"}, …],
 "van": "2020-07-29", "tot": "2023-06-30", "test_vanaf": "2023-01-01"}
```

Er zijn 57 producten. Zonder bestelmodel: `{"beschikbaar": false, "producten": []}`.

#### `GET /api/lab/bestelling`

| Parameter | Type | Standaard | Regel |
|---|---|---|---|
| `product` | geheel getal | `102900005116714` (Broccoli) | een `item_code` uit `/api/lab/producten` |
| `datum` | `JJJJ-MM-DD` | `2023-06-03` | |

```json
{"verwacht_kg": 17.4, "veilig_kg": 22.0, "verlies_pct": 9.3, "bestel_kg": 24.2, "inkoopprijs_per_kg": 10.22,
 "kost": 247.49, "vorige_week_kg": 22.7, "item_code": 102900005116714, "product": "Broccoli",
 "datum": "2023-06-03", "weekdag": "zaterdag", "echt_kg": 25.0, "aangeboden": true, "fout_kg": 7.6,
 "fout_vorige_week_kg": 2.3, "volstond": false, "gezien_tijdens_training": false,
 "reeks": [{"datum": "2023-05-07", "label": "07/05", "weekdag": "zo", "echt_kg": 27.5, "verwacht_kg": 13.0,
            "veilig_kg": 17.4, "bestel_kg": 19.2}, …],
 "test": {"dagen": 4474, "MAE_model_kg": 4.652882416192697, …}}
```

| Veld | Betekenis |
|---|---|
| `echt_kg` | wat er die dag echt verkocht werd (`null` als onbekend) |
| `fout_kg`, `fout_vorige_week_kg` | afstand tot `echt_kg` van het model en van "zelfde dag vorige week" |
| `volstond` | `veilig_kg >= echt_kg` |
| `gezien_tijdens_training` | `true` voor dagen vóór 2023-01-01 (training en validatie) |
| `reeks` | de 28 dagen tot en met `datum` |

`422` bij een onbestaande datum (`2023-13-45`), `404 {"detail":"Geen gegevens voor dit product op deze dag"}`,
`503` zonder bestelmodel.

### 16.8 AI-Ops

#### `GET /api/aiops`

Hoe goed waren de voorspellingen echt, over een venster van 7 dagen? Uitleg van de signalen, drempels en
het runbook: [productie/AIOPS.md](../productie/AIOPS.md). Elke aanroep beoordeelt opnieuw (`AiMonitor.rapport()`);
een overgang naar een hogere status wordt gelogd en, met `GRAMIQ_ALARM_WEBHOOK`, bij `alarm` naar de webhook
gestuurd.

```json
{"status": "onvoldoende_data", "venster_dagen": 7, "alarmen": [],
 "leeg_model": {"n": 80, "leeg_momenten": 2, "van": "2023-05-27 16:56:22", "tot": "2023-06-03 16:56:22",
                "mae_model_min": 17.8, "mae_baseline_min": 17.7, "dekking_marge": 0.662,
                "per_bak": {"03": {"n": 45, "mae_model_min": 19.0, "mae_baseline_min": 25.2}, …},
                "status": "onvoldoende_data", "gecensureerd": 229, "zeker_gemist": 0, "zeker_gemist_pct": 0.0,
                "referentie_test": {"mae_model_min": 49.74615724779558, "mae_baseline_min": 80.92360163518467,
                                    "dekking_marge": 0.8427248114309516}},
 "bestelmodel": {"dagen": 1, "product_dagen": 4, "van": "2023-05-26", "tot": "2023-06-02", "volstond": 1.0,
                 "mae_kg": 3.85, "status": "onvoldoende_data",
                 "referentie_test": {"volstond": 0.7814036656236031, "mae_kg": 4.652882416192697}},
 "menselijk_toezicht": {"bevestigd": 0, "aangepast": 0, "aangepast_pct": null, "gem_afwijking_kg": null,
                        "redenen": {}, "status": "onvoldoende_data"},
 "datakwaliteit": {"ontvangen": 33494, "geweigerd": 0, "geweigerd_per_reden": {}, "stille_weegschalen": [],
                   "status": "ok"},
 "drift": {"voorspellingen": 5560,
           "pct": {"afgekapt_op_horizon": 22.0, "veel_drukker_dan_normaal": 0.3, "veel_rustiger_dan_normaal": 36.9}}}
```

| Deel | Bron |
|---|---|
| `leeg_model`, `bestelmodel`, `menselijk_toezicht` | de database (tabellen `ai_evaluaties`, `bestel_evaluaties`, `bestellingen`), 7 dagen terug vanaf de laatste rij; `van` en `tot` ontbreken zolang er geen rijen zijn |
| `datakwaliteit`, `drift`, `gecensureerd`, `zeker_gemist` | tellers in het geheugen sinds de start van de backend |

`status` (totaal en per deel): `ok`, `onvoldoende_data`, `waarschuwing` of `alarm`. Het totaal is het
zwaarste deeloordeel; `ok` en `onvoldoende_data` wegen even zwaar.

### 16.9 Beheer

Weegschalen koppelen en producten toevoegen vraagt, naast de login, de **beheerderscode** in de header
`X-GramIQ-Beheer` (`main.beheer()` → `beveiliging.controleer_beheer()`). De code komt uit
`GRAMIQ_BEHEER_WACHTWOORD`.

| Situatie | Resultaat |
|---|---|
| Demo zonder `GRAMIQ_BEHEER_WACHTWOORD` | geen code nodig |
| Productie zonder `GRAMIQ_BEHEER_WACHTWOORD` | altijd `403 {"detail":"Beheer is uitgeschakeld: stel GRAMIQ_BEHEER_WACHTWOORD in"}` |
| Code ontbreekt of is fout | `403 {"detail":"Beheerderscode vereist of fout"}` (telt als fout) |
| 10 foute codes in de laatste minuut vanaf dit IP-adres | `429`, ook met de juiste code |

De code wordt gecontroleerd vóór de body: een verzoek zonder geldige code krijgt `403`, ook als de body ongeldig is.

#### `GET /api/weegschalen`

Alle weegschalen (ook nieuwe zonder product), met de productnaam en het aantal bewaarde metingen.

```json
[{"id": "01", "naam": "Bak 01", "product_id": 1, "tarra_gram": 0.0, "actief": 1,
  "aangemaakt_op": "2026-12-18 16:36:59", "laatst_gezien": "2023-06-02 15:00:00",
  "product_naam": "Broccoli", "aantal_metingen": 2317},
 {"id": "77", "naam": "Bak 77", "product_id": null, "tarra_gram": 0.0, "actief": 1,
  "aangemaakt_op": "2026-12-18 16:37:03", "laatst_gezien": "2023-06-02 15:00:00",
  "product_naam": null, "aantal_metingen": 0}]
```

Een onbekende weegschaal die een geldig bericht stuurt, komt hier vanzelf bij als `Bak NN`, zonder product.

#### `PUT /api/weegschalen/{bak_id}`

Enkel de meegestuurde velden veranderen. Onbekende velden: `422`.

| Veld | Type | Regel |
|---|---|---|
| `naam` | tekst | 1 tot 40 tekens, enkel letters, cijfers, `_`, spatie en `.,'()&/+-` |
| `product_id` | geheel getal of `null` | ≥ 1 en moet bestaan; `null` = ontkoppelen |
| `tarra_gram` | getal | −5000 tot 50000, geen `NaN`/`Infinity` |
| `actief` | `true`/`false` | |

`bak_id` wordt hier **niet** aangevuld: gebruik het id zoals in `/api/weegschalen` (`03`, niet `3`).

Antwoord: de bijgewerkte rij (zelfde velden als hierboven, zonder `aantal_metingen`).

```json
{"id": "03", "naam": "Bak 03", "product_id": 3, "tarra_gram": 1200.0, "actief": 1,
 "aangemaakt_op": "2026-12-18 16:40:53", "laatst_gezien": "2023-06-03 17:29:52", "product_naam": "Aubergine"}
```

| Status | Wanneer |
|---|---|
| `422 {"detail":"Niets om te wijzigen"}` | lege body `{}` |
| `404 {"detail":"Product 99999 bestaat niet"}` | onbekend `product_id` |
| `404 {"detail":"Weegschaal 555 bestaat niet"}` | onbekende weegschaal |

Zit `product_id`, `tarra_gram` of `actief` in de body, dan gooit de backend de filter en de voorspelling van
die bak weg: de bak verdwijnt uit `/api/bakken` tot de volgende meting. Elke wijziging komt in het logboek
(`weegschaal_gewijzigd`).

#### `GET /api/producten`

```json
[{"id": 1, "naam": "Broccoli", "stuk_gewicht_gram": 400.0, "stuk_sd_gram": 60.0, "capaciteit_gram": 15000.0,
  "per_tros": 0, "ai_code": 0, "kassa_code": 102900005116714}, …]
```

#### `POST /api/producten`

| Veld | Type | Standaard | Regel |
|---|---|---|---|
| `naam` | tekst | verplicht | zelfde regel als bij de weegschaal; spaties voor en na worden weggeknipt |
| `stuk_gewicht_gram` | getal | verplicht | > 0 en ≤ 20000 |
| `stuk_sd_gram` | getal | `0` | 0 tot 10000 |
| `capaciteit_gram` | getal | verplicht | > 0 en ≤ 100000 |
| `per_tros` | `true`/`false` | `false` | |
| `kassa_code` | geheel getal of `null` | `null` | 1 tot 10^15 |

`ai_code` kan je niet meesturen (`422`): de backend vult het zelf in als de `kassa_code` die van een van de
vier getrainde producten is. Met een kassacode die het bestelmodel kent, krijgt het product een
bestelvoorstel; zonder `ai_code` rekent de voorspelling met de simpele regel.

Antwoord `201` met de nieuwe rij:

```json
{"id": 5, "naam": "Witloof", "stuk_gewicht_gram": 120.0, "stuk_sd_gram": 0.0, "capaciteit_gram": 8000.0,
 "per_tros": 0, "ai_code": null, "kassa_code": null}
```

`409 {"detail":"Product 'Witloof' bestaat al"}` als de naam al bestaat. Logboek: `product_toegevoegd`.

#### `GET /api/wijzigingen`

| Parameter | Type | Standaard | Grenzen |
|---|---|---|---|
| `limiet` | geheel getal | `50` | > 0 en ≤ 500 |

Nieuwste eerst. `details` is JSON als tekst; er staat bewust geen gebruiker in.

```json
[{"id": 2, "tijdstip": "2026-12-18 16:41:44", "actie": "product_toegevoegd",
  "details": "{\"naam\": \"Witloof\", \"stuk_gewicht_gram\": 120.0, \"stuk_sd_gram\": 0, \"capaciteit_gram\": 8000.0, \"per_tros\": false, \"kassa_code\": null}"},
 {"id": 1, "tijdstip": "2026-12-18 16:41:44", "actie": "weegschaal_gewijzigd",
  "details": "{\"weegschaal\": \"03\", \"tarra_gram\": 1200.0}"}]
```

### 16.10 Info

#### `GET /api/model`

`{"geladen": true, "bron": "model_leeg.json (draagbaar)", "rapport": {…}}`. `rapport` is de inhoud van
`ai/model_rapport.json` (sleutels `features`, `marges`, `Validatie (jul-dec 2022)`, `Test (jan-jun 2023)`,
`Test per bak`), of `null` als het model niet geladen is.

#### `GET /api/database`

```json
{"bestand": "gramiq.db", "grootte_mb": 8.35,
 "aantallen": {"producten": 4, "weegschalen": 4, "metingen": 33494, "voorspellingen": 5560},
 "eerste_meting": "2023-06-02 08:30:01", "laatste_meting": "2023-06-03 17:29:57", "wachtrij": 0}
```

`grootte_mb` = databasebestand + WAL-bestand. `wachtrij` = rijen die nog niet weggeschreven zijn. Enkel de
bestandsnaam, nooit het pad (dat kan een gebruikersnaam bevatten).

#### `GET /` en het dashboard

Bestaat `frontend/dist/index.html`, dan serveert de backend het gebouwde dashboard op `/` (zonder login: het
bevat geen gegevens). Bestaat het niet, dan geeft `GET /` hetzelfde antwoord als `/api/status`, ook zonder login.

### 16.11 Bekende beperkingen

Gevonden bij het schrijven van deze documentatie (stand van de code op deze branch):

| Wat | Gevolg |
|---|---|
| `PUT /api/weegschalen/{bak_id}` met `{"tarra_gram": null}` of `{"actief": null}` | `500 Internal Server Error` in plaats van een `422` |
| `POST /api/producten` met een naam van enkel spaties | wordt aanvaard (`201`) en bewaard als lege naam |
| `GRAMIQ_CORS_ORIGINS` samen met een login | de CORS-preflight (`OPTIONS`) krijgt `401 Login vereist`, dus een andere website kan de API toch niet met Basic aanspreken |

### 16.12 Voorbeelden met `curl`

Voor bash (macOS, Linux, Git Bash). Start de demo zoals in productie, met login en beheerderscode:

```bash
python start.py --login 'winkel:Groenten-2026!' --beheercode Beheer-GramIQ-77
GRAMIQ=http://127.0.0.1:8000
```

Zonder `--login` laat je `-u …` en `-b …` gewoon weg.

```bash
# monitoring: 200 = ok, 503 = degraded
curl -i $GRAMIQ/api/health

# aanmelden zoals het dashboard (cookie in sessie.txt) en de bakken ophalen
curl -c sessie.txt -H "Content-Type: application/json" \
     -d '{"gebruiker": "winkel", "wachtwoord": "Groenten-2026!"}' $GRAMIQ/api/login
curl -b sessie.txt $GRAMIQ/api/bakken

# scripts: HTTP Basic
curl -u 'winkel:Groenten-2026!' $GRAMIQ/api/status
curl -u 'winkel:Groenten-2026!' "$GRAMIQ/api/historiek/04?uren=0.5"
curl -u 'winkel:Groenten-2026!' --get --data-urlencode "van=2023-06-03 12:00" \
     --data-urlencode "tot=2023-06-03 12:00:30" $GRAMIQ/api/metingen/04

# bestelling bevestigen; bij een grote afwijking met een reden
curl -b sessie.txt -H "Content-Type: application/json" -d '{"besteld_kg": 31.7}' $GRAMIQ/api/bestelling/04
curl -b sessie.txt -H "Content-Type: application/json" \
     -d '{"besteld_kg": 40, "reden": "feestdag_of_actie"}' $GRAMIQ/api/bestelling/04

# beheer: tarra instellen en een product toevoegen
curl -u 'winkel:Groenten-2026!' -X PUT -H "Content-Type: application/json" \
     -H "X-GramIQ-Beheer: Beheer-GramIQ-77" -d '{"tarra_gram": 1200}' $GRAMIQ/api/weegschalen/03
curl -u 'winkel:Groenten-2026!' -H "Content-Type: application/json" -H "X-GramIQ-Beheer: Beheer-GramIQ-77" \
     -d '{"naam": "Witloof", "stuk_gewicht_gram": 120, "capaciteit_gram": 8000}' $GRAMIQ/api/producten
curl -u 'winkel:Groenten-2026!' "$GRAMIQ/api/wijzigingen?limiet=2"

# AI-lab en AI-Ops
curl -u 'winkel:Groenten-2026!' "$GRAMIQ/api/lab/leeg?bak=04&kg=2.5&tijd=17:30&weekdag=5&drukte=1.2"
curl -u 'winkel:Groenten-2026!' "$GRAMIQ/api/lab/bestelling?product=102900011016701&datum=2023-01-20"
curl -u 'winkel:Groenten-2026!' $GRAMIQ/api/aiops

# afmelden: de cookie is daarna ook op de server ongeldig
curl -b sessie.txt -c sessie.txt -X POST -H "Content-Type: application/json" $GRAMIQ/api/logout
```

De bestelling en de tarra veranderen echte gegevens in `data/gramiq.db`. Het bestelvoorstel hangt af van de
gesimuleerde dag: neem `bestel_kg` uit `GET /api/bestelling` als je zonder reden wil bevestigen.

---

## 17. Database

Voor ontwikkelaars en beheerders die de opslag van GramIQ willen begrijpen, inspecteren of onderhouden.
Je vindt hier elke tabel met haar kolommen, hoe het schema ontstaat en bijgewerkt wordt, de schrijfthread,
de pragma's, back-up en bewaartermijn, en een reeks SQL-query's om zelf te kijken. Alles volgt
[`backend/database.py`](../real_data_prototype/GramIQ_RealData/backend/database.py) (klasse `Database`) en
[`ops/onderhoud.py`](../real_data_prototype/GramIQ_RealData/ops/onderhoud.py).

### 17.1 In het kort

| | |
|---|---|
| Soort | SQLite, één bestand, schemaversie `3` (`SCHEMA_VERSIE`) |
| Bestand | `data/gramiq.db`, of het pad in `GRAMIQ_DB` |
| Tabellen | 10: `producten`, `weegschalen`, `metingen`, `voorspellingen`, `ai_evaluaties`, `bestel_evaluaties`, `geweigerde_berichten`, `bestellingen`, `wijzigingen`, `schema_info` (plus `sqlite_sequence` van SQLite zelf) |
| Schrijven | metingen en evaluaties via een wachtrij en één schrijfthread; beheer en bestellingen meteen |
| Modus | WAL: de API leest terwijl de schrijfthread schrijft |
| Persoonsgegevens | geen: een weegschaal meet groenten; logboek en bestellingen bewaren bewust geen gebruiker |

Waarom SQLite (uit de docstring): het zit standaard in Python, er is geen extra server nodig op de winkel-pc,
en het is één bestand dat je kan back-uppen.

### 17.2 Waar staat het bestand?

`database.standaard_pad()` geeft `GRAMIQ_DB` als die omgevingsvariabele bestaat, anders
`backend/../data/gramiq.db`. `Database()` maakt de map aan als ze nog niet bestaat.

| Situatie | Pad |
|---|---|
| Demo (`python start.py`, uvicorn in `backend/`) | `real_data_prototype/GramIQ_RealData/data/gramiq.db` |
| Docker (`deploy/Dockerfile`) | `GRAMIQ_DB=/var/lib/gramiq/gramiq.db`, in het volume `gramiq-data` |
| Tests (`tests/conftest.py`) | `test.db` in een tijdelijke map `gramiq-test-…`; de echte database blijft onaangeroerd |

Naast het bestand staan in WAL-modus `gramiq.db-wal` en `gramiq.db-shm`. Alle drie staan in `.gitignore`.
`python start.py --schoon` verwijdert ze, zodat je met een lege database begint.

### 17.3 Schema

```mermaid
erDiagram
    producten ||--o{ weegschalen : "product_id"
    producten ||--o{ metingen : "product_id"
    producten ||--o{ bestellingen : "product_id"
    weegschalen ||--o{ metingen : "weegschaal_id"
    weegschalen ||--o{ voorspellingen : "weegschaal_id"
```

Dit zijn de echte foreign keys. `ai_evaluaties`, `bestel_evaluaties`, `geweigerde_berichten` en de kolom
`bestellingen.weegschaal_id` verwijzen enkel logisch naar een weegschaal, zonder foreign key.

**Twee klokken.** Tijdstippen van metingen, voorspellingen en evaluaties komen van de weegschaal (in de demo
speelt de simulator 2023 af). Kolommen met de standaardwaarde `datetime('now', 'localtime')` en
`geweigerde_berichten.minuut` gebruiken de klok van de server. Alle tijden zijn tekst
(`JJJJ-MM-DD UU:MM:SS`, `JJJJ-MM-DD UU:MM` of `JJJJ-MM-DD`), dus vergelijken gebeurt als tekst.

#### `producten`

Wat er in een bak ligt.

| Kolom | Type | Betekenis |
|---|---|---|
| `id` | INTEGER, primaire sleutel, AUTOINCREMENT | productnummer |
| `naam` | TEXT NOT NULL UNIQUE | naam op het dashboard |
| `stuk_gewicht_gram` | REAL NOT NULL, CHECK > 0 | gewicht van één stuk; gewicht ÷ stukgewicht = `stuks` |
| `stuk_sd_gram` | REAL NOT NULL, standaard 0 | spreiding van het stukgewicht |
| `capaciteit_gram` | REAL NOT NULL, CHECK > 0 | nettogewicht van een volle bak; basis voor `pct_vol` |
| `per_tros` | INTEGER NOT NULL, standaard 0 | 0/1; gaat als `tros` naar `BakHistoriek` (`main.product_van()`) |
| `ai_code` | INTEGER | productcode in het leeg-model (0 tot 3 voor de vier bakken); NULL = niet getraind, dan rekent de backend met de simpele regel |
| `kassa_code` | INTEGER | artikelcode in de kassa-export (bestelmodel); NULL = geen bestelvoorstel |

Index: de automatische unieke index op `naam`.

#### `weegschalen`

Elke fysieke weegschaal. Het `id` is het laatste deel van het MQTT-topic `gramiq/weegschaal/NN`.

| Kolom | Type | Betekenis |
|---|---|---|
| `id` | TEXT, primaire sleutel | bak-nummer, minstens twee cijfers (`01`, `77`) |
| `naam` | TEXT | vrije naam, standaard `Bak NN` |
| `product_id` | INTEGER → `producten(id)` ON DELETE SET NULL | gekoppeld product; NULL = nog niet gekoppeld |
| `tarra_gram` | REAL NOT NULL, standaard 0 | wordt van het ontvangen gewicht afgetrokken |
| `actief` | INTEGER NOT NULL, standaard 1 | 0 = berichten van deze weegschaal worden niet verwerkt |
| `aangemaakt_op` | TEXT NOT NULL, standaard serverklok | wanneer de rij gemaakt werd |
| `laatst_gezien` | TEXT | weegschaalklok: grootste `tijdstip` uit de laatst weggeschreven bundel metingen; bij een nieuwe weegschaal het tijdstip van haar eerste bericht |

Een onbekende weegschaal die een geldig bericht stuurt, wordt toegevoegd met `registreer_onbekende_weegschaal()`
(zonder product). Van een weegschaal zonder product of die niet actief is, worden geen metingen bewaard, dus
blijft ook `laatst_gezien` staan.

#### `metingen`

Elke verwerkte meting van een gekoppelde, actieve weegschaal.

| Kolom | Type | Betekenis |
|---|---|---|
| `id` | INTEGER, primaire sleutel, AUTOINCREMENT | |
| `weegschaal_id` | TEXT NOT NULL → `weegschalen(id)` ON DELETE CASCADE | |
| `product_id` | INTEGER → `producten(id)` ON DELETE SET NULL | product dat op dat moment gekoppeld was |
| `tijdstip` | TEXT NOT NULL | `JJJJ-MM-DD UU:MM:SS` volgens de weegschaal |
| `gewicht_ruw_gram` | REAL NOT NULL | zoals ontvangen (vóór de tarra) |
| `gewicht_gefilterd_gram` | REAL | na tarra en mediaanfilter, minstens 0, op 0,1 g |
| `pct_vol` | REAL | gefilterd gewicht ÷ capaciteit × 100, op 0,1 |
| `stuks` | INTEGER | gefilterd gewicht ÷ stukgewicht, afgerond |
| `ontvangen_op` | TEXT NOT NULL, standaard serverklok | wanneer de rij (laatst) geschreven werd |

Sleutel: `UNIQUE (weegschaal_id, tijdstip)`, met de automatische index die ook de zoekvragen per weegschaal en
tijd bedient. Komt hetzelfde tijdstip opnieuw binnen, dan wordt de rij overschreven (upsert). De vroegere
extra index `idx_metingen_weegschaal_tijd` wordt bij elke start verwijderd: dubbel werk en 20 % schijfruimte.

#### `voorspellingen`

Eén AI-voorspelling per weegschaal per minuut (zodra er van vandaag 10 minuten met metingen zijn).

| Kolom | Type | Betekenis |
|---|---|---|
| `weegschaal_id` | TEXT NOT NULL → `weegschalen(id)` ON DELETE CASCADE | |
| `tijdstip` | TEXT NOT NULL | minuut `JJJJ-MM-DD UU:MM` van de meting die de voorspelling uitlokte |
| `minuten` | REAL | open minuten tot de bak leeg is (0 tot 600) |
| `minuten_min`, `minuten_max` | REAL | ondergrens en bovengrens van de marge |
| `leeg_om` | TEXT | `JJJJ-MM-DD UU:MM` |
| `methode` | TEXT | `AI (gradient boosting)` of `baseline (gewicht / verbruik)` |
| `verbruik_g_per_min` | REAL | gemiddelde afname over de laatste 30 minuten |

Primaire sleutel `(weegschaal_id, tijdstip)`; schrijven met `INSERT OR REPLACE`.

#### `ai_evaluaties`

AI-Ops: een "leeg om"-voorspelling naast het echte moment (`aiops.AiMonitor._fout()`). Enkel voorspellingen
gemaakt bij een bak onder 25 %, en enkel als de bak daarna dezelfde dag echt leeg raakte (< 3 %) vóór hij bijgevuld werd.

| Kolom | Type | Betekenis |
|---|---|---|
| `id` | INTEGER, primaire sleutel, AUTOINCREMENT | |
| `weegschaal_id` | TEXT NOT NULL | |
| `voorspeld_op` | TEXT NOT NULL | moment van de voorspelling |
| `leeg_echt` | TEXT NOT NULL | wanneer de bak echt leeg raakte |
| `pct_vol` | REAL | vulgraad bij het voorspellen |
| `fout_model_min` | REAL NOT NULL | afstand tussen voorspeld en echt leeg-moment, in open minuten |
| `fout_baseline_min` | REAL NOT NULL | hetzelfde voor de simpele regel gewicht ÷ verbruik |
| `binnen_marge` | INTEGER NOT NULL | 1 = het echte moment lag tussen ondergrens − 60 s en bovengrens + 60 s |

Index: `idx_ai_eval_tijd` op `leeg_echt` (het venster van 7 dagen in `/api/aiops`).

#### `bestel_evaluaties`

AI-Ops: het bestelvoorstel van een dag naast de echte verkoop. Geschreven door `main.evalueer_bestelling()`
zodra de eerste meting van een nieuwe dag binnenkomt.

| Kolom | Type | Betekenis |
|---|---|---|
| `datum` | TEXT NOT NULL | geëvalueerde dag `JJJJ-MM-DD` |
| `weegschaal_id` | TEXT NOT NULL | |
| `verwacht_kg` | REAL | voorspelde verkoop (mediaan) |
| `veilig_kg` | REAL | 80 %-kwantiel |
| `verkocht_kg` | REAL | echt verkocht volgens de kassadata, op 0,1 kg |
| `volstond` | INTEGER | 1 = `veilig_kg >= verkocht_kg` |

Primaire sleutel `(datum, weegschaal_id)`; schrijven met `INSERT OR REPLACE`.

#### `geweigerde_berichten`

Audit van MQTT-berichten die de invoercontrole niet doorstonden. Per minuut geteld, niet één rij per
bericht: wie rommel stuurt, kan zo de schijf niet vullen. De inhoud van een bericht wordt nooit bewaard.

| Kolom | Type | Betekenis |
|---|---|---|
| `minuut` | TEXT NOT NULL | serverklok `JJJJ-MM-DD UU:MM` |
| `reden` | TEXT NOT NULL | vaste code, hoogstens 40 tekens |
| `topic` | TEXT NOT NULL | `gramiq/weegschaal/NN`, of `(ander topic)` voor alles wat daar niet op lijkt |
| `aantal` | INTEGER NOT NULL | aantal in die minuut |

Primaire sleutel `(minuut, reden, topic)`; een nieuw geweigerd bericht telt 1 op. Mogelijke redenen:
`te_groot`, `geen_json`, `geen_object`, `bak_id_ongeldig`, `topic_ongeldig`, `topic_bak_verschilt`,
`gewicht_geen_getal`, `gewicht_niet_eindig`, `gewicht_buiten_bereik`, `tijdstip_ongeldig`,
`tijdstip_toekomst`, `tijdstip_te_oud` (`backend/validatie.py`), en `tijdstip_achteruit` (enkel productie)
en `interne_fout` (`backend/main.py`).

#### `bestellingen`

Menselijk toezicht: wat een medewerker bevestigde, naast het AI-voorstel (`POST /api/bestelling/{bak_id}`).

| Kolom | Type | Betekenis |
|---|---|---|
| `datum` | TEXT NOT NULL | `JJJJ-MM-DD`, de dag van de laatste meting |
| `weegschaal_id` | TEXT NOT NULL | |
| `product_id` | INTEGER → `producten(id)` ON DELETE SET NULL | |
| `voorstel_kg` | REAL NOT NULL | `bestel_kg` van het AI-voorstel |
| `besteld_kg` | REAL NOT NULL, CHECK ≥ 0 | wat de medewerker bevestigde |
| `reden` | TEXT | code uit `main.REDENEN`; de API vraagt ze bij een afwijking van meer dan 0,5 kg én 10 % |
| `bevestigd_op` | TEXT NOT NULL, standaard serverklok | ook bijgewerkt bij opnieuw bevestigen |

Primaire sleutel `(datum, weegschaal_id)`: één rij per bak per dag; opnieuw bevestigen overschrijft.
Geen vrije tekst, dus ook geen namen of opmerkingen over collega's.

#### `wijzigingen`

Logboek van elke beheerwijziging, zonder gebruiker (gedeelde filiaallogin).

| Kolom | Type | Betekenis |
|---|---|---|
| `id` | INTEGER, primaire sleutel, AUTOINCREMENT | |
| `tijdstip` | TEXT NOT NULL, standaard serverklok | |
| `actie` | TEXT NOT NULL | `weegschaal_gewijzigd` of `product_toegevoegd` |
| `details` | TEXT NOT NULL | JSON met de velden, afgekapt op 1000 tekens |

#### `schema_info`

`sleutel` (TEXT, primaire sleutel) en `waarde` (TEXT). Enige rij: `versie` = `3`, bij elke start opnieuw gezet.

### 17.4 Hoe het schema ontstaat en bijgewerkt wordt

Bij elke `Database(...)` (dus bij elke start van de backend en bij elk `ops/onderhoud.py`-commando
behalve `herstel`):

1. `executescript(SCHEMA)`: `CREATE TABLE IF NOT EXISTS` voor alle tabellen,
   `CREATE INDEX IF NOT EXISTS idx_ai_eval_tijd` en `DROP INDEX IF EXISTS idx_metingen_weegschaal_tijd`.
2. `_migreer()`: heeft `producten` nog geen kolom `kassa_code`, dan `ALTER TABLE producten ADD COLUMN kassa_code INTEGER`.
3. `schema_info.versie` wordt `3`.
4. De schrijfthread `db-schrijver` start.

`CREATE TABLE IF NOT EXISTS` verandert een bestaande tabel niet. Een nieuwe kolom heeft daarom, zoals
`kassa_code`, ook een stap in `_migreer()` nodig (controle met `PRAGMA table_info`).

De backend vult daarna de startgegevens (`backend/main.py`):

| Functie | Wat |
|---|---|
| `vul_standaard(PRODUCTEN, PRODUCT_CODE)` | enkel als `producten` leeg is: de vier producten uit `ai/weegschaal_model.py` en weegschalen `01` tot `04` (`Bak NN`) |
| `vul_kassa_codes(PRODUCTEN)` | database van vóór schema 3: `kassa_code` van de standaardproducten invullen (op naam, enkel waar ze NULL is) |

Daarna is de database de bron: weegschalen en producten veranderen via de API (zie [hoofdstuk 16.9](#169-beheer)).

### 17.5 Verbindingen en pragma's

Elke lees- of schrijfactie opent een eigen korte verbinding (`verbinding()`: commit bij succes, altijd
sluiten). De schrijfthread houdt één verbinding open. Elke verbinding (`_open()`):

| Instelling | Waarom |
|---|---|
| `sqlite3.connect(pad, timeout=10)` | tot 10 s wachten op een slot |
| `row_factory = sqlite3.Row` | rijen als dict op te vragen |
| `PRAGMA journal_mode = WAL` | lezen (API) en schrijven (schrijfthread) tegelijk; wordt in het bestand bewaard |
| `PRAGMA synchronous = NORMAL` | minder wachten op de schijf; geldig per verbinding |
| `PRAGMA foreign_keys = ON` | foreign keys afdwingen; SQLite zet dit per verbinding standaard uit |

Open je de database zelf (bv. met de `sqlite3`-shell), dan staan `foreign_keys` en `synchronous` op de
standaard van SQLite. Lees bij voorkeur alleen-lezen, zie [Nuttige query's](#179-nuttige-sql-querys).

### 17.6 Schrijven: wachtrij en schrijfthread

De MQTT-verwerking mag nooit op de schijf wachten. Daarom gaan de frequente schrijfacties naar een wachtrij
(`queue.Queue`), die één thread (`db-schrijver`, `_schrijf_lus()`) in bundels wegschrijft.

```mermaid
flowchart LR
    M["MQTT-thread<br/>main.verwerk()"] -- "bewaar_meting<br/>bewaar_voorspelling" --> Q[["wachtrij"]]
    A["aiops.py"] -- "bewaar_ai_evaluaties<br/>bewaar_bestel_evaluatie<br/>bewaar_geweigerd" --> Q
    Q --> S["db-schrijver<br/>bundel, 1 transactie"] --> DB[("gramiq.db")]
    API["API-routes"] -- "eigen verbinding<br/>lezen, beheer, bestellingen" --> DB
```

| Via de wachtrij (asynchroon) | Rechtstreeks (eigen verbinding, meteen commit) |
|---|---|
| `bewaar_meting`, `bewaar_voorspelling`, `bewaar_ai_evaluaties`, `bewaar_bestel_evaluatie`, `bewaar_geweigerd` | `vul_standaard`, `vul_kassa_codes`, `registreer_onbekende_weegschaal`, `product_toevoegen`, `weegschaal_bijwerken`, `bevestig_bestelling`, `log_wijziging`, `opruimen` |

Hoe een bundel ontstaat: de thread wacht tot `flush_interval` (standaard 1,0 s) op een eerste item, verzamelt
daarna items tot er 5000 zijn of tot `flush_interval` na het eerste item verstreken is, en schrijft alles in
één transactie (`_schrijf()`):

- `metingen`: upsert op `(weegschaal_id, tijdstip)`, daarna `laatst_gezien` per weegschaal (grootste tijdstip in de bundel);
- `voorspellingen` en `bestel_evaluaties`: `INSERT OR REPLACE`;
- `ai_evaluaties`: `INSERT`;
- `geweigerde_berichten`: upsert die `aantal` met 1 verhoogt.

Gevolgen:

- Een meting staat ongeveer 1 s na de verwerking in de database. `/api/bakken` komt uit het geheugen en is
  meteen bij; `/api/historiek` en `/api/metingen` lezen de database. `/api/database` toont in `wachtrij`
  hoeveel items nog wachten.
- Bij een `sqlite3.Error` wordt de hele bundel teruggedraaid en staat er
  `!! Databasefout, N records niet bewaard: …` op de console (met `print`, niet in het logbestand).
- `wacht_tot_geschreven(timeout=10.0)` wacht tot de wachtrij leeg is (tests). `sluit()` zet de stopvlag en
  wacht tot 10 s op de thread, die eerst de wachtrij leegmaakt. De backend roept `sluit()` aan bij het
  afsluiten (lifespan van FastAPI en `atexit`).

Na een herstart zet `main.herstel_uit_database()` filter, verbruik en dashboard terug met
`laatste_dag_metingen()` (alle metingen van de dag van de laatste meting) en `laatste_voorspelling()`.

### 17.7 Back-up, herstel, bewaartermijn en controle

Alles via `ops/onderhoud.py`, ook terwijl de backend draait (behalve `herstel`). Het script gebruikt
dezelfde database (`GRAMIQ_DB` of `data/gramiq.db`).

| Commando | Wat het doet |
|---|---|
| `python ops/onderhoud.py backup [--map MAP] [--bewaar 14]` | `Database.backup()`: kopie met de online-back-up van SQLite, daarna `PRAGMA integrity_check` op de kopie (fout = `DatabaseError`). Bestand `gramiq-JJJJMMDD-UUMMSS.db` in `--map` (standaard `GRAMIQ_BACKUP_MAP`, anders `data/backups`). Enkel de laatste `--bewaar` kopieën blijven staan |
| `python ops/onderhoud.py opruimen [--dagen N]` | `Database.opruimen(N)`, standaard `GRAMIQ_BEWAAR_DAGEN` of 400 |
| `python ops/onderhoud.py controle` | `PRAGMA integrity_check`; exitcode 1 als het resultaat niet `ok` is |
| `python ops/onderhoud.py rapport [--dagen 7]` | AI-Ops-rapport uit `ai_evaluaties`, `bestel_evaluaties` en `geweigerde_berichten`; exitcode 1 bij alarm |
| `python ops/onderhoud.py herstel BESTAND` | controleert de back-up; zet de huidige database opzij als `gramiq.db.voor-herstel`, verwijdert `-wal` en `-shm` en kopieert de back-up op haar plaats. **Backend eerst stoppen** |

In Docker draait de dienst `backup` (`deploy/docker-compose.prod.yml`) elke dag om 23:00 `backup --map /backups
--bewaar 14` en daarna `opruimen`. Planning en herstelprocedure: [productie/SUPPORT_ONDERHOUD.md](../productie/SUPPORT_ONDERHOUD.md).

#### Wat `opruimen` verwijdert

De grens wordt berekend vanaf de **laatste meting**, niet vanaf vandaag, zodat ook gesimuleerde data correct
opgeruimd wordt. Uitzondering: `geweigerde_berichten`, die met de serverklok werkt.

| Tabel | Verwijderd als |
|---|---|
| `metingen` | `tijdstip` < laatste meting − N dagen |
| `voorspellingen` | `tijdstip` < dezelfde grens (op de minuut) |
| `geweigerde_berichten` | `minuut` < nu (serverklok) − N dagen |
| `ai_evaluaties` | `leeg_echt` < laatste meting − 2 × N dagen (langer bewaard, voor trends) |
| `producten`, `weegschalen`, `bestellingen`, `bestel_evaluaties`, `wijzigingen` | nooit |

Daarna volgt `PRAGMA wal_checkpoint(TRUNCATE)`. Er is geen `VACUUM`: het bestand krimpt niet, SQLite
hergebruikt de vrijgekomen ruimte. Zonder metingen gebeurt er niets.

#### Integriteit

| Controle | Waar |
|---|---|
| `integriteit_snel()`: `SELECT 1` (kan de database gelezen worden?) | `GET /api/health` |
| `integriteit()`: `PRAGMA integrity_check` | `ops/onderhoud.py controle`, tests |
| `PRAGMA integrity_check` op elke kopie | `backup()` en `herstel` |

### 17.8 Functies van `Database`

| Functie | Doel | Gebruikt door |
|---|---|---|
| `Database(pad=None, flush_interval=1.0)` | openen of aanmaken, schema, migratie, schrijfthread starten | `main.py`, `ops/onderhoud.py`, tests |
| `standaard_pad()` | `GRAMIQ_DB` of `data/gramiq.db` | `Database`, `onderhoud.herstel()` |
| `verbinding()` | korte verbinding als contextmanager | intern, `onderhoud.rapport()`, tests |
| `vul_standaard()`, `vul_kassa_codes()` | startgegevens | `main.py` bij het opstarten |
| `weegschaal_config()` | alle weegschalen met hun product en tarra (ook niet-actieve en ongekoppelde) | `main.herlaad_config()` |
| `registreer_onbekende_weegschaal()` | nieuwe weegschaal zonder product toevoegen | `main.verwerk()` |
| `producten()`, `product()` | alle producten, één product | `GET /api/producten`; controle in `PUT /api/weegschalen/{bak_id}` |
| `weegschalen()` | weegschalen + `product_naam` + `aantal_metingen` | `GET /api/weegschalen` |
| `product_toevoegen()` | nieuw product; `sqlite3.IntegrityError` als de naam bestaat | `POST /api/producten` |
| `weegschaal_bijwerken()` | `naam`, `product_id`, `tarra_gram`, `actief` bijwerken; `None` als de weegschaal niet bestaat | `PUT /api/weegschalen/{bak_id}` |
| `bevestig_bestelling()`, `bestellingen_van()` | bestelling bewaren of overschrijven; bestellingen van een dag | `POST` en `GET /api/bestelling` |
| `bestelling_samenvatting()` | hoe vaak volgen medewerkers het voorstel | `aiops` (`menselijk_toezicht`) |
| `log_wijziging()`, `wijzigingen()` | logboek schrijven en lezen | beheerroutes, `GET /api/wijzigingen` |
| `bewaar_meting()`, `bewaar_voorspelling()` | naar de wachtrij | `main.verwerk()` |
| `bewaar_ai_evaluaties()`, `bewaar_bestel_evaluatie()`, `bewaar_geweigerd()` | naar de wachtrij | `aiops.AiMonitor` |
| `wacht_tot_geschreven()`, `sluit()` | wachtrij leegmaken, afsluiten | tests; `main.py`, `ops/onderhoud.py` |
| `laatste_dag_metingen()`, `laatste_voorspelling()` | toestand herstellen na een herstart | `main.herstel_uit_database()` |
| `historiek_per_minuut()` | laatste gefilterde gewicht per minuut + voorspelling | `GET /api/historiek/{bak_id}` |
| `metingen()` | ruwe metingen met venster en limiet | `GET /api/metingen/{bak_id}` |
| `statistiek()` | aantallen, eerste en laatste meting, grootte (bestand + WAL), wachtrij | `GET /api/database` |
| `ai_evaluatie_samenvatting()`, `bestel_evaluatie_samenvatting()` | AI-Ops over een venster van N dagen | `aiops.AiMonitor.rapport()`, `onderhoud.rapport()` |
| `opruimen()`, `backup()`, `integriteit_snel()`, `integriteit()` | onderhoud en controle | `ops/onderhoud.py`, `GET /api/health` |

### 17.9 Nuttige SQL-query's

Lees alleen-lezen, dan kan je niets beschadigen, ook niet terwijl de backend draait. Met Python
(vanuit `real_data_prototype/GramIQ_RealData`):

```bash
python - <<'EOF'
import sqlite3
con = sqlite3.connect("file:data/gramiq.db?mode=ro", uri=True)
for rij in con.execute("SELECT weegschaal_id, COUNT(*), MIN(tijdstip), MAX(tijdstip) FROM metingen GROUP BY weegschaal_id"):
    print(rij)
EOF
```

Of met de `sqlite3`-shell: `sqlite3 -readonly data/gramiq.db`. Alle query's hieronder zijn getest op een
database met twee afgespeelde dagen.

```sql
-- metingen per weegschaal, met de eerste en laatste
SELECT weegschaal_id, COUNT(*) AS metingen, MIN(tijdstip) AS eerste, MAX(tijdstip) AS laatste
FROM metingen GROUP BY weegschaal_id ORDER BY weegschaal_id;

-- welke weegschaal hangt aan welk product (zoals de backend het ziet)
SELECT w.id, w.naam, w.actief, w.tarra_gram, p.naam AS product, p.kassa_code, w.laatst_gezien
FROM weegschalen w LEFT JOIN producten p ON p.id = w.product_id ORDER BY w.id;

-- laagste en hoogste vulgraad per uur van bak 04 op 3 juni 2023
SELECT substr(tijdstip, 12, 2) AS uur, ROUND(MIN(pct_vol), 1) AS laagste_pct, ROUND(MAX(pct_vol), 1) AS hoogste_pct
FROM metingen
WHERE weegschaal_id = '04' AND tijdstip BETWEEN '2023-06-03 00:00:00' AND '2023-06-03 23:59:59'
GROUP BY uur ORDER BY uur;

-- laatste voorspelling per bak
SELECT v.weegschaal_id, v.tijdstip, v.minuten, v.leeg_om, v.methode
FROM voorspellingen v
JOIN (SELECT weegschaal_id, MAX(tijdstip) AS t FROM voorspellingen GROUP BY weegschaal_id) l
  ON l.weegschaal_id = v.weegschaal_id AND l.t = v.tijdstip
ORDER BY v.weegschaal_id;

-- bevestigde bestellingen naast het voorstel
SELECT datum, weegschaal_id, voorstel_kg, besteld_kg, ROUND(besteld_kg - voorstel_kg, 1) AS verschil_kg, reden, bevestigd_op
FROM bestellingen ORDER BY datum DESC, weegschaal_id;

-- geweigerde berichten van de laatste 7 dagen (serverklok)
SELECT reden, topic, SUM(aantal) AS aantal
FROM geweigerde_berichten
WHERE minuut >= strftime('%Y-%m-%d %H:%M', 'now', 'localtime', '-7 days')
GROUP BY reden, topic ORDER BY aantal DESC;

-- AI-Ops: fout van het leeg-model per bak (alle bewaarde evaluaties)
SELECT weegschaal_id, COUNT(*) AS n, ROUND(AVG(fout_model_min), 1) AS fout_ai_min,
       ROUND(AVG(fout_baseline_min), 1) AS fout_regel_min, ROUND(AVG(binnen_marge), 3) AS dekking
FROM ai_evaluaties GROUP BY weegschaal_id ORDER BY weegschaal_id;

-- AI-Ops: volstond de bestelling?
SELECT datum, weegschaal_id, verwacht_kg, veilig_kg, verkocht_kg, volstond
FROM bestel_evaluaties ORDER BY datum DESC, weegschaal_id;

-- logboek van het beheer
SELECT tijdstip, actie, details FROM wijzigingen ORDER BY id DESC LIMIT 20;

-- integriteit (moet 'ok' geven)
PRAGMA integrity_check;
```

Schrijf niet met de hand in een draaiende installatie: de backend houdt weegschalen en producten ook in het
geheugen bij en ziet zo'n wijziging pas na een herstart of een volgende wijziging via de API. Gebruik de
beheerroutes van de [hoofdstuk 16.9](#169-beheer).

---

## 18. AI-modellen: data, weegschaalsimulatie, features en training

Naslag op codeniveau voor wie de AI van GramIQ wil begrijpen, aanpassen of opnieuw trainen. Je vindt hier
alles uit `ai/` en `data/`: hoe de Kaggle-data ingelezen wordt, hoe een aankoop een weegschaalsignaal wordt,
elke feature van beide modellen, de training, de rapporten, het draagbare JSON-formaat en hoe de backend
de modellen gebruikt. Het waarom en de cijfers voor een breed publiek staan in
[hoofdstuk 6 tot 8](#6-ai-1-wanneer-is-de-bak-leeg).

Alle paden zijn relatief tegenover `real_data_prototype/GramIQ_RealData/`, tenzij anders vermeld.

### 18.1 Overzicht

| Bestand | Rol | Leest | Schrijft |
|---|---|---|---|
| `ai/echte_data.py` | Kaggle-CSV's inlezen, periodes train/validatie/test | `annex1-4.csv` | – |
| `ai/weegschaal_model.py` | Producten in de bakken, fysiek model van bak en weegschaal | – | – |
| `ai/genereer_dataset.py` | Trainingsdata voor AI 1 en het vraagprofiel | annex2 via `echte_data` | `data/samples_echt.csv.gz`, `data/vraagprofiel.json` |
| `ai/features.py` | Ruisfilter en de 20 features van AI 1 (gedeeld met de backend) | `data/vraagprofiel.json` | – |
| `ai/train_model.py` | AI 1 trainen: *wanneer is de bak leeg?* | `data/samples_echt.csv.gz` | `ai/model_leeg.joblib`, `ai/model_leeg.json`, `ai/model_rapport.json` |
| `ai/bestelmodel.py` | AI 2 (de 18 features én de training): *hoeveel bestellen?* | annex1-4 via `echte_data` | `ai/model_bestelling.joblib`, `ai/model_bestelling.json`, `ai/bestel_rapport.json` |
| `ai/draagbaar_model.py` | Modellen als JSON bewaren en zonder scikit-learn voorspellen | `*.joblib`, `*.json` | `*.json` |
| `ai/vergelijk_sim_echt.py` | Experiment: trainen op gesimuleerde vs echte vraag | `data/samples_echt.csv.gz` | `ai/vergelijking_sim_echt.json` |
| `ai/visualiseer.py` | Grafiek van één dag voor het verslag | `data/samples_echt.csv.gz`, `model_leeg` | `ai/voorbeeld_voorspelling.png` |
| `ai/requirements.txt` | Pakketten om te trainen: numpy, pandas, scikit-learn, joblib, matplotlib (zonder versies) | | |

`data/samples_echt.csv.gz` en `data/annex2.csv` staan in `.gitignore`: de dataset maak je zelf met
`genereer_dataset.py`. Train-, vergelijk- en grafiekscript werken dus pas na die stap.

```mermaid
flowchart LR
    A["annex1-4.csv"] --> E["echte_data.py"]
    E --> G["genereer_dataset.py<br/>+ weegschaal_model.py<br/>+ features.py"]
    G --> S["data/samples_echt.csv.gz"]
    G --> P["data/vraagprofiel.json"]
    S --> T["train_model.py"]
    T --> M1["model_leeg.joblib / .json<br/>model_rapport.json"]
    E --> B["bestelmodel.py"]
    B --> M2["model_bestelling.joblib / .json<br/>bestel_rapport.json"]
    M1 --> BE["backend/main.py"]
    M2 --> BE
    P --> BE
```

### 18.2 Periodes: train, validatie, test

De grenzen staan één keer in `ai/echte_data.py` en worden overal hergebruikt (`genereer_dataset.py`,
`bestelmodel.py`, `vergelijk_sim_echt.py`, de backend).

| Constante | Waarde | Periode |
|---|---|---|
| – | – | train: 2020-07-01 tot en met 2022-06-30 |
| `TRAIN_TOT` | `"2022-07-01"` | validatie: 2022-07-01 tot en met 2022-12-31 |
| `VAL_TOT` | `"2023-01-01"` | test: 2023-01-01 tot en met 2023-06-30, nooit gezien |

- Het vraagprofiel wordt enkel uit de trainingsperiode berekend (`bouw_vraagprofiel(verkopen, TRAIN_TOT)`).
- Beide scripts evalueren een model dat enkel op *train* getraind is, en trainen daarna een **finaal model
  op train + validatie**. Dat finale model wordt opgeslagen. De cijfers in de rapporten horen dus bij het
  train-model, niet bij het opgeslagen model (dat is zelf niet apart geëvalueerd in het rapport).
- De backend gebruikt `VAL_TOT` voor `gezien_tijdens_training` en `test_vanaf` in het AI-lab
  (`backend/main.py` → `lab_bestelling()`, `lab_producten()`).

### 18.3 1. Echte data inlezen: `ai/echte_data.py`

#### Bestanden en kolommen

Kaggle-dataset *Supermarket Sales Data*: groenten van één supermarkt, 1 juli 2020 – 30 juni 2023.

| Bestand | Originele kolommen | Hernoemd naar | Inhoud |
|---|---|---|---|
| `annex1.csv` | `Item Code`, `Item Name`, `Category Code`, `Category Name` | `item_code`, `naam`, –, `categorie` | 251 producten in 6 categorieën |
| `annex2.csv` | `Date`, `Time`, `Item Code`, `Quantity Sold (kilo)`, `Unit Selling Price (RMB/kg)`, `Sale or Return`, `Discount (Yes/No)` | `ts` (uit `Date` + `Time`), `item_code`, `kg`, `prijs`, `soort` → `is_retour`, `korting` | 878.503 transacties, waarvan 461 retours |
| `annex3.csv` | `Date`, `Item Code`, `Wholesale Price (RMB/kg)` | `datum`, `item_code`, `inkoopprijs` | groothandelsprijs per product per dag |
| `annex4.csv` | `Item Code`, `Item Name`, `Loss Rate (%)` | `item_code`, –, `verlies_pct` | verlies (bederf) per product; gelezen met `encoding="utf-8-sig"` |

#### Waar de CSV's gezocht worden

`DATA_MAPPEN` wordt bij het importeren opgebouwd; `_pad(naam)` neemt de eerste map waarin het bestand bestaat:

1. de map in de omgevingsvariabele `GRAMIQ_DATA` (optioneel);
2. `data/` van het prototype;
3. `real_data_prototype/archive (1)/` (in de code: `ai/../../archive (1)`).

In de repo staan `annex1.csv`, `annex3.csv` en `annex4.csv` in `data/`; `annex2.csv` (52 MB) staat enkel in
`real_data_prototype/archive (1)/` en wordt daar gevonden. Zet `GRAMIQ_DATA` vóór het importeren, want de
lijst wordt maar één keer berekend. Ontbreekt een bestand overal, dan volgt een `FileNotFoundError` met
alle doorzochte mappen en de Kaggle-link.

#### Functies

| Functie | Cache | Geeft terug |
|---|---|---|
| `transacties()` | `lru_cache(maxsize=1)` | Alle rijen van annex2: `ts`, `item_code`, `kg`, `prijs`, `korting` (bool, `Yes`), `is_retour` (bool, `return`), gesorteerd op `ts`. `ts` = `Date + " " + Time` met `format="ISO8601"` (tot op de milliseconde) |
| `verkopen_per_bak(producten, van=None, tot=None)` | nee (gebruikt wel de cache van `transacties()`) | `ts`, `bak_id`, `gram` (= `kg × 1000`) voor de producten van de bakken. **Retours tellen niet mee**: die gaan terug naar de kassa, niet in de bak. `van` inclusief, `tot` exclusief |
| `productinfo()` | ja | `item_code`, `naam`, `categorie`, `verlies_pct` (annex1 links samengevoegd met annex4) |
| `groothandelsprijzen()` | ja | `datum`, `item_code`, `inkoopprijs`: gemiddelde per (datum, product) |
| `dagverkopen()` | ja | Per product per dag: `kg` = netto verkocht (verkoop − retour), `transacties` = aantal rijen (ook retours), `korting_aandeel` = kg met korting ÷ netto kg (0 als netto ≤ 0, begrensd op 0–1), `verkoopprijs` = omzet van de verkopen ÷ netto kg (0 als netto ≤ 0) |

De cache geldt per proces: een gewijzigde CSV wordt pas gelezen na een herstart.

### 18.4 2. Weegschaalmodel: `ai/weegschaal_model.py`

Een echte weegschaal ziet geen kassabon maar een gewicht dat stuk per stuk daalt, met ruis en pieken. Dit
model maakt van elke echte aankoop zo'n signaal. Het wordt gebruikt door `simulator/simulator.py`,
`ai/genereer_dataset.py`, `ai/vergelijk_sim_echt.py` en `tests/replay.py`; de backend gebruikt er
`PRODUCTEN`, `PRODUCT_CODE`, `OPENING_UUR`, `SLUITING_UUR` en `_ts` uit.

#### `PRODUCTEN`

Stukgewicht, spreiding en capaciteit zijn **aannames** (ze staan niet in de data). Gewichten in gram;
`capaciteit` = nettogewicht van een volle bak.

| Bak | `naam` | `item_code` | `dataset_naam` (annex1) | `stuk_gewicht` | `stuk_sd` | `capaciteit` | `tros` |
|---|---|---|---|---|---|---|---|
| `"01"` | Broccoli | 102900005116714 | Broccoli | 400.0 | 60.0 | 15000.0 | `False` |
| `"02"` | Lotuswortel | 102900005116899 | Net Lotus Root (1) | 450.0 | 90.0 | 15000.0 | `False` |
| `"03"` | Aubergine | 102900005116257 | Eggplant (2) | 250.0 | 40.0 | 10000.0 | `False` |
| `"04"` | Groene paprika | 102900011016701 | Wuhu Green Pepper (1) | 60.0 | 12.0 | 12000.0 | `False` |

`PRODUCT_CODE = {"01": 0, "02": 1, "03": 2, "04": 3}` is de code die AI 1 als feature `product_code` krijgt.
Bij de eerste start kopieert de backend deze producten naar de database (`Database.vul_standaard`, enkel als
de tabel `producten` leeg is); daarna is de database de bron. Een wijziging in `PRODUCTEN` komt dus niet in
een bestaande database terecht, en vraagt hertrainen.

#### Constanten

| Constante | Waarde | Betekenis |
|---|---|---|
| `OPENING_UUR` | 9 | winkel open om 09:00 |
| `SLUITING_UUR` | 22 | winkel dicht om 22:00 |
| `GESLOTEN_WEEKDAGEN` | `set()` | 7 dagen op 7 open |
| `OCHTENDVULLING` | `(8, 30)` | personeel vult alle bakken vóór opening |
| `SENSOR_RUIS_SD` | 1.5 | sensorruis in gram (standaardafwijking) |
| `DRIFT_AMPLITUDE` | 4.0 | trage temperatuurdrift in gram |

`is_open(ts)` is waar tussen 9:00 en 22:00. Tijden zijn naïeve seconden sinds 1970 (`_ts()`,
`naar_datetime()`), zonder tijdzone of zomertijd.

#### Van aankoop naar klant: `kassa_naar_klanten()`

Per echte verkoop één `Klant(tijd, aantal, gram)`:

- `tijd` = kassatijd − uniform(2, 15) minuten; valt dat vóór 9 uur, dan 9:00 + uniform(0, 120) s;
- `aantal` = `max(1, round(gram / stuk_gewicht))`;
- `gram` = exact het gekochte gewicht.

#### Fysieke gebeurtenissen: `simuleer_bak()`

Geeft een `BakSimulatie` terug met de gewichtsstappen (`stappen_t`, `stappen_delta`), het startgewicht, de
tijdelijke krachten (`transienten`: start, eind, amplitude, soort), de vraag (`vraag_t`, `vraag_gram`, ook
als de bak leeg is) en de bijvullingen. `echt_gewicht(t)` geeft het ruisvrije nettogewicht.

| Gebeurtenis | Parameters in de code |
|---|---|
| Start | gewicht = capaciteit × uniform(0.9, 1.0) |
| Gewicht van één stuk | `max(0.5 × stuk_gewicht, normaal(stuk_gewicht, stuk_sd))` |
| Klant neemt | de stuks krijgen een natuurlijke spreiding en worden herschaald tot hun som exact `gram` is; één stuk per greep, uniform(1.5, 4.0) s tussen grepen (bij `tros`: 3–7 stuks per greep, uniform(4, 10) s) |
| Bak leeg | gewicht ≤ 0,4 × stukgewicht: de klant vindt niets meer en stopt |
| Hand in de bak | transiënt `grijp` van de eerste tot 1 s na de laatste greep, amplitude uniform(30, 300) g |
| Stuk teruggelegd | kans 0,08 (niet bij `tros`, enkel als het gewicht groter is dan één stukgewicht): + een stuk na uniform(2, 6) s, opnieuw − na uniform(1.5, 4) s |
| Iemand leunt | Poisson(2,5) keer per dag, willekeurig tussen 9u en 22u, duur uniform(3, 15) s, amplitude uniform(800, 3000) g |
| Ochtendvulling | elke dag om 8:30 + uniform(0, 900) s, tot capaciteit × uniform(0.92, 1.0); schrapt een gepland bijvullen |
| Bijvullen overdag | zakt het gewicht na een klant onder capaciteit × `drempel` (`drempel` = uniform(0.12, 0.30), na elke planning opnieuw getrokken), dan komt personeel na een reactietijd lognormaal(ln(14 × 60 s), 0,7), maximaal 90 min; tot capaciteit × uniform(0.85, 1.0). Valt dat moment buiten de openingsuren, dan gebeurt er niets tot de ochtendvulling |
| Verloop van bijvullen (`vul_bij`) | kans 0,15 dat eerst uniform(1, 4) × stukgewicht aan rotte stuks weggaat (+ uniform(10, 30) s); daarna scheppen/kratten van uniform(1800, 4500) g om de uniform(15, 45) s, tot binnen 300 g van het doel; elke krat rust eerst op de rand: transiënt `krat` van uniform(3, 8) s vóór tot 2 s na de schep, amplitude uniform(400, 1500) g |

#### Van echt gewicht naar meting: `meet()` en `meet_tijdstippen()`

`meet(sim, t, rng, uitval_kans=0.01)` geeft `(tijdstippen, metingen)`:

1. echt gewicht op elk tijdstip;
2. plus de transiënten: `grijp` × uniform(0, 1), `leun` × uniform(0.8, 1.1), `krat` × uniform(0.3, 1.0) per meting;
3. plus drift `4.0 × sin(2π × fractie van de dag)` en ruis normaal(0, 1.5);
4. afgerond op 1 g, met een minimum van −3 g (een lege bak kan net onder 0 zakken);
5. elke meting valt weg met kans `uitval_kans` (wifi).

`meet_tijdstippen(start, eind, interval_s, van_uur=8.0, tot_uur=22.5)` geeft elke `interval_s` seconden een
tijdstip, per dag van 8:00 tot 22:30. Training en simulator gebruiken een interval van 10 s.

### 18.5 3. Trainingsdata maken: `ai/genereer_dataset.py`

```bash
cd ai
python genereer_dataset.py                 # standaard: --seed 42 --bakken 01,02,03,04
python genereer_dataset.py --bakken 01,03  # enkel enkele bakken
```

Alle bakken gebruiken na elkaar dezelfde toevalsgenerator: met een andere `--bakken`-lijst krijgt een bak
andere toevalsgetallen.

#### Werkwijze

1. Alle verkopen van de vier producten (`verkopen_per_bak(PRODUCTEN)`), van de dag van de eerste tot de dag
   na de laatste verkoop.
2. Vraagprofiel uit de trainingsperiode → `data/vraagprofiel.json` (zie hieronder).
3. Per bak: `kassa_naar_klanten` → `simuleer_bak` (tot één dag na het einde) → `maak_samples`.
4. Alles samen in `data/samples_echt.csv.gz`.

#### Samples en label: `maak_samples()`

| Constante | Waarde | Betekenis |
|---|---|---|
| `MEET_INTERVAL_S` | 10 | een meting om de 10 s (8:00–22:30) |
| `SAMPLE_ELKE_MIN` | 5 | één sample per 5 minuten |

Elke meting gaat door `BakHistoriek.voeg_toe()`, exact zoals live in de backend. Een sample wordt genomen bij
de eerste meting van elke minuut die deelbaar is door 5, en enkel als de winkel open is, het product die dag
minstens één verkoop had en `features()` niet `None` is.

**Label `label_min`**: het aantal **open minuten** tot de bak leeg is **als niemand bijvult**:

- `nodig` = echt (ruisvrij) gewicht − 0,4 × stukgewicht; is dat ≤ 0, dan is het label 0;
- anders: de tijd van de klant bij wie de opgetelde vraag ná dit moment `nodig` bereikt, omgerekend met
  `open_minuten_tussen()`;
- afgekapt op `MAX_HORIZON_MIN` (600); valt het moment voorbij het einde van de data, dan vervalt de sample.

Het label komt uit de echte toekomstige verkopen (de vraag), niet uit wat de gesimuleerde klanten konden nemen.

#### Uitvoer

`data/samples_echt.csv.gz`, één rij per sample, kolommen in deze volgorde: de 20 features, `label_min`,
`echt_gewicht`, `tijd`, `bak_id` en `periode` (`train`, `val` of `test`, volgens de datum). pandas leest
`bak_id` terug als getal (`1` in plaats van `01`); daarom doen de scripts `astype(str).str.zfill(2)`.

#### Vraagprofiel: `bouw_vraagprofiel()` → `data/vraagprofiel.json`

Gemiddelde verkoop in gram per open minuut, per bak en weekdag:

1. enkel verkopen vóór `TRAIN_TOT`;
2. elke verkoop 8 minuten vroeger gelegd (klanten staan gemiddeld zo lang vóór het afrekenen aan de bak),
   als minuut sinds opening, begrensd op 0–779;
3. opgeteld per blok van 10 minuten, gedeeld door het aantal verschillende dagen met verkoop op die weekdag,
   en door 10 (per minuut);
4. afgevlakt met een gecentreerd voortschrijdend gemiddelde over 3 blokken (30 minuten);
5. elk blok 10 keer herhaald en afgerond op 2 decimalen.

```json
{
  "01": {
    "naam": "Broccoli",
    "bron": "echte verkopen tot 2022-07-01",
    "gram_per_min": [[10.8, 10.8, ...], ...]
  },
  "02": { ... }, "03": { ... }, "04": { ... }
}
```

`gram_per_min` is een lijst van 7 rijen (0 = maandag … 6 = zondag) van elk 780 getallen
(`OPEN_MIN_PER_DAG`, één per open minuut van 9:00 tot 22:00).

### 18.6 4. Features van AI 1: `ai/features.py`

#### Eén code voor training en backend

`genereer_dataset.py` en de backend (`backend/main.py` → `verwerk()`) roepen dezelfde
`BakHistoriek.voeg_toe()` en `features()` op. Zo ziet het model live exact wat het tijdens het trainen zag.

| | Training (`maak_samples`) | Live (`backend/main.py` → `nieuwe_historiek()`) |
|---|---|---|
| `product` | `PRODUCTEN[bak]` | product uit de database (`product_van()`) |
| `product_code` | `PRODUCT_CODE[bak]` | `ai_code` van het product (`NULL` voor niet-getrainde producten) |
| `profiel` | profiel van de bak | profiel dat hoort bij de `ai_code`, dus het volgt het product mee na omkoppelen |
| gewicht | gesimuleerde meting | meting − `tarra_gram` |

#### Constanten

| Constante | Waarde | Betekenis |
|---|---|---|
| `MEDIAAN_VENSTER` | 7 | aantal ruwe metingen in de mediaanfilter |
| `MIN_AFNAME_GRAM` | 50 | kleinere daling per minuut = ruis of drift |
| `MAX_HORIZON_MIN` | 600 | voorspellingen en labels worden hierop afgekapt |
| `VENSTERS` | `(10, 30, 60, 120)` | vensters in minuten voor het verbruik |
| `OPEN_MIN_PER_DAG` | `(SLUITING_UUR - OPENING_UUR) * 60` = 780 | open minuten per dag |

#### Ruisfilter en verbruik: `BakHistoriek.voeg_toe()`

1. **Nieuwe dag**: verbruik van vandaag, startmoment, minutenreeks, mediaanvenster en lopende minuut worden
   leeggemaakt. De laatste bijvulling blijft bewaard.
2. **Mediaanfilter**: `gefilterd` = mediaan van de laatste 7 ruwe metingen. Korte pieken (hand, leunen, krat)
   verdwijnen zo.
3. **Per minuut**: bij de eerste meting van een nieuwe minuut wordt het gefilterde gewicht vergeleken met dat
   van de vorige minuutgrens:
   - daling ≥ 50 g = **afname** in die minuut (anders 0);
   - stijging ≥ `max(1000, 0.1 × capaciteit)` gram = **bijvulling** (`laatste_bijvulling_t`);
   - binnen de openingsuren telt de afname mee voor vandaag;
   - de minuut gaat in een reeks van maximaal 125 minuten (`max(VENSTERS) + 5`).
4. **Klaar** (`klaar()`): pas met minstens 10 minuten in de reeks geeft `features()` iets anders dan `None`.
   In de simulatie meet de weegschaal vanaf 8:00, dus bij opening is er genoeg historiek.

Bijvullen telt nooit als negatief verbruik: enkel dalingen tellen.

#### De 20 features (`FEATURE_NAMEN`)

`d` = tijdstip van de laatste meting, `g` = gefilterd gewicht (minimum 0).

| # | Feature | Berekening | Eenheid |
|---|---|---|---|
| 1 | `product_code` | `product_code` van de historiek; **categorisch** in het model | code 0–3 |
| 2 | `stuk_gewicht` | stukgewicht van het product | g |
| 3 | `gewicht` | `g` | g |
| 4 | `pct_vol` | `100 × g / capaciteit` | % |
| 5 | `stuks` | `g / stuk_gewicht` (niet afgerond) | stuks |
| 6–9 | `verbruik_10`, `verbruik_30`, `verbruik_60`, `verbruik_120` | `verbruik(w)`: som van de afnames in de laatste `w` minuten ÷ `min(w, aantal minuten in de reeks)` | g/min |
| 10 | `verbruik_vandaag` | afname vandaag ÷ open minuten sinds de eerste minuut binnen de openingsuren; minder dan 1 open minuut → `verbruik_60` | g/min |
| 11 | `uur` | `uur + minuut / 60` | uur |
| 12 | `weekdag` | `d.weekday()`: 0 = maandag … 6 = zondag | – |
| 13 | `min_tot_sluiting` | `max(0, 22 × 60 − (uur × 60 + minuut + seconde / 60))` | min |
| 14 | `min_sinds_bijvulling` | minuten sinds de laatste herkende bijvulling, maximaal 999; 999 als er nog geen was | min |
| 15 | `baseline_min` | `g ÷ verbruik_60` (of `÷ verbruik_vandaag` als `verbruik_60` 0 is), maximaal 600; 600 als beide 0 zijn. Dit is ook de simpele regel *gewicht ÷ verbruik* | min |
| 16 | `verwacht_60` | som van het vraagprofiel over de komende 60 open minuten (zonder `drukte`) | g |
| 17 | `verwacht_120` | idem over 120 open minuten | g |
| 18 | `verwacht_rest_vandaag` | som van het vraagprofiel tot sluitingstijd vandaag | g |
| 19 | `drukte` | `(afname vandaag + 500) ÷ (verwacht tot nu + 500)`, begrensd op 0,2–5,0. De 500 g dempt het begin van de dag | factor |
| 20 | `profiel_min` | aantal open minuten tot de opgetelde verwachte verkoop × `drukte` het gewicht `g` bereikt, maximaal 600 | open min |

De laatste vijf (`PROFIEL_FEATURES`) komen van `Vraagprofiel`. Zonder profiel zijn ze `NaN`; tijdens het
trainen waren ze altijd ingevuld.

- `Vraagprofiel.komende(d, horizon=600)`: de verwachte verkoop per open minuut vanaf `d`, over de
  sluitingsuren heen (de rest van vandaag, daarna volledige volgende dagen).
- `Vraagprofiel.tot_nu_vandaag(d)`: verwachte verkoop van opening tot nu.

#### Open minuten

| Functie | Doel |
|---|---|
| `_open_minuten_op_dag(d)` | open minuten verstreken op dag `d` tot tijdstip `d` (0–780) |
| `open_minuten_tussen(a, b)` | open minuten tussen twee tijdstippen in seconden; gebruikt voor het label |
| `tel_open_minuten_op(t, minuten)` | tijdstip `t` + zoveel open minuten; de backend maakt er *leeg om* van |

Voorbeeld: van 21:30 tot 10:00 de volgende dag zijn 90 open minuten (30 vandaag, 60 morgen).

#### Foutmarge: `pas_marges_toe(pred, marges)`

Voor een voorspelling `p` in bereik `i` van `marges["grenzen"]` met factoren `(f_laag, f_hoog)`:

```text
ondergrens = max(0, (p + 1) × f_laag − 1), en nooit boven p
bovengrens = (p + 1) × f_hoog − 1,         en nooit onder p
```

De factoren worden geleerd in `train_model.py` (zie hieronder).

### 18.7 5. AI 1: wanneer is de bak leeg? (`ai/train_model.py`)

#### Model

`HistGradientBoostingRegressor` (scikit-learn), via `maak_model()`:

| Parameter | Waarde |
|---|---|
| `loss` | `"absolute_error"` (voorspelt de mediaan) |
| `max_iter` | 400 |
| `learning_rate` | 0.06 |
| `max_leaf_nodes` | 48 |
| `min_samples_leaf` | 40 |
| `l2_regularization` | 1.0 |
| `categorical_features` | `[0]` (`product_code`) |
| `random_state` | 0 |

`early_stopping` staat niet in de code, dus geldt de standaard van scikit-learn (`"auto"`): vanaf 10.000
trainingsrijen houdt die 10% apart en stopt als de fout 10 iteraties niet meer daalt. `max_iter` is daardoor
een bovengrens: het opgeslagen hoofdmodel heeft 328 bomen (zie `model_leeg.json`).

Invoer: de 20 features. Doel: `label_min`. Voorspellingen worden begrensd op 0–600.

#### Verloop van `main()`

1. `data/samples_echt.csv.gz` inlezen en splitsen op `periode`.
2. `hoofd` trainen op train.
3. Foutmarge leren op de validatie (`leer_marges`).
4. Validatie en test evalueren (`evalueer`), plus de dekking van de marge; daarna de test per bak.
5. Finaal model trainen op train + validatie.
6. Opslaan: `ai/model_leeg.joblib` (`joblib.dump(..., compress=3)`, pakket
   `{"features", "hoofd", "marges", "max_horizon_min"}`), `ai/model_rapport.json` en via `schrijf_json`
   `ai/model_leeg.json`.

#### Foutmarge: `leer_marges()`

- `MARGE_GRENZEN = [0, 10, 20, 40, 80, 160, 10_000]`: zes bereiken van de voorspelling, in minuten.
- Per bereik: het 10%- en 90%-percentiel van `(echt + 1) / (voorspeld + 1)` op de validatiedata. Zo valt het
  echte moment in ongeveer 80% van de gevallen binnen de marge ("doel ~80%" in de uitvoer van het script).
- Minder dan 30 validatierijen in een bereik: standaardfactoren `(0.5, 1.5)`.

De geleerde factoren, letterlijk uit `ai/model_rapport.json` (en `inhoud.marges` in `ai/model_leeg.json`):

```json
"grenzen": [0, 10, 20, 40, 80, 160, 10000],
"factoren": [[0.40478666653529916, 2.750565974444194],
             [0.3300173467752822, 3.345521860905187],
             [0.44112852975070543, 2.725119566286802],
             [0.5087783304587253, 3.0126529146491388],
             [0.5353793145486169, 2.2776954823572213],
             [0.5553310417599719, 1.5973832566851063]]
```

Voorbeeld uit `tests/regressie_snapshot.json` (bak 01, 6 kg, 14:00, zaterdag, drukte 1): voorspelling
156,9 min, bereik 80–160, marge 83,5 tot 358,6 min.

#### `ai/model_rapport.json`

| Sleutel | Inhoud |
|---|---|
| `features` | de 20 featurenamen |
| `marges` | `grenzen` en `factoren` (hierboven) |
| `Validatie (jul-dec 2022)`, `Test (jan-jun 2023)` | evaluatie van het train-model, velden hieronder |
| `Test per bak` | per bak `"01"`–`"04"`: `MAE_model_min`, `MAE_baseline_min`, `MAE_model_binnen_60min` |

Velden van `evalueer()`. MAE = gemiddelde absolute fout in minuten; *baseline* = `baseline_min`.

| Veld | Rijen | Validatie | Test |
|---|---|---|---|
| `rijen` | alle samples van de periode | 98748 | 110437 |
| `MAE_model_min` / `MAE_baseline_min` | alle | 81,0 / 127,7 | 80,3 / 122,6 |
| `MAE_model_niet_leeg` / `MAE_baseline_niet_leeg` | `pct_vol > 3` | 81,7 / 128,8 | 80,5 / 123,0 |
| `MAE_model_bak_laag` / `MAE_baseline_bak_laag` | `3 < pct_vol < 25`: het moment waarop personeel beslist | 49,2 / 73,2 | 49,7 / 80,9 |
| `MAE_model_binnen_60min` / `MAE_baseline_binnen_60min` | `pct_vol > 3` en label ≤ 60 (achteraf geselecteerd) | 41,9 / 53,2 | 43,8 / 48,4 |
| `dekking_marge` | alle: aandeel met ondergrens ≤ label ≤ bovengrens | 80% | 84% |

`kalibratie`: voor de rijen met `pct_vol > 3` en een voorspelling in het bereik, het aantal (`n`), de mediaan
(`mediaan_echt`) en het 25%/75%-percentiel (`p25`, `p75`) van het echte label:

| AI zegt (min) | Validatie: n · mediaan (p25–p75) | Test: n · mediaan (p25–p75) |
|---|---|---|
| 0–30 | 1890 · 19 (10–34) | 919 · 24 (11–43) |
| 30–60 | 4132 · 50 (32–79) | 2068 · 51 (33–80) |
| 60–120 | 12121 · 96 (65–140) | 7957 · 102 (70–149) |
| 120–240 | 28023 · 182 (130–250) | 23283 · 192 (138–267) |

`Test per bak` (MAE in minuten, model / baseline / model bij label ≤ 60): 01 Broccoli 86,3 / 121,8 / 46,5 ·
02 Lotuswortel 73,8 / 100,9 / 71,4 · 03 Aubergine 83,0 / 131,5 / 51,9 · 04 Groene paprika 77,9 / 135,7 / 29,3.

Getallen zijn afgerond zoals het script ze afdrukt; de JSON bevat de volle precisie. Bij een verschil met een
ander document gelden de JSON-rapporten.

### 18.8 6. AI 2: hoeveel bestellen? (`ai/bestelmodel.py`)

#### Vraag en producten

De groothandel levert 's ochtends vroeg. Op dat moment zijn de verkopen tot en met gisteren en de inkoopprijs
van vandaag bekend. Het model voorspelt de netto verkochte kg van vandaag, per product.

- Producten: alle producten met minstens `MIN_VERKOOPDAGEN` = 300 verkoopdagen, plus de vier bakken (altijd).
  Dat zijn er 57; één model voor allemaal.
- `bouw_features()` maakt een rooster met één rij per product per kalenderdag (ook dagen zonder verkoop).
  `aangeboden` = er werd die dag netto meer dan 0 kg verkocht.
- Doel: `kg` (netto verkochte kg van die dag), enkel op rijen met `aangeboden` en een ingevulde `gem28`.

#### De 18 features (`BESTEL_FEATURES`)

Alle features gebruiken enkel gegevens tot gisteren, behalve de inkoopprijs van vandaag.
Voortschrijdende gemiddelden lopen over kalenderdagen; dagen zonder verkoop (`NaN`) tellen niet mee.

| # | Feature | Berekening | Eenheid |
|---|---|---|---|
| 1 | `categorie_code` | categorie uit annex1 als pandas-categorie (alfabetisch): 0 Aquatic Tuberous Vegetables, 1 Cabbage, 2 Capsicum, 3 Edible Mushroom, 4 Flower/Leaf Vegetables, 5 Solanum; **categorisch** in het model | code |
| 2 | `weekdag` | 0 = maandag … 6 = zondag | – |
| 3 | `maand` | 1–12 | – |
| 4 | `dag_van_maand` | 1–31 | – |
| 5 | `lag1` | netto kg gisteren (`NaN` = niet verkocht) | kg |
| 6 | `lag2` | netto kg eergisteren | kg |
| 7 | `lag7` | netto kg dezelfde dag vorige week | kg |
| 8 | `gem7` | gemiddelde van `lag1` over 7 dagen (min. 1 waarde) | kg |
| 9 | `gem14` | idem over 14 dagen (min. 1) | kg |
| 10 | `gem28` | idem over 28 dagen (min. 3) | kg |
| 11 | `std7` | standaardafwijking van `lag1` over 7 dagen (min. 2) | kg |
| 12 | `zelfde_weekdag_gem4` | gemiddelde van de vorige 4 keer dezelfde weekdag (min. 1) | kg |
| 13 | `aangeboden_7` | aantal dagen met verkoop in de 7 dagen vóór vandaag | dagen |
| 14 | `dagen_sinds_verkoop` | dagen sinds de laatste dag met verkoop vóór vandaag | dagen |
| 15 | `korting_gem7` | gemiddeld `korting_aandeel` van de 7 dagen vóór vandaag | aandeel 0–1 |
| 16 | `verkoopprijs_lag1` | gemiddelde verkoopprijs gisteren (`dagverkopen().verkoopprijs`) | RMB/kg |
| 17 | `inkoopprijs` | groothandelsprijs van vandaag (annex3) | RMB/kg |
| 18 | `inkoopprijs_rel28` | `inkoopprijs` ÷ gemiddelde inkoopprijs van de 28 dagen vóór vandaag (min. 3) | factor |

`verlies_pct` (annex4; ontbreekt het, dan de mediaan) is geen feature maar wordt gebruikt voor de bestelling.

#### Modellen en bestelling

`maak_model(loss, **kw)` (scikit-learn wordt pas hier geïmporteerd, zodat de backend `bestelmodel.py` zonder
scikit-learn kan importeren):

| Parameter | Waarde |
|---|---|
| `max_iter` | 500 (bovengrens; standaard early stopping, zie AI 1) |
| `learning_rate` | 0.04 |
| `max_leaf_nodes` | 31 |
| `min_samples_leaf` | 40 |
| `l2_regularization` | 1.0 |
| `categorical_features` | `[0]` (`categorie_code`) |
| `random_state` | 0 |

| Model | `loss` | Betekenis |
|---|---|---|
| `mediaan` | `"absolute_error"` | **verwacht**: de helft van de dagen meer, de helft minder |
| `kwantiel` | `"quantile"`, `quantile=KWANTIEL` (0.8) | **veilig**: volstaat op ongeveer 80% van de dagen |

Voorspellingen worden begrensd op minimum 0, en het kwantiel nooit lager dan de mediaan. Daarna:

```text
bestel_kg = veilig / (1 - verlies_pct / 100)          # bestel_kg() in bestelmodel.py
kost      = bestel_kg × inkoopprijs van vandaag        # backend/main.py → bestelvoorstel()
```

Voorbeeld uit `tests/regressie_snapshot.json`: bak 01 (broccoli, verlies 9,26%) op 2023-06-03 → verwacht
17,4 kg, veilig 22,0 kg, bestellen 24,2 kg.

Opslag: `ai/model_bestelling.joblib` (`compress=3`) met `{"features", "mediaan", "kwantiel",
"kwantiel_niveau"}` (beide modellen getraind op train + validatie), `ai/bestel_rapport.json` en
`ai/model_bestelling.json`.

#### `ai/bestel_rapport.json`

Sleutels: `features`, `kwantiel` (0.8), `validatie (jul-dec 2022)` en `test (jan-jun 2023)` (met kleine
letter, anders dan in `model_rapport.json`). Elke periode bevat `alle_producten` en `bak 01 Broccoli`,
`bak 02 Lotuswortel`, `bak 03 Aubergine`, `bak 04 Groene paprika`.

| Veld | Betekenis |
|---|---|
| `dagen` | aantal productdagen |
| `MAE_model_kg` | gemiddelde absolute fout van de mediaan |
| `MAE_vorige_week_kg` | regel *zelfde dag vorige week*: `lag7`, anders `gem7`, anders 0 |
| `MAE_gem7_kg` | regel *gemiddelde van de laatste 7 dagen*: `gem7`, anders 0 |
| `gem_verkoop_kg` | gemiddelde echte verkoop |
| `genoeg_met_bestelling` | aandeel dagen met veilig ≥ echte verkoop (na aftrek van het verlies blijft *veilig* over) |
| `gem_bestelling_kg` | gemiddelde `bestel_kg` |

| Periode · groep | dagen | MAE model | MAE vorige week | MAE gem. 7 d | gem. verkoop | volstond | gem. bestelling |
|---|---|---|---|---|---|---|---|
| validatie · alle producten | 3683 | 7,06 | 9,94 | 8,39 | 18,9 | 73% | 25,03 |
| validatie · bak 01 Broccoli | 176 | 8,74 | 12,95 | 11,10 | 32,2 | 72% | 41,71 |
| validatie · bak 02 Lotuswortel | 166 | 12,09 | 16,28 | 14,94 | 35,0 | 70% | 43,63 |
| validatie · bak 03 Aubergine | 113 | 4,61 | 5,74 | 5,23 | 8,7 | 77% | 13,07 |
| validatie · bak 04 Groene paprika | 175 | 11,21 | 17,89 | 14,88 | 34,1 | 71% | 42,69 |
| **test · alle producten** | 4474 | **4,65** | 6,55 | 5,49 | 14,7 | **78%** | 19,98 |
| test · bak 01 Broccoli | 175 | 4,90 | 7,81 | 6,42 | 19,2 | 82% | 26,41 |
| test · bak 02 Lotuswortel | 175 | 4,81 | 6,70 | 5,93 | 14,7 | 81% | 20,30 |
| test · bak 03 Aubergine | 180 | 4,43 | 6,34 | 5,65 | 15,7 | 74% | 20,30 |
| test · bak 04 Groene paprika | 180 | 6,75 | 10,87 | 8,98 | 25,6 | 82% | 33,05 |

Kg met 2 decimalen en percentages zoals `bestelmodel.py` ze afdrukt; `gem_bestelling_kg` afgerond op 2 decimalen.

### 18.9 7. Draagbare modellen: `ai/draagbaar_model.py`

Een `.joblib`-bestand is een pickle en laadt enkel met (ongeveer) dezelfde scikit-learn-versie als bij het
trainen; de huidige bestanden zijn gemaakt met 1.5.1 (veld `sklearn` in de JSON). Daarom bewaart dit bestand
de bomen als gewone JSON en voorspelt het er zelf mee, met enkel numpy. De train-scripts schrijven de JSON
automatisch mee weg (`schrijf_json`).

#### Formaat (`FORMAAT = "gramiq-pakket-1"`)

```json
{
  "formaat": "gramiq-pakket-1",
  "sklearn": "1.5.1",
  "inhoud": {
    "features": ["product_code", "..."],
    "hoofd": {"__hgb__": {
      "soort": "HistGradientBoostingRegressor",
      "n_features": 20,
      "basis": 288.4,
      "volgorde": [0, 1, 2, "...", 19],
      "categorieen": {"0": [0.0, 1.0, 2.0, 3.0]},
      "bekend": {"0": [0, 1, 2, 3]},
      "bomen": [{"f": [...], "w": [...], "l": [...], "r": [...], "m": [...], "c": {"7": [3], "39": [1]}}, "..."]
    }},
    "marges": {"grenzen": [...], "factoren": [...]},
    "max_horizon_min": 600
  },
  "bron": "model_leeg.joblib",
  "bron_sha256": "9d7b2a7f…"
}
```

- `inhoud` bevat elke sleutel van het joblib-pakket. Een `HistGradientBoostingRegressor` wordt
  `{"__hgb__": {...}}` (`MODEL_SLEUTEL`); de rest blijft gewone JSON.
- `bron_sha256` = SHA-256 van het `.joblib`-bestand waaruit de JSON gemaakt is (de vingerafdruk).

| Veld van `__hgb__` | Betekenis |
|---|---|
| `soort` | altijd `HistGradientBoostingRegressor`; enkel regressie met identiteitslink wordt ondersteund |
| `n_features` | aantal invoerkolommen |
| `basis` | startwaarde van elke voorspelling (`_baseline_prediction` van scikit-learn) |
| `volgorde` | kolomvolgorde zoals de bomen ze zien: categorische kolommen vooraan. Hier staat de categorische kolom al op plaats 0, dus `0 … n-1` |
| `categorieen` | per originele kolom de gekende categoriewaarden; een waarde wordt omgezet naar haar positie in die lijst |
| `bekend` | per kolom (in `volgorde`) de gekende categoriecodes |
| `bomen[].f` | per knoop: −1 = blad, anders de kolom (in `volgorde`) |
| `bomen[].w` | bladwaarde, of de drempel van een numerieke splitsing (`x <= w` gaat links) |
| `bomen[].l`, `bomen[].r` | index van het linker- en rechterkind |
| `bomen[].m` | 1 = een ontbrekende waarde (`NaN`) gaat links |
| `bomen[].c` | enkel bij categorische splitsingen: per knoop de codes die links gaan |

| | `model_leeg.json` → `hoofd` | `model_bestelling.json` → `mediaan` | → `kwantiel` |
|---|---|---|---|
| `n_features` | 20 | 18 | 18 |
| `basis` | 288.4 | 6.154 | 16.783 |
| aantal bomen | 328 | 320 | 210 |
| knopen per boom | 95 | 61 | 61 |
| `categorieen` | `{"0": [0.0, 1.0, 2.0, 3.0]}` | `{"0": [0.0, …, 5.0]}` | idem |

`model_bestelling.json` bevat in `inhoud`: `features`, `mediaan`, `kwantiel` en `kwantiel_niveau` (0.8).

#### Voorspellen zonder scikit-learn: `DraagbaarHGB`

1. `_transformeer(X)`: naar een float-matrix (één rij mag 1-D), controle op het aantal kolommen, kolommen in
   `volgorde`, categoriewaarden → code; een onbekende categorie wordt `NaN`.
2. Per boom vanaf knoop 0: `NaN` volgt `m`; categorische knoop: code in `c` → links, andere gekende code →
   rechts, anders volgt `m`; numerieke knoop: `x <= w` → links.
3. Resultaat = `basis` + de bladwaarden van alle bomen.

Tot `KLEIN` = 32 rijen rekent gewone Python (`_een`), daarboven numpy (`_veel`).

#### Laden: `laad_pakket(naam, map=HIER)`

Geeft `(pakket, bron)`. `bron` verschijnt in `/api/status` als `ai_model_bron`.

| Situatie | Wat er gebeurt | `bron` |
|---|---|---|
| De JSON bestaat en hoort bij het huidige `.joblib` (zelfde `bron_sha256`), of er is geen `.joblib` | JSON laden | `naam.json (draagbaar)` |
| Anders, het `.joblib` laadt (bv. net opnieuw getraind) | `.joblib` gebruiken **en de JSON opnieuw wegschrijven** | `naam.joblib` |
| Anders, er is een oudere JSON | waarschuwing afdrukken, oudere JSON gebruiken | `naam.json (verouderd)` |
| Niets bruikbaar | `RuntimeError` | – |

#### Opdrachtregel

```bash
cd ai
python draagbaar_model.py                 # model_leeg + model_bestelling: .joblib → .json
python draagbaar_model.py --controleer    # idem + vergelijken met scikit-learn
python draagbaar_model.py model_leeg      # enkel één model
```

Het script **schrijft de JSON-bestanden altijd opnieuw** en heeft een scikit-learn nodig die de `.joblib`
kan laden. `--controleer` vergelijkt per model 20.000 willekeurige rijen (rond de drempels, met `NaN` en
onbekende categorieën; numpy-pad) en 300 losse rijen (Python-pad) met scikit-learn. Enkel een verschil van
exact 0 is `OK`; anders `FOUT` en exitcode 1.

### 18.10 8. Experiment gesimuleerd vs echt: `ai/vergelijk_sim_echt.py`

Vraag: is gesimuleerde vraag (zoals in de vorige versie, zie [hoofdstuk 24](#24-vorige-versie-v2))
goed genoeg om AI 1 te trainen? Zelfde weegschaalsimulatie, features en `maak_model()`; enkel de klanten
verschillen.

| Model | Trainingsdata |
|---|---|
| `A_echt` | willekeurige steekproef (`random_state=0`) uit de echte samples van train + validatie, even groot als B |
| `B_gesimuleerd` | 365 dagen (`SIM_DAGEN`) vanaf 2024-01-01 met klanten per uur via een Poisson-proces volgens het gemiddelde uurprofiel per weekdag (jul 2020 – dec 2022), met een dagfactor lognormaal(0, 0,2) en een uurfactor lognormaal(0, 0,15), hoeveelheid getrokken uit de echte aankopen; de eerste 80% van de dagen |

Beide worden getest op de echte testperiode en op de laatste 20% van de gesimuleerde dagen. Toevalsgenerator:
seed 123. Duur volgens de docstring: ±10 min.

Resultaten uit `ai/vergelijking_sim_echt.json` (`trainrijen`: 182208), in minuten:

| Model · testdata | MAE | MAE bak < 25% | baseline | baseline bak < 25% | AI zegt 30–60: echte mediaan | bias | rijen |
|---|---|---|---|---|---|---|---|
| A_echt · echt | 81,2 | 49,6 | 122,6 | 80,9 | 50,0 | −15,1 | 110437 |
| A_echt · gesimuleerd | 73,9 | 36,9 | 137,9 | 65,5 | 46,2 | +9,7 | 45324 |
| B_gesimuleerd · echt | 121,3 | 53,4 | 122,6 | 80,9 | 53,0 | −74,5 | 110437 |
| B_gesimuleerd · gesimuleerd | 67,5 | 37,3 | 137,9 | 65,5 | 46,5 | −9,1 | 45324 |

Afgerond op 1 decimaal. *bias* = gemiddelde van voorspeld − echt (negatief = te vroeg leeg). `label_verdeling`: mediaan van het label
368,3 min (echt) tegenover 241,4 min (gesimuleerd); aandeel labels ≥ 600: 0,273 tegenover 0,058. Een model op
gesimuleerde vraag scoort mooi op gesimuleerde dagen, maar slecht op echte.

### 18.11 9. Grafiek: `ai/visualiseer.py`

```bash
python visualiseer.py --bak 01 --dag 2023-06-10   # standaardwaarden
```

Laadt `model_leeg` via `laad_pakket` (werkt met elke scikit-learn-versie) en de samples van die bak en dag
uit `data/samples_echt.csv.gz`. Boven: het gefilterde gewicht (`gewicht`) in kg. Onder: de foutmarge, het
echte label, de AI-voorspelling en de baseline (afgekapt op 1,5 × het grootste label). Uitvoer:
`ai/voorbeeld_voorspelling.png`. Zonder samples voor die bak en dag stopt het script met een melding.

### 18.12 10. Hoe de backend de modellen gebruikt

Details per route staan in [hoofdstuk 15](#15-backend) en [hoofdstuk 16](#16-rest-api-van-de-backend).

**Bij het starten** (`backend/main.py`, op moduleniveau):

| Wat | Hoe | Als het mislukt |
|---|---|---|
| AI 1 | `laad_pakket("model_leeg", AI_MAP)` + `model_rapport.json` | `MODEL = None`, waarschuwing; de backend rekent met `baseline_min` |
| Vraagprofiel | `laad_vraagprofiel()` → `PROFIELEN` | `{}`: de vijf profiel-features worden `NaN` |
| AI 2 | `laad_pakket("model_bestelling", AI_MAP)` + `bestel_rapport.json` + `bestelmodel.bouw_features()` (geïndexeerd op `item_code`, `datum`) | `BESTEL = None`, waarschuwing; geen bestelvoorstel |

AI 1 heeft live geen CSV nodig; AI 2 wel (`bouw_features()`, en de echte verkoop van vandaag via
`echte_data.transacties()`). Na hertrainen moet de backend herstarten.

**Per meting** (`verwerk()`): `BakHistoriek.voeg_toe(t, ruw - tarra)`, en één keer per minuut
`features()` → `voorspel()`:

- met model en een `product_code`: `MODEL["hoofd"].predict()`, begrensd op 0–600, marge met `pas_marges_toe`,
  `methode` = `"AI (gradient boosting)"`;
- anders (geen model, of een product zonder `ai_code`): `baseline_min` voor voorspelling en marge,
  `methode` = `"baseline (gewicht / verbruik)"`;
- `tel_open_minuten_op()` maakt er `leeg_om`, `leeg_vroegst` en `leeg_laatst` van.

**Bestelvoorstel** (`bestelvoorstel(item_code, datum)`, met cache per product en dag): `verwacht_kg`,
`veilig_kg`, `verlies_pct`, `bestel_kg`, `inkoopprijs_per_kg`, `kost`, `vorige_week_kg`.

**AI-lab** (`/api/lab/leeg`): bouwt de 20 features uit het vraagprofiel × `drukte` en roept dezelfde
`BakHistoriek._profiel_features()` en `voorspel()` aan.

**De rapporten zijn een interface.** De sleutels `Test (jan-jun 2023)` (in `model_rapport.json`) en
`test (jan-jun 2023)` → `alle_producten` (in `bestel_rapport.json`) worden letterlijk gelezen door
`backend/main.py` (`/api/model`, `/api/lab/leeg`, `/api/bestelling`, `/api/lab/bestelling`, de referentie van
`AiMonitor`), `ops/onderhoud.py` (`rapport`), `tests/test_regressie.py` en het dashboard
(`frontend/src/App.jsx`, `AiLab.jsx`). Verander je de periodes, pas dan ook die namen aan.

### 18.13 11. Hertrainen

Enkel nodig na een wijziging aan de data, `PRODUCTEN`, de features of de modelinstellingen. Duur volgens de
[README van het prototype](../real_data_prototype/GramIQ_RealData/README.md):

```bash
cd real_data_prototype/GramIQ_RealData/ai
pip install -r requirements.txt          # scikit-learn: enkel nodig om te trainen
python genereer_dataset.py               # ±9 min → data/samples_echt.csv.gz + data/vraagprofiel.json
python train_model.py                    # ±1 min → ai/model_leeg.joblib + .json + model_rapport.json
python bestelmodel.py                    # ±7 min → ai/model_bestelling.joblib + .json + bestel_rapport.json
python visualiseer.py                    # optioneel → ai/voorbeeld_voorspelling.png
python draagbaar_model.py --controleer   # JSON opnieuw + vergelijken met scikit-learn
cd .. && python -m pytest                # regressie + kwaliteitsdrempels
```

Heb je `data/samples_echt.csv.gz` al en veranderde er niets aan de data of de features, dan kan je
`genereer_dataset.py` overslaan. `requirements.txt` legt geen versies vast: noteer welke scikit-learn je
gebruikt (de JSON doet dat in het veld `sklearn`).

Bestanden die veranderen en mee in de commit horen: `data/vraagprofiel.json`, `ai/model_leeg.joblib`,
`ai/model_leeg.json`, `ai/model_rapport.json`, `ai/model_bestelling.joblib`, `ai/model_bestelling.json`,
`ai/bestel_rapport.json`, eventueel `ai/voorbeeld_voorspelling.png` en `tests/regressie_snapshot.json`.

#### Controle achteraf: `tests/test_regressie.py`

| Test | Wat |
|---|---|
| `test_voorspellingen_gelijk_aan_momentopname` | 5 scenario's van `/api/lab/leeg` en 4 van `/api/lab/bestelling` moeten gelijk blijven aan `tests/regressie_snapshot.json` (getallen tot op 0,15) |
| `test_model_beter_dan_simpele_regel` | uit de rapporten: `MAE_model_bak_laag` < `MAE_baseline_bak_laag`, `MAE_model_min` < `MAE_baseline_min`, `dekking_marge` ≥ 0,75; bestelling: `MAE_model_kg` < `MAE_vorige_week_kg`, `genoeg_met_bestelling` ≥ 0,70 |
| `test_api_contract_dashboard` | de velden die het dashboard gebruikt bestaan nog |

Na hertrainen verandert de uitvoer bewust: maak een nieuwe momentopname met
`python -m pytest --nieuwe-snapshot` (de test schrijft het bestand en wordt overgeslagen), controleer de
cijfers en leg in de commit uit waarom ze veranderden. De drempeltest is de go/no-go: zie
[productie/AIOPS.md](../productie/AIOPS.md#hertrainen-wanneer-en-hoe) en
[hoofdstuk 23](#23-tests-en-ci).

### 18.14 12. Aandachtspunten in de code

| Waar | Wat |
|---|---|
| `train_model.py`, `bestelmodel.py` → `main()` | De rapportcijfers horen bij het model dat enkel op train getraind is; het opgeslagen model is opnieuw getraind op train + validatie. De foutmarge van AI 1 is geleerd met het train-model en wordt op het finale model toegepast |
| `features.py` → `tel_open_minuten_op()` | De docstring zegt dat zondag overgeslagen wordt, maar `GESLOTEN_WEEKDAGEN` is leeg: elke dag telt |
| `features.py` → `BakHistoriek.__init__()` | De docstring zegt dat de training zonder `product` werkt, maar `maak_samples()` geeft `product` en `product_code` mee; enkel het AI-lab laat ze weg |
| `weegschaal_model.py` → `simuleer_bak()` | Bij een product met `tros=True` en een gekend gewicht wordt per tros maar één stukgewicht weggenomen. Geen huidig product gebruikt `tros` |

---

## 19. Frontend: het React-dashboard

Voor wie het dashboard in `real_data_prototype/GramIQ_RealData/frontend/` wil begrijpen of aanpassen. Je vindt
hier de opbouw van de componenten, welke API-routes ze aanroepen en hoe vaak, hoe login, beheerderscode en
fouten werken, en hoe je bouwt, ontwikkelt en een paneel of tabblad toevoegt. Paden zonder map ervoor zijn
relatief tegenover `real_data_prototype/GramIQ_RealData/`.

Wat elk getal betekent voor een gebruiker, staat in
[UITLEG_DASHBOARD.md](../real_data_prototype/GramIQ_RealData/UITLEG_DASHBOARD.md) en
[GEBRUIKERSHANDLEIDING.md](../productie/GEBRUIKERSHANDLEIDING.md). De routes zelf staan in [hoofdstuk 16](#16-rest-api-van-de-backend).

### 19.1 Technologie en bestanden

`frontend/package.json` (naam `gramiq-frontend`, versie `1.0.0`, `"type": "module"`):

| Pakket | Bereik in `package.json` | Versie in `package-lock.json` | Waarvoor |
|---|---|---|---|
| `react`, `react-dom` | `^18.2.0` | 18.3.1 | De componenten |
| `recharts` | `^2.12.0` | 2.15.4 | Alle grafieken |
| `vite` (dev) | `^8.4.1` | 8.4.1 | Ontwikkelserver en bouwen (vraagt Node `^20.19.0 \|\| >=22.12.0`) |
| `@vitejs/plugin-react` (dev) | `^6.3.1` | 6.3.1 | JSX en hot reload |

| Script | Commando | Wat het doet |
|---|---|---|
| `npm run dev` | `vite` | Ontwikkelserver op poort 3000 met hot reload |
| `npm run build` | `vite build` | Bouwt `frontend/dist/` |
| `npm run preview` | `vite preview` | Toont de gebouwde versie zonder backend |

| Bestand | Inhoud |
|---|---|
| `frontend/index.html` | Titel *GramIQ Dashboard*, `<div id="root">` en `<script type="module" src="/src/main.jsx">` |
| `frontend/vite.config.js` | Plugin `react()`, `build.chunkSizeWarningLimit: 800`, `server.port: 3000`, `server.proxy: { '/api': 'http://127.0.0.1:8000' }` |
| `src/main.jsx` | Rendert `<App />` in `#root`, binnen `React.StrictMode`, en laadt `index.css` |
| `src/App.jsx` | `App` (login of dashboard), `Dashboard` (tabbladen en het tabblad *Live winkel*) en zijn panelen |
| `src/AiLab.jsx` | Het tabblad *AI-lab*: `LeegLab` en `BestelLab` |
| `src/Beheer.jsx` | Het tabblad *Beheer*: weegschalen, nieuw product, logboek |
| `src/Login.jsx` | De aanmeldpagina |
| `src/schrijf.js` | `schrijf()`: de enige functie die naar de backend schrijft |
| `src/index.css` | Algemene opmaak, statusbalk, tabs, AI-lab (`lab-*`), aanmeldpagina (`login-*`) |
| `frontend/dist/` | De gebouwde versie (staat in git), plus het merkbestand `.bron-sha256` |

### 19.2 Componentenboom

```mermaid
flowchart TD
    main["main.jsx"] --> App
    App -- "login vereist en niet aangemeld" --> Login
    App -- "anders" --> Dashboard
    Dashboard --> StatusBalk
    Dashboard -- "#live (standaard)" --> BakKaart["BakKaart (één per bak)"]
    Dashboard -- "#live" --> Grafiek["LineChart (recharts)"]
    Dashboard -- "#live" --> BestelPaneel --> BevestigCel["BevestigCel (één per bak)"]
    Dashboard -- "#live" --> AiKwaliteit
    Dashboard -- "#lab" --> AiLab --> LeegLab & BestelLab
    Dashboard -- "#beheer" --> Beheer --> WeegschaalRij & NieuwProduct
```

Hulpcomponenten: `Rij` (label links, waarde rechts) in `App.jsx`; `Veld` en `Pil` en de hook `useVertraagd`
in `AiLab.jsx`.

### 19.3 Het API-adres

`src/App.jsx` → `const API = import.meta.env.VITE_API_URL || ''`. Leeg betekent: hetzelfde adres als het
dashboard. Elke component krijgt dat adres mee als prop `api` en plakt er het pad achter (`${api}/api/...`).

- **Gebouwde versie**: de backend serveert het dashboard zelf, dus `/api/...` gaat naar dezelfde server.
- **`npm run dev`**: de Vite-proxy stuurt alles onder `/api` door naar `http://127.0.0.1:8000`.
- **`VITE_API_URL`** (bv. `VITE_API_URL=http://192.168.0.10:8000 npm run dev`): de browser vraagt die
  backend rechtstreeks, dus cross-origin. Dan moet de backend de herkomst van het dashboard toelaten met
  `GRAMIQ_CORS_ORIGINS`. De CORS-instelling in `backend/main.py` laat enkel `GET` toe: lezen werkt, schrijven
  (bevestigen, beheer, aanmelden) wordt door de preflight geweigerd. De `fetch`-aanroepen sturen ook geen
  cookies mee naar een ander adres, dus dit werkt enkel met een backend zonder login.

### 19.4 Verversen: alle aanroepen

`Dashboard` blijft gemonteerd zolang je aangemeld bent. Zijn timers lopen dus ook door terwijl je op het
tabblad *AI-lab* of *Beheer* staat.

| Route | Methode | Wanneer | Waar |
|---|---|---|---|
| `/api/sessie` | GET | 1× bij het laden | `App` → `controleer` |
| `/api/status` | GET | meteen, daarna elke 2 s | `Dashboard` |
| `/api/bakken` | GET | meteen, daarna elke 1 s | `Dashboard` → `fetchData` |
| `/api/historiek/{geselecteerd}` | GET | direct na `/api/bakken`, in dezelfde `fetchData` | `Dashboard` → `fetchData` |
| `/api/bestelling` | GET | meteen, elke 5 s, en na een bevestiging | `Dashboard` → `haalBestelling` |
| `/api/aiops` | GET | meteen, daarna elke 10 s | `Dashboard` |
| `/api/model` | GET | 1× | `Dashboard` |
| `/api/login` | POST | knop *Aanmelden* | `Login` → `aanmelden` |
| `/api/logout` | POST | knop *Afmelden* | `App` → `afmelden` |
| `/api/bestelling/{bak}` | POST | knop *Bevestig* | `BevestigCel` → `bevestig` |
| `/api/lab/leeg?bak=&kg=&tijd=&weekdag=&drukte=&bijgevuld=` | GET | 160 ms na de laatste wijziging | `LeegLab` via `useVertraagd` |
| `/api/lab/producten` | GET | 1× bij het openen van het tabblad | `BestelLab` |
| `/api/lab/bestelling?product=&datum=` | GET | 120 ms na de laatste wijziging | `BestelLab` via `useVertraagd` |
| `/api/weegschalen`, `/api/producten`, `/api/wijzigingen?limiet=20` | GET | bij het openen van het tabblad en na elke wijziging | `Beheer` → `laad` |
| `/api/weegschalen/{id}` | PUT | knop *Opslaan* | `WeegschaalRij` → `opslaan` |
| `/api/producten` | POST | knop *Product toevoegen* | `NieuwProduct` → `toevoegen` |

Eén open dashboard doet zo per minuut 30 + 60 + 60 + 12 + 6 = 168 verzoeken. De standaard rate limit van de
backend is 1200 per minuut per IP-adres (`GRAMIQ_RATE_LIMIT`, zie `backend/config.py`).

`/api/historiek/{bak}` wordt zonder `uren` gevraagd, dus met de standaard van de backend: 4 uur tot de laatste
meting. Klik je op een andere bak, dan start het effect opnieuw (afhankelijkheid `[geselecteerd]`).

In `npm run dev` voert `React.StrictMode` elk effect bij het laden twee keer uit; dubbele verzoeken bij het
laden zijn daar normaal.

### 19.5 App en Login

`src/App.jsx` → `App`:

| `sessie` | Wat je ziet |
|---|---|
| `undefined` (nog geen antwoord) | niets |
| `login_vereist` en niet `aangemeld` | `Login` |
| anders | `Dashboard` |

Lukt `/api/sessie` niet (backend weg), dan zet `App` de sessie op
`{ login_vereist: false, aangemeld: true, offline: true }` en toont het dashboard, dat dan *Backend niet
bereikbaar* meldt. De knop *Afmelden* bestaat enkel als `login_vereist` waar is: `afmelden` stuurt
`POST /api/logout` (een fout wordt genegeerd) en zet `aangemeld` op `false`.

`src/Login.jsx` → `Login` heeft de state `gebruiker`, `wachtwoord`, `fout` en `bezig`. *Aanmelden* stuurt
`{ gebruiker: gebruiker.trim(), wachtwoord }` via `schrijf()`. De backend zet een sessiecookie `gramiq_sessie`
(HttpOnly, SameSite=Strict, 12 uur); de pagina zelf bewaart geen wachtwoord en maakt het veld na elke poging
leeg. Bij een fout verschijnt de tekst van de backend in `.login-fout`, bv. *Gebruikersnaam of wachtwoord
klopt niet* (401) of *Te veel foute pogingen, probeer over een minuut opnieuw* (429).

#### Sessie verlopen (401)

Enkel de status-poll kijkt naar de statuscode: `Dashboard` → `useEffect` met `/api/status` roept bij 401
`onVerlopen()` op, en `App` toont opnieuw de aanmeldpagina. Dat gebeurt na 12 uur of na een herstart van de
backend (sessies staan enkel in het geheugen). Lukt het verzoek helemaal niet, dan wordt `status` `null`.

De andere aanroepen kijken niet naar `r.ok` (behalve `/api/historiek`, AI-lab en `schrijf()`): bij een
foutantwoord komt het JSON-object `{ "detail": ... }` in de state terecht. Zie
[Bekende beperkingen](#1916-bekende-beperkingen).

### 19.6 Tabbladen

`Dashboard` leest het tabblad uit de hash van de URL (`tabUitHash`): `#lab` → *AI-lab*, `#beheer` → *Beheer*,
al de rest → *Live winkel*. Een `hashchange`-listener volgt de wijzigingen; de tabs zijn gewone links
(`<a href="#lab">`) met `aria-current="page"` op het actieve tabblad. Omdat de hash nooit naar de server gaat,
heeft de backend geen aparte route per tabblad nodig.

`AiLab` en `Beheer` worden pas gemaakt als hun tabblad actief is, en afgebroken als je wegklikt. Hun state
(ook de ingevulde beheerderscode) is dan weg.

### 19.7 Tabblad Live winkel

#### StatusBalk

| `status` | Tekst |
|---|---|
| `undefined` | *Verbinden met de backend …* |
| `null` | rode stip, *Backend niet bereikbaar. Draait start.py nog?* |
| object | groene of rode stip + *MQTT verbonden / niet verbonden* (`mqtt.verbonden`), aantal ontvangen metingen (`mqtt.berichten`), *winkeltijd* uit `simulatietijd` (of *wachten op de simulator …*), *AI-model geladen* of *geen AI-model (baseline)* (`ai_model`), en de knop *Afmelden* |

#### BakKaart

Eén kaart per sleutel in het antwoord van `/api/bakken`; een klik maakt die bak `geselecteerd` (standaard
`'01'`). Velden: `product`, `status`, `pct_vol` (vulbalk, begrensd op 0–100), `gewicht_gram`, `stuks`,
`voorspelling.verbruik_g_per_min`, `gewicht_ruw_gram` en `timestamp`.

Het blok *AI-voorspelling: leeg om*:

| Toestand | Tekst |
|---|---|
| geen `voorspelling` | *Nog te weinig data (min. 10 min)…* |
| `status` is `leeg` | *Nu leeg* |
| anders | uur uit `leeg_om`, *(over N min)*, *marge* `leeg_vroegst` – `leeg_laatst`, en *volgende openingsdag* als de datum van `leeg_om` verschilt van die van `timestamp` |

Statuskleuren (`STATUS` in `App.jsx`, dezelfde in `AiLab.jsx`). De regels zelf staan in `backend/main.py` →
`bepaal_status`:

| Code | Kleur | Label |
|---|---|---|
| `ok` | `#27ae60` | In orde |
| `laag` | `#f39c12` | Binnenkort bijvullen |
| `kritiek` | `#e74c3c` | Nu bijvullen! |
| `leeg` | `#7f1d1d` | LEEG |

#### Grafiek

Een recharts-`LineChart` met de data van `/api/historiek/{geselecteerd}`: `gewicht` als blauwe `stepAfter`-lijn
op de linkeras (in kg), `voorspelling_min` als oranje stippellijn op de rechteras (in minuten, `connectNulls`).
De x-as is `tijd` (`UU:MM`).

#### BestelPaneel en BevestigCel

`BestelPaneel` toont het antwoord van `/api/bestelling`:

- `beschikbaar` is `false`: *Geen bestelmodel geladen* met de hint `cd ai && python bestelmodel.py`;
- geen bakken: *Wachten op metingen…*;
- anders een tabel per bak: `verwacht_kg`, `verlies_pct`, `bestel_kg`, `inkoopprijs_per_kg`, `kost`,
  `verkocht_tot_nu_kg` met een balkje (groen, rood vanaf 100% van `bestel_kg`) en de kolom *Jouw bestelling*;
  onderaan het totaal van `kost` en de testcijfers uit `test` (`MAE_model_kg`, `MAE_vorige_week_kg`,
  `genoeg_met_bestelling`). Het percentage in de uitleg komt uit `kwantiel`.

`BevestigCel` (state `kg`, `reden`, `bewerk`, `bezig`, `fout`) is het menselijk toezicht:

- Het veld start met `bevestigd.besteld_kg`, of anders met `bestel_kg`. Het aanvaardt 0 tot 1000, stap 0,1;
  een komma mag.
- Wijkt de waarde meer af dan `max(0.5, 0.1 * bestel_kg)`, dan verschijnt een verplichte keuzelijst met de
  redenen uit `redenen` van de backend. Dat is dezelfde grens als `backend/main.py` → `afwijking_groot`,
  maar de backend rondt de invoer eerst af op 0,1 kg; vlak op de grens kan het formulier dus een reden vragen
  die de backend niet nodig vindt.
- *Bevestig* stuurt `POST /api/bestelling/{bak}` met `{ besteld_kg, reden }` (`reden` is `null` zonder grote
  afwijking) en ververst daarna `/api/bestelling`. Een fout van de backend verschijnt in rood onder de cel.
- Is er al een bevestiging, dan toont de cel een vinkje met *N kg*, de reden en *bevestigd UU:MM* (uit `bevestigd_op`,
  de klok van de server), met de knop *Wijzig*.
- De `key` is `${data.datum}-${id}`: op een nieuwe dag begint de cel opnieuw.

#### AiKwaliteit

Toont `/api/aiops` (zie `backend/aiops.py` en [../productie/AIOPS.md](../productie/AIOPS.md)): de totale
status in de titel, de lijst `alarmen` in rood, en vier blokken met elk een eigen status.

| Blok | Velden |
|---|---|
| Wanneer leeg? | `leeg_model`: `leeg_momenten`, `mae_model_min`, `mae_baseline_min`, `dekking_marge`, met `referentie_test` tussen haakjes |
| Bestelling | `bestelmodel`: `dagen`, `volstond`, `mae_kg`, met `referentie_test.volstond` |
| Weegschalen | `datakwaliteit`: `ontvangen`, `geweigerd`, `stille_weegschalen` |
| Medewerkers beslissen | `menselijk_toezicht`: `bevestigd`, `aangepast_pct`, de eerste sleutel van `redenen` (de code, met `_` vervangen door spaties) |

| Code (`AIOPS_STATUS`) | Kleur | Label |
|---|---|---|
| `ok` | `#27ae60` | In orde |
| `onvoldoende_data` | `#95a5a6` | Nog te weinig gegevens |
| `waarschuwing` | `#f39c12` | Opvolgen |
| `alarm` | `#e74c3c` | Alarm |

Onderaan de pagina staat de regel over het AI-model uit `/api/model`: met `geladen` en het rapport
`Test (jan-jun 2023)` de fout `MAE_model_min` naast `MAE_baseline_min`, anders *Geen AI-model geladen*.

### 19.8 Tabblad AI-lab

`src/AiLab.jsx` → `AiLab` toont `LeegLab` en `BestelLab`. Beide gebruiken `useVertraagd(url, wacht)`: die
vraagt `url` pas op als de invoer `wacht` ms stilstaat, breekt een oudere vraag af met een `AbortController`,
houdt het vorige resultaat zichtbaar zolang `bezig` waar is (klasse `bezig`, doorzichtiger), en zet bij een
foutantwoord de `detail`-tekst van de backend (of de statustekst) in `fout`.

#### LeegLab: wanneer is de bak leeg?

State en invoer:

| State | Standaard | Invoer |
|---|---|---|
| `bak` | `'01'` | vier knoppen; bij een andere bak wordt `kg` begrensd op de capaciteit |
| `kg` | `4` | schuif 0 tot `cap`, stap 0,1 |
| `tijd` (minuten na middernacht) | `16 * 60 + 30` | schuif 9:00 tot 21:50, stap 10 min |
| `weekdag` | `5` (Za) | knoppen Ma–Zo, 0 = maandag |
| `drukte` | `1.3` | schuif 0,3 tot 3, stap 0,1 |
| `bijgevuld` | `'08:30'` | tijdveld 08:00–21:59; leeg maken zet het terug op `08:30` |

De constante `BAKKEN` (id, naam, emoji, `cap` in kg, `stuk` in g) is een kopie van `ai/weegschaal_model.py` →
`PRODUCTEN`: Broccoli 15 kg / 400 g, Lotuswortel 15 kg / 450 g, Aubergine 10 kg / 250 g, Groene paprika
12 kg / 60 g. Pas je daar iets aan, pas dan ook deze lijst aan.

Knoppen: *Verras me* (`verras`: willekeurige bak, 0,4 kg tot 75% van de capaciteit, 9u30–21u in stappen
van 10 min, willekeurige dag, drukte 0,5–2) en vier voorbeelden (`PRESETS`):

| Voorbeeld | Bak | kg | Tijd | Weekdag | Drukte |
|---|---|---|---|---|---|
| Zaterdagpiek | 01 | 6 | 17:00 | 5 | 1,4 |
| Rustige ochtend | 03 | 7 | 09:40 | 1 | 0,7 |
| Bijna leeg | 04 | 1,2 | 18:10 | 4 | 1,2 |
| Vlak voor sluiting | 02 | 3 | 21:20 | 6 | 1 |

Uitvoer uit het antwoord van `/api/lab/leeg`:

- `voorspelling.binnen_horizon`: *Leeg om* `leeg.tekst` (of *Nu leeg* als `pct_vol` onder 3 ligt), *over N
  min*, de marge `vroegst.tekst` – `laatst.tekst`, en een opmerking over de nacht als `leeg.dag` groter is dan
  0. Anders: *Ruim genoeg*, *nog meer dan 10 openingsuren voorraad*.
- Twee balken: AI (`voorspelling.minuten`) naast *Simpel* (`baseline_min`).
- Een grafiek van `verloop` (`min`, `kg`, `tekst`): blauwe band van `minuten_min` tot `minuten_max`, een lijn
  *AI: leeg* en een grijze lijn *simpel* (enkel als `baseline_min` onder 600 ligt).
- *Wat de AI ziet*: een keuze uit `kenmerken` (gewicht, verbruik 30 en 120 min, `verwacht_60`, `drukte`,
  `profiel_min`, `min_tot_sluiting`, `min_sinds_bijvulling`).
- De testcijfers uit `test` (`MAE_model_bak_laag`, `MAE_baseline_bak_laag`, `dekking_marge`).

#### BestelLab: hoeveel bestellen?

- Bij het openen: `/api/lab/producten`. Lukt dat niet, dan geldt `{ beschikbaar: false, producten: [] }`;
  zonder bestelmodel toont de kaart *Het bestelmodel is niet geladen in de backend.*
- State `product` (standaard `102900005116714`, broccoli) en `datum` (standaard `'2023-06-01'`).
- De keuzelijst heeft twee groepen: *De vier bakken* (producten met `bak`) en *Andere producten van de winkel*.
- De pijlknoppen links en rechts verschuiven een dag binnen `van` – `tot`. *Willekeurige dag* kiest tussen `van` en `tot`,
  *Dag uit de testperiode* tussen `test_vanaf` en `tot`.
- Uitvoer: een badge (*Trainingsperiode* of *Testperiode*, uit `gezien_tijdens_training`), vier tegels
  (`verwacht_kg`, `veilig_kg`, `bestel_kg` met `verlies_pct`, `kost` met `inkoopprijs_per_kg`), wat er echt
  verkocht werd (`echt_kg`, `aangeboden`, `volstond`, `fout_kg`, `vorige_week_kg`, `fout_vorige_week_kg`), een
  grafiek van `reeks` (staven `echt_kg`, de laatste dag donker; lijnen `verwacht_kg` en `bestel_kg`) en de
  testcijfers.

### 19.9 Tabblad Beheer

`src/Beheer.jsx` → `Beheer` heeft de state `code`, `weegschalen`, `producten`, `log` en `versie`. `laad()`
haalt de drie lijsten op. Na een geslaagde wijziging roept `herlaad()` `laad()` op en verhoogt `versie`; die
zit in de `key` van elke `WeegschaalRij`, zodat alle rijen opnieuw beginnen met de waarden uit de database.

**De beheerderscode** wordt getypt in een wachtwoordveld en staat enkel in de React-state (niet in
`localStorage`, niet in een cookie). `schrijf()` stuurt ze als header `X-GramIQ-Beheer`, maar enkel als ze niet
leeg is. De backend (`backend/beveiliging.py` → `controleer_beheer`) vraagt ze enkel als
`GRAMIQ_BEHEER_WACHTWOORD` ingesteld is; na 10 foute codes per IP per minuut antwoordt hij 429.

**WeegschaalRij** (één per weegschaal): naam (max. 40 tekens), product (`— geen product —` = `null`), tarra
in gram (−5000 tot 50000) en actief. *Opslaan* is enkel actief als er iets veranderde, en stuurt enkel de
gewijzigde velden met `PUT /api/weegschalen/{id}`. Onder de knop verschijnt *Opgeslagen* in groen of de fout
in rood. Kolom *Laatste meting* = `laatst_gezien`.

**NieuwProduct**: naam (verplicht, max. 40), gewicht per stuk (1–20000 g), volle bak (1–100000 g), spreiding
per stuk (optioneel, 0–10000 g), kassacode (optioneel) en *per tros*. Lege optionele velden gaan niet mee.
`POST /api/producten`; bij succes: *&lt;naam&gt; toegevoegd. Koppel het hierboven aan een weegschaal.*

**Logboek**: de laatste 20 rijen van `/api/wijzigingen`: `tijdstip`, `actie` (eerste `_` vervangen door een
spatie) en `details`.

### 19.10 Schrijven: `schrijf()`

`src/schrijf.js` → `schrijf(api, methode, pad, body, beheerCode)` is de enige plek die POST of PUT doet:

- altijd `Content-Type: application/json` en `JSON.stringify(body)`; de backend weigert iets anders (415) en
  controleert dat het verzoek van het dashboard zelf komt (`Origin`/`Sec-Fetch-Site`, anders 403);
- `X-GramIQ-Beheer` enkel als `beheerCode` gegeven is;
- de sessiecookie stuurt de browser zelf mee (zelfde adres);
- is het antwoord niet `ok`, dan gooit `schrijf()` een `Error` met de tekst van de backend. Is `detail` een
  lijst (422 van de backend: `{ veld, fout }`), dan wordt dat `veld: fout`, met `body.` vooraan weggelaten en
  `·` tussen meerdere fouten. Zonder `detail`: `Fout <status>`.

### 19.11 Opmaak

`src/index.css` gebruikt gewone klassen. Veel kaarten in `App.jsx` en `Beheer.jsx` hebben inline `style`. De
backend staat dat toe: zijn Content-Security-Policy heeft `style-src 'self' 'unsafe-inline'` en
`script-src 'self'` (`backend/beveiliging.py` → `CSP`). Gebruik dus geen scripts of lettertypes van een
ander domein: die blokkeert de CSP in de gebouwde versie.

| Klassen | Voor |
|---|---|
| `.pagina` | Paginamarge (40 px, 20/16 px onder 640 px breed) |
| `.statusbalk`, `.stip.groen` (pulseert, niet bij *reduced motion*), `.stip.rood` | Statusbalk |
| `.tabs a[aria-current="page"]` | Actief tabblad |
| `.lab`, `.lab-kaart`, `.lab-knop` (`.accent`), `.lab-segment`, `.lab-tijd`, … | AI-lab, ook gebruikt in Beheer en `BevestigCel` |
| `.login`, `.login-kaart`, `.login-fout`, `.afmelden` | Aanmeldpagina en de knop *Afmelden* |

### 19.12 Hoe de backend het dashboard serveert

`backend/main.py` zet `DASHBOARD_MAP` op `frontend/dist`. Bestaat `frontend/dist/index.html`, dan koppelt hij
als allerlaatste route `StaticFiles(directory=DASHBOARD_MAP, html=True)` op `/`; de API-routes gaan dus voor.
Bestaat dat bestand niet, dan geeft `GET /` het statusobject van `/api/status`. Het dashboard zelf (HTML, JS,
CSS) laadt zonder login; enkel `/api/...` vraagt een login als die ingesteld is.

### 19.13 Bouwen en `dist/.bron-sha256`

`npm run build` schrijft `dist/index.html`, `dist/assets/index-<hash>.js` (±588 kB, recharts zit erin) en
`dist/assets/index-<hash>.css`. `chunkSizeWarningLimit: 800` voorkomt de waarschuwing over het grote bestand.
Vite maakt `dist/` eerst leeg, dus ook `dist/.bron-sha256` verdwijnt bij een bouw met de hand.

`start.py` (hoofdmap) → `zorg_voor_dashboard` beslist of er opnieuw gebouwd wordt:

1. `dashboard_bronnen()` verzamelt de bestanden uit `DASHBOARD_BRONNEN`: `index.html`, `package.json`,
   `package-lock.json`, `vite.config.js` en alles in `src/` (relatief tegenover `frontend/`).
2. `sha256_van()` maakt er één SHA-256 van: per bestand, gesorteerd, het relatieve pad (met `/`) en de inhoud
   met `\r\n` vervangen door `\n`. Zo telt het verschil in regeleindes tussen Windows en Linux niet mee.
3. Is `dist/index.html` er en is de inhoud van `dist/.bron-sha256` gelijk aan die vingerafdruk, en is
   `--bouw` niet gegeven: *dashboard is klaar*, niets te doen.
4. Anders, zonder `npm` op het PATH: de meegeleverde `dist/` wordt gebruikt (met een melding), of, zonder
   `dist/index.html`, een melding dat er geen dashboard is.
5. Met `npm`: `npm install --no-audit --no-fund` (enkel als `frontend/node_modules` ontbreekt), dan
   `npm run build`. Lukt een van beide niet, dan blijft de oude `dist/` in gebruik. Lukt alles, dan schrijft
   `start.py` de vingerafdruk in `dist/.bron-sha256`.

Wie de code aanpast en `dist/` mee in git zet, laat `start.py` dus best één keer bouwen (bv.
`python start.py --bouw --installeer`), zodat het merkbestand klopt. Een nieuwe map buiten deze lijst (bv.
`public/`) telt niet mee in de vingerafdruk; voeg ze dan toe aan `DASHBOARD_BRONNEN` in `start.py`.

In CI bouwt de job `frontend` in `.github/workflows/tests.yml` het dashboard met Node 22: `npm ci`,
`npm audit --audit-level=moderate` en `npm run build` (zie [hoofdstuk 23](#23-tests-en-ci)).

### 19.14 Ontwikkelen met hot reload

```bash
python start.py                      # terminal 1: broker, backend op :8000 en simulator
cd real_data_prototype/GramIQ_RealData/frontend
npm install
npm run dev                          # terminal 2: http://localhost:3000, met hot reload
```

`start.py` kiest een andere poort als 8000 bezet is; de proxy in `vite.config.js` gaat altijd naar
`127.0.0.1:8000`.

**Let op: schrijven werkt niet via de Vite-proxy.** De proxy staat als tekst (`'/api': 'http://...'`), en
dan zet Vite `changeOrigin: true`: de backend krijgt `Host: 127.0.0.1:8000`, terwijl de browser
`Origin: http://localhost:3000` meestuurt. `backend/beveiliging.py` → `_zelfde_herkomst` ziet een andere
herkomst en antwoordt op elke POST of PUT met 403 *Enkel vanaf het dashboard zelf*: aanmelden, bevestigen en
beheer lukken dus niet in `npm run dev`; lezen wel. Wil je dat lokaal testen, zet dan tijdelijk in
`vite.config.js`:

```js
proxy: { '/api': { target: 'http://127.0.0.1:8000', changeOrigin: false } },
```

Of test schrijfacties in de gebouwde versie op http://127.0.0.1:8000.

### 19.15 Een paneel of tabblad toevoegen

**Een paneel op *Live winkel*** (voorbeeld: iets uit een nieuwe route `/api/iets`):

1. Schrijf een component in `src/App.jsx` (of een eigen bestand), naar het voorbeeld van `AiKwaliteit`: geef
   `null` terug zolang er geen data is.
2. Voeg in `Dashboard` een state en een `useEffect` met een interval toe, zoals bij `/api/aiops`, en ruim het
   interval op in de return van het effect.
3. Kijk naar `r.ok` voor je de JSON in de state zet (zie hieronder), en reken het extra aantal verzoeken per
   minuut mee tegenover de rate limit.
4. Zet de component in de JSX van het tabblad *Live winkel*, bv. na `<AiKwaliteit data={aiops} />`.

**Een nieuw tabblad**:

1. Maak `src/Iets.jsx` met `export default function Iets({ api }) { … }`. Gebruik `fetch(`${api}/api/...`)`
   om te lezen en `schrijf(api, 'POST', '/api/...', body)` om te schrijven.
2. In `src/App.jsx`: importeer het, voeg `'#iets': 'iets'` toe aan `tabUitHash`, voeg een link
   `<a href="#iets" aria-current={tab === 'iets' ? 'page' : undefined}>…</a>` toe aan `<nav className="tabs">`
   en een tak `tab === 'iets' ? <Iets api={API} /> : …` aan de keuze onder de header.
3. Een nieuwe route in de backend valt vanzelf onder de login (alles onder `/api/` behalve de vier open routes
   in `backend/beveiliging.py` → `OPEN_API`).
4. Bouw opnieuw (`npm run build` of `python start.py --bouw`) en zet `dist/` mee in de commit.

### 19.16 Bekende beperkingen

- Enkel `/api/status` reageert op 401. De polls van `/api/bakken`, `/api/bestelling`, `/api/aiops` en
  `/api/model`, en `Beheer` → `laad`, kijken niet naar de statuscode en zetten bij een foutantwoord
  `{ "detail": ... }` in de state. Komt de 401 van `/api/bakken` vóór die van `/api/status` binnen (na een
  herstart van de backend of na 12 uur), dan wordt `"detail"` als bak getoond en struikelt `BakKaart` op
  `info.pct_vol.toFixed`; er is geen error boundary, dus de pagina wordt leeg tot je herlaadt. Hetzelfde
  geldt voor `Beheer` (`weegschalen.map`) en voor een 429 van de rate limit.
- Schrijven via de Vite-proxy geeft 403 (zie [Ontwikkelen met hot reload](#1914-ontwikkelen-met-hot-reload)).
- De uitleg in *Beheer* zegt dat de code verdwijnt bij herladen; ze verdwijnt ook als je naar een ander
  tabblad gaat.
- De vier bakken van het AI-lab (`BAKKEN` in `AiLab.jsx`) staan los van de database: een nieuw product uit
  *Beheer* verschijnt daar niet.

---

## 20. De 3D-demo en het spel

Voor wie de 3D-winkelsimulatie in `docs/index.html` wil begrijpen of aanpassen. Je vindt hier de opbouw van het
bestand, de ingebouwde data en waar die vandaan komt, de simulatielus, de drie winkels, het bijvulplan, de
vereenvoudigde voorspelling, het spel en hoe je een dag, een snelheid of een bak toevoegt en publiceert.
Hoe je de demo gebruikt, staat in [docs/README.md](../docs/README.md).

### 20.1 Bestanden

| Bestand | Inhoud |
|---|---|
| `docs/index.html` | De hele pagina in één bestand: CSS, HTML, de ingebouwde data (`const DATA`) en alle JavaScript |
| `docs/three.min.js` | three.js r128 (MIT), geladen met `<script src="three.min.js">` |
| `docs/README.md` | Uitleg voor gebruikers en hoe je GitHub Pages aanzet |

Er is geen bouwstap, geen backend en geen netwerkverkeer: de pagina werkt ook als lokaal bestand. Er worden
geen webfonts geladen (Google Fonts is verwijderd voor de privacy); de CSS-variabelen `--kop`, `--tekst` en
`--cijfer` vallen terug op systeemlettertypes.

### 20.2 Opbouw van `index.html`

| Deel | Inhoud |
|---|---|
| `<style>` | Kleuren als CSS-variabelen (`--ok`, `--waarschuwing`, `--kritiek`, `--leeg`, `--signaal`, `--p-broccoli`, …), een donker thema via `prefers-color-scheme: dark` (uit te zetten met `data-theme="light"` op `<html>`, te forceren met `data-theme="dark"`), en de opmaak per sectie |
| HTML | Kop met *Speel zelf* (`#speel-zelf`); bediening (`#speel`, `#klok`, `#dag`, `#snelheid`, `#wereld`, `#opnieuw`); het spelpaneel `#spel` (verborgen); de winkelvloer (`canvas#winkel3d`, `canvas#winkel` voor 2D, `#labels`); het scherm met `#plan`, `#zonder`, `#jouw` en `#log`; `#kaarten`; `canvas#dagplan`; de scoretabel; `canvas#grafiek`; *Zo werkt het*; *Wat is echt*; `dialog#uitslag` |
| `const DATA = {…}` | De ingebouwde data, op één regel |
| `//<core>` … `//</core>` | De simulatie zonder tekenwerk: constanten, `maakRng`, `bouwDag`, `maakWereld`, `bepaalStatus`, `voorspel`, `maakPlan`, `reactietijd`, `stuur`, `stap` |
| *toestand* | Het toestandsobject `S`, de kleuren `K`, `zietData()`, `bron()`, `leesKleuren()`, `start()` |
| *waar staat wie* | `plaatsKlant`, `plaatsPersoneel`, `langsPad` (zelfde regels voor 2D en 3D) |
| *3D-winkel* | `L3` (plattegrond in 3D) en `maak3D()`, dat `{teken, thema}` teruggeeft |
| *2D-plattegrond* | `maakLayout`, `tekenGroente`, `tekenWinkel2D`: enkel als 3D niet lukt |
| *grafiek van één weegschaal* | `tekenGrafiek`, `leesAf` |
| *de hele dag* | `tekenDagplan`, `leesDagAf` |
| *dashboard, plan en logboek* | `kaartEl`, `kies`, `werkPlanBij`, `werkSchermBij` |
| *het spel* | `vulEl`, `meldSpel`, `vulBij`, `werkSpelBij`, `startSpel`, `stopSpel`, `toonUitslag` |
| *lus en bediening* | `lus`, `herstart`, alle event listeners en het opstarten |

### 20.3 De ingebouwde data

```js
const DATA = {
  dagen: [ { id, label, soort, wd, sales: [[seconde, bak, gram], …], ai: [{verwacht, veilig, echt, gisteren}, …] }, … ],
  profiel: { "3": [[13 getallen], …4 bakken], "4": …, "5": … }
};
```

| Veld | Betekenis |
|---|---|
| `id`, `label`, `soort` | Datum, tekst en soort dag; de keuzelijst toont `label · soort` |
| `wd` | Weekdag, 0 = maandag |
| `sales` | Elke verkoop van die dag voor de vier bakken: seconden na middernacht, bakindex 0–3, gram |
| `ai` | Per bak, in kg. De code gebruikt enkel `verwacht` (`bouwDag`); `veilig`, `echt` en `gisteren` staan er ter info |
| `profiel[wd]` | Per bak 13 getallen: gram per uur van 9u tot en met 21u, voor die weekdag |

| `id` | `label` | `soort` | `wd` | Verkopen |
|---|---|---|---|---|
| `2023-01-20` | vrijdag 20 januari 2023 | Drukste dag van de testperiode | 4 | 653 |
| `2023-06-03` | zaterdag 3 juni 2023 | Gewone zaterdag | 5 | 189 |
| `2023-06-01` | donderdag 1 juni 2023 | Rustige weekdag | 3 | 98 |

**Herkomst.** Het script dat dit blok maakte, staat niet in de repo. Nagerekend tegen de code en de data:

- `sales` is exact gelijk aan de verkopen (zonder retours) van de vier producten uit `annex2.csv` op die dag,
  met de tijd afgerond op een seconde en het gewicht op een gram, gesorteerd op tijd;
- `verwacht`, `veilig` en `echt` zijn exact gelijk aan `verwacht_kg`, `veilig_kg` en `echt_kg` van
  `GET /api/lab/bestelling?product=<kassacode>&datum=<dag>` met het huidige bestelmodel;
- `gisteren` is de verkoop (zonder retours) van de dag ervoor;
- `profiel` komt op hoogstens 16 g na overeen met de gemiddelde verkoop per klokuur op die weekdag in de
  trainingsperiode (tot `echte_data.TRAIN_TOT`), gedeeld door het aantal verkoopdagen van die weekdag. Het is
  dus niet hetzelfde als `data/vraagprofiel.json` (per minuut, 8 minuten vervroegd en afgevlakt).

### 20.4 De simulatie

#### Constanten

| Naam | Waarde | Betekenis |
|---|---|---|
| `OPEN`, `DICHT` | `9 * 3600`, `22 * 3600` | Openingsuren in seconden na middernacht |
| `STAP` | `10` | Eén simulatiestap = 10 s = één meting van de weegschaal |
| `BAKKEN` | 01 Broccoli (`stuk` 400 g, `sd` 60, `cap` 15000), 02 Lotuswortel (450, 90, 15000), 03 Aubergine (250, 40, 10000), 04 Groene paprika (60, 12, 12000) | Zelfde getallen als `ai/weegschaal_model.py` → `PRODUCTEN`; `kleur` is de naam van de productkleur |
| `MARGE` | `grenzen: [0, 10, 20, 40, 80, 160, 1e9]`, `f: [[.405, 2.751], [.330, 3.346], [.441, 2.725], [.509, 3.013], [.535, 2.278], [.555, 1.597]]` | Foutmarge: factor op de voorspelde minuten, per grootteorde |
| `VOL` | `.93` | Tot hoe vol het plan een bak laat bijvullen |
| `RUIMTE` | `.6` | Bijvullen heeft pas zin onder 60% vol |

Toeval komt uit `maakRng(seed)` (mulberry32): dezelfde seed geeft dezelfde reeks. `uni`, `norm` en `poisson`
maken er een uniforme, normale en Poisson-trekking van.

#### Van verkopen naar klanten: `bouwDag(dag, profiel)`

Met `maakRng(20230101 + dag.wd)`, per verkoop:

- de klant staat aan de bak op `max(OPEN + 20…240 s, verkoop − 120…900 s)`; valt dat na `DICHT − 120`, dan
  vervalt de klant;
- de klant neemt `max(1, round(gram / stuk))` stuks, elk `max(stuk × 0,5, normaal(stuk, sd))`, herschaald
  zodat ze samen exact het verkochte gewicht zijn, met 1,5–4 s tussen twee stuks;
- `tKlaar` = laatste stuk + 1 s, `tKassa` = `max(verkoop, tKlaar + 90 s)`.

Per bak komen er `poisson(2.5)` momenten bij waarop iemand leunt: 3–15 s, 800–3000 g extra op de meting.
`bouwDag` geeft `{klanten, stukken, leun, prof, ai}` terug, met `prof = profiel[String(dag.wd)]` en
`ai = dag.ai.map(a => a.verwacht)`.

#### Drie winkels: `maakWereld(met, seed)`

`start(dagId, tot)` maakt drie werelden met dezelfde seed `7 + S.ronde * 101` en dezelfde klanten:

| Wereld | Wie vult bij |
|---|---|
| `S.met` (`met = true`) | Met GramIQ: één medewerker volgt de regel *aan de beurt* (zie hieronder) |
| `S.zonder` | Zonder GramIQ: iemand merkt een bak op onder een toevallige drempel van 12–30% en komt na `reactietijd()` |
| `S.jij` (`speler = true`) | In het spel: enkel wanneer jij het vraagt; wordt enkel gesimuleerd als het spel loopt |

Elke bak start op 90–100% van `cap`. `reactietijd()` is lognormaal met mediaan 14 minuten, hoogstens 90 minuten,
zoals in `ai/weegschaal_model.py`.

#### Eén stap: `stap(w, t, dag)`

Elke 10 s, per wereld:

1. **Klanten nemen stuks.** Ligt er nog maar `stuk × 0,4` of minder in de bak, dan vindt de klant niets.
   Mist er meer dan 1 g, dan telt de klant één keer mee in `score.klanten` en het tekort in `score.kg`.
   Zonder GramIQ wordt hier ook het bijvullen gepland.
2. **Bijvullen.** Is het geplande moment bereikt, dan start het bijvullen (`score.vul` + 1) naar 85–100% van
   `cap`, per krat van 1800–4500 g met 15–45 s ertussen; een krat geeft 400–1500 g extra op de meting.
3. **Leeg.** Elke stap met een lege bak telt 10 s bij `score.leegSec`.
4. **Meting.** Echt gewicht + ruis (sd 1,5 g) + hand (30–300 g) + krat + leunen. Het gefilterde gewicht
   `filt` is de mediaan van de laatste 7 metingen. Een daling tussen 0 en 10% van `cap` telt als verkoop
   (`afname`, `dagAfname`).
5. **Elke minuut:** `verbruik` (gram per minuut over 30 min), `pred = voorspel(…)` en
   `status = bepaalStatus(…)`. In de wereld met GramIQ is een bak **aan de beurt** als hij onder 25% vol is,
   of binnen 45 minuten leeg en onder 60% vol. Is er niets gepland, is de bak sinds 2 minuten klaar met
   bijvullen en is het vóór 21u50, dan komt de medewerker na 60–240 s, en minstens 60 s na
   `bezetTot` (één medewerker; elke opdracht houdt hem 150 s bezet). Daarna maakt `maakPlan` het plan opnieuw.

`bepaalStatus(pct, minuten)` volgt de regels van `backend/main.py` → `bepaal_status`, met andere codes:

| Code | Wanneer | Label | Kleur |
|---|---|---|---|
| `leeg` | onder 3% | LEEG | `--leeg` |
| `nu` | leeg binnen 15 min of onder 10% | Nu bijvullen! | `--kritiek` |
| `binnenkort` | leeg binnen 45 min of onder 25% | Binnenkort bijvullen | `--waarschuwing` |
| `ok` | anders | In orde | `--ok` |

#### De voorspelling *leeg om*: `voorspel()`

Een vereenvoudigde versie die in de browser draait, niet het getrainde model:

1. de eerste 10 minuten na opening: geen voorspelling (*nog te weinig data*);
2. `drukte` = wat de weegschaal het laatste uur (of sinds opening) zag dalen ÷ wat het profiel verwachtte,
   begrensd op 0,3–8 (1 als het profiel minder dan 30 g verwachtte);
3. minuut per minuut `profiel × drukte` aftrekken van `filt` tot de bak leeg is; is hij dat niet vóór 22u,
   dan is er geen tijdstip (*vandaag niet meer*);
4. de marge: `vroegst` en `laatst` = voorspelde minuten × de factoren van `MARGE` voor die grootteorde.

#### Het bijvulplan: `maakPlan(w, t, dag)`

Het plan is wat de medewerker op het scherm ziet; de medewerker zelf volgt de regel *aan de beurt* uit
`stap()`. Per bak:

- `aiDrukte` = `verwacht` van het bestelmodel ÷ het profiel van de hele dag;
- `dagDrukte` mengt `aiDrukte` (gewicht 2) met wat er tot nu verkocht is (gewicht = uren sinds opening);
- de vraag per minuut = profiel × een drukte die van de huidige (`pred.drukte`) naar `dagDrukte` gaat
  (`exp(−i / 90)`);
- vooruitrekenen tot sluitingstijd: een beurt komt erbij als het verwachte gewicht onder
  `max(25% van cap, min(vraag van de komende 45 min, 60% van cap))` zakt, niet in de laatste 20 minuten, met
  minstens 10 minuten tussen twee beurten van dezelfde bak; een beurt vult tot `VOL` (93%) en neemt
  `cap × 0,93 − gewicht` mee.

`start()` maakt om 9u een ochtendplan (enkel de dagvoorspelling); `#plan-ochtend` vergelijkt het aantal beurten
daarvan met het aantal nu. `werkPlanBij` toont de eerste 6 beurten.

#### Tijd en lus

`lus(nu)` draait op `requestAnimationFrame`. Per frame schuift de simulatietijd `S.simT` op met
`dt × S.snelheid × 60` seconden, met `dt` de echte tijd sinds het vorige frame (hoogstens 0,1 s). `S.snelheid`
is in minuten per seconde: 1, 3 (standaard) of 10. Daarna volgen stappen van 10 s voor `S.met`, `S.zonder` en,
in het spel, `S.jij`. Om 22u stopt alles; in het spel volgt de uitslag. De 3D-winkel wordt elk frame getekend,
het scherm en de twee grafieken hoogstens om de 160 ms.

Bij het laden start de eerste dag en wordt meteen tot 10u30 gerekend (`start(DATA.dagen[0].id, OPEN + 90 * 60)`).
Een andere dag kiezen start om 10u (in het spel om 9u). *Opnieuw* verhoogt `S.ronde` (nieuwe seed: andere
reactietijden, dezelfde klanten). Met *prefers-reduced-motion* start de simulatie gepauzeerd.

#### Wat elk deel toont

| Deel | Bron |
|---|---|
| 3D-winkel, logboek | De gekozen winkel `S[S.zicht]` |
| Kaarten, grafiek van één weegschaal | `bron()`: `S.jij` in het spel (niet blind), anders `S.met` |
| Bijvulplan, *De hele dag vooruit* | Altijd `S.met` |
| Scoretabel | Alle winkels |

In de 3D-winkel (`maak3D`) kleurt de plaat onder een bak volgens de status, de label boven de bak toont
gewicht en %, en stipjes lopen over de datakabels naar de winkel-PC. Zonder metingen (`zietData()` onwaar:
winkel zonder GramIQ of blind spel) verdwijnen plaat, kabels en PC en staat er *geen meting*. Slepen draait de
camera, een klik op een bak volgt die weegschaal (`kies`). Lukt three.js of WebGL niet, dan tekent
`tekenWinkel2D` een plattegrond.

### 20.5 Het spel

| Onderdeel | Code |
|---|---|
| Starten | `startSpel()`: `S.spel = true`, `S.zicht = 'jij'`, `S.ronde++`, herstart om 9u |
| Bijvullen vragen | klik op een bak in 3D (of 2D), op een knop in `#vulknoppen`, of toets <kbd>1</kbd>–<kbd>4</kbd> (niet met Alt/Ctrl/Meta, niet in een invoerveld) |
| Blind | keuzelijst `#blind`: geen plaat, geen kaarten, *geen weegschaal* op de knoppen |
| Stoppen | `stopSpel()` |

**De medewerker** (`vulBij(b)`): er is er één. Een opdracht start op `max(nu + 60…150 s, bezetTot + 30 s)`;
daarna is hij bezet voor 90 s plus 30 s per ±3 kg die ontbreekt (`(cap − gewicht) / 3150 × 30`). Een tweede
opdracht komt dus na de eerste. Geweigerd met een melding: dezelfde bak is al gepland of wordt bijgevuld,
het is 21u55 of later, of de winkel is dicht.

**Scoring** (`toonUitslag`): `rang = klanten × 10 000 + bijvulbeurten`, dus eerst de minste klanten die niet
alles vonden, bij gelijkstand de minste bijvulbeurten.

| Uitslag | Wanneer |
|---|---|
| Je hebt de AI verslagen! | rang lager dan de AI |
| Gelijkspel met de AI | zelfde rang |
| Bijna! | evenveel klanten, meer beurten |
| Beter dan zonder GramIQ | minder klanten dan zonder GramIQ |
| Zware dag in de winkel | anders |

Blind gespeeld voegt een zin toe. De tabel toont klanten, gemiste kg, minuten met een lege bak en
bijvulbeurten voor jij, AI en zonder, met een bekersymbool bij de beste waarde. Knoppen: *Nog eens*, *Andere dag* (volgende
dag in de lijst), *Kopieer je score*, *Stoppen*.

**Kopieer je score** zet met `navigator.clipboard.writeText` deze tekst op het klembord: *Ik speelde de
GramIQ-winkel (label): N klanten vonden niet alles, met N bijvulbeurten. De AI: N klanten en N beurten. Kun
jij beter?* gevolgd door de URL zonder `#`. Lukt het niet, dan toont de knop *Kopiëren lukt hier niet*.

### 20.6 Aanpassen

#### Een andere snelheid

Voeg in `#snelheid` een `<input type="radio" name="snelheid" value="30">` met label toe; de listener zet
`S.snelheid = +value`. De standaard staat op twee plaatsen: `snelheid: 3` in `S` en `checked` op `#sn3`.

#### Een andere standaarddag

De eerste dag in `DATA.dagen` start bij het laden; zet een andere dag vooraan.

#### Een nieuwe dag

Dit script maakt een element voor `DATA.dagen`, met dezelfde regels als de bestaande dagen (nagerekend:
voor `2023-06-03` komt er exact het bestaande element uit). Voer het uit vanuit de hoofdmap van de repo met de
Python uit `.venv`, terwijl de backend zonder login draait (`python start.py`).

```python
import json, sys, urllib.request
import pandas as pd
sys.path.insert(0, "real_data_prototype/GramIQ_RealData/ai")
import echte_data

DAG, LABEL, SOORT = "2023-03-11", "zaterdag 11 maart 2023", "Gewone zaterdag"
CODES = [102900005116714, 102900005116899, 102900005116257, 102900011016701]  # bak 01-04
API = "http://127.0.0.1:8000"

d = pd.Timestamp(DAG)
tx = echte_data.transacties()
verkoop = tx[~tx.is_retour & tx.item_code.isin(CODES)]
van_dag = lambda dag: verkoop[(verkoop.ts >= dag) & (verkoop.ts < dag + pd.Timedelta(days=1))]

sales = [[round((r.ts - d).total_seconds()), CODES.index(r.item_code), round(r.kg * 1000)]
         for r in van_dag(d).itertuples()]
gisteren = van_dag(d - pd.Timedelta(days=1))
ai = []
for code in CODES:
    with urllib.request.urlopen(f"{API}/api/lab/bestelling?product={code}&datum={DAG}") as r:
        b = json.load(r)
    ai.append({"verwacht": b["verwacht_kg"], "veilig": b["veilig_kg"], "echt": b["echt_kg"],
               "gisteren": round(float(gisteren[gisteren.item_code == code].kg.sum()), 1)})
print(json.dumps({"id": DAG, "label": LABEL, "soort": SOORT, "wd": d.weekday(), "sales": sales, "ai": ai},
                 ensure_ascii=False, separators=(",", ":")))

# enkel nodig als DATA.profiel deze weekdag nog niet heeft (nu enkel "3", "4" en "5")
train = tx[~tx.is_retour & (tx.ts < echte_data.TRAIN_TOT)]
wd = d.weekday()
dagen = train[train.ts.dt.day_of_week == wd].ts.dt.normalize().nunique()
v = verkoop[(verkoop.ts < echte_data.TRAIN_TOT) & (verkoop.ts.dt.day_of_week == wd)]
print(json.dumps({str(wd): [[round(v[(v.item_code == c) & (v.ts.dt.hour == h)].kg.sum() * 1000 / dagen)
                             for h in range(9, 22)] for c in CODES]}))
```

Plak de eerste regel als nieuw element in `DATA.dagen`, en de tweede in `DATA.profiel` als die weekdag er nog
niet in staat: zonder profiel voor de weekdag loopt `perMin` vast. Geeft de API 404, dan heeft het
bestelmodel geen gegevens voor dat product op die dag (groene paprika bv. pas vanaf 2021).

#### Een nieuwe bak

De demo gaat op veel plaatsen uit van vier bakken. Pas al deze plaatsen aan:

| Plaats | Wat |
|---|---|
| `BAKKEN` | Nieuwe bak met `id`, `naam`, `stuk`, `sd`, `cap`, `kleur` |
| CSS `:root` (licht en twee keer donker) en `leesKleuren()` | Variabele `--p-<kleur>` en de sleutel in `K` |
| `DATA` | Bakindex in `sales`, een vijfde element in elke `ai`, een vijfde rij in elk `profiel` |
| `L3.bakken` | x-posities `[-7.5, -2.5, 2.5, 7.5]` |
| `maak3D` | De vorm per kleur (object `vorm`), de geometrie en de schaal van de groenten |
| 2D: `items`, `maakLayout`, `tekenGroente` | Rij en kolom per bak, vaste posities, vorm per soort |
| `tekenDagplan`, `leesDagAf` | Hoogte `4 * baan` en de controle `b > 3` |
| Spel | Toetsen `'1234'`, de teksten met *1–4* en de CSS `.vulknoppen` (`repeat(4, …)`) |

### 20.7 Publiceren via GitHub Pages

GitHub Pages serveert de map `/docs` van de branch `main` (eenmalig aan te zetten in **Settings → Pages →
Deploy from a branch**, zie [docs/README.md](../docs/README.md)). Elke push naar `main` die `docs/index.html`
of `docs/three.min.js` verandert, staat na de volgende Pages-build online. Test eerst lokaal door
`docs/index.html` te openen. `start.py` toont het adres
`https://jonaskee.github.io/Ai_Business_prototype/`.

---

## 21. Opstarten en simulatie

Voor ontwikkelaars die GramIQ op hun eigen computer laten draaien of het opstartscript, de mini-broker of
de simulator willen aanpassen. Je vindt hier wat `start.py` stap voor stap doet met al zijn opties, hoe de
ingebouwde MQTT-broker en de simulator werken, het MQTT-contract tussen weegschaal en backend, en wat je
doet als het opstarten mislukt.

`start.py`, `start.bat`, `start.sh` en `requirements.txt` staan in de **hoofdmap** van de repo. Andere paden
zonder map ervoor (`mqtt_broker.py`, `simulator/simulator.py`) zijn relatief tegenover
`real_data_prototype/GramIQ_RealData/`.

### 21.1 Overzicht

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

### 21.2 Snel starten

| Windows | macOS / Linux | Overal |
|---|---|---|
| dubbelklik op `start.bat` | `./start.sh` (of `sh start.sh`) | `python start.py` |

Stoppen: <kbd>Ctrl</kbd>+<kbd>C</kbd> of het venster sluiten.

### 21.3 Wat `start.py` doet, stap voor stap

Het script toont vijf stappen (`[1/5]` tot `[5/5]`). Elke regel uitvoer van een kindproces krijgt een label
(`mqtt`, `backend`, `simulator`). Kleuren staan uit als `NO_COLOR` gezet is of als de uitvoer niet naar een
terminal gaat.

#### Stap 1: Python-omgeving

| Wat | Hoe (`start.py` →) |
|---|---|
| Python-versie controleren | `controleer_python()`: minstens 3.10 (`MIN_PYTHON`), anders stopt het script |
| Eigen omgeving `.venv` in de hoofdmap | `maak_omgeving()`: bestaat `.venv` en start de Python erin (`python -c "import sys"`), dan wordt ze hergebruikt. Werkt ze niet meer (bv. andere Python), dan wordt ze verwijderd en opnieuw gemaakt met `python -m venv .venv`. Met `--opnieuw` wordt ze altijd eerst verwijderd |
| Pakketten installeren | `installeer_pakketten()`: de SHA-256 van `requirements.txt` (regeleindes genormaliseerd) staat na een geslaagde installatie in `.venv/.gramiq-pakketten`. Is die gelijk én lukt `import fastapi, uvicorn, paho.mqtt, pandas, numpy`, dan wordt niets geïnstalleerd. Anders: `pip install --upgrade pip` (stil) en `pip install -r requirements.txt` |

#### Stap 2: dashboard en data

| Wat | Hoe |
|---|---|
| Dashboard actueel? | `zorg_voor_dashboard()` berekent een vingerafdruk (SHA-256) over `frontend/index.html`, `package.json`, `package-lock.json`, `vite.config.js` en alles in `frontend/src/`, en vergelijkt die met `frontend/dist/.bron-sha256`. Gelijk en `frontend/dist/index.html` bestaat: niets te doen |
| Opnieuw bouwen | Enkel als `npm` gevonden wordt: `npm install --no-audit --no-fund` (alleen als `frontend/node_modules` ontbreekt) en daarna `npm run build`. Lukt dat, dan wordt de nieuwe vingerafdruk weggeschreven. Met `--bouw` wordt altijd gebouwd |
| Geen Node.js | Bestaat `frontend/dist/index.html`, dan wordt die (oudere) versie gebruikt. Anders draait de backend zonder dashboard (enkel de API en `/docs`) |
| Data controleren | `controleer_data()`: `annex1.csv` tot `annex4.csv` moeten in `GramIQ_RealData/data/` of in `real_data_prototype/archive (1)/` staan; anders stopt het script |

Met `--installeer` stopt het script na deze stap.

#### Stap 3: MQTT-broker

`start.py` probeert een TCP-verbinding met `127.0.0.1:<mqtt-poort>` (standaard 1883).

| Situatie | Wat er gebeurt |
|---|---|
| De poort is bezet | Die broker wordt gebruikt (bv. Mosquitto uit `docker-compose.yml`). Er wordt enkel gekeken of de poort open is, niet of het echt een MQTT-broker is. De backend krijgt dan **geen** `MQTT_GEBRUIKER`/`MQTT_WACHTWOORD` mee; de simulator krijgt die variabelen uit je eigen omgeving, als je ze gezet hebt |
| De poort is vrij | De mini-broker start met twee gebruikers: `backend` en `simulator`, elk met een nieuw willekeurig wachtwoord (`secrets.token_urlsafe(18)`) dat nergens op schijf komt. `start.py` wacht tot 15 s tot de poort open is |

#### Stap 4: backend

1. Vrije poort zoeken: vanaf `--poort` (standaard 8000) telkens één hoger, tot `--poort` + 20. Is de gekozen
   poort niet de gevraagde, dan meldt het script `poort 8000 is bezet, ik gebruik 8001`.
2. Met `--schoon`: `data/gramiq.db`, `data/gramiq.db-wal` en `data/gramiq.db-shm` worden verwijderd. Bij de
   start maakt de backend een nieuwe database met de vier standaardproducten en -weegschalen
   (`backend/database.py` → `Database.vul_standaard()`), zonder metingen.
3. De backend starten (zie het overzicht hierboven).
4. Wachten tot `GET /api/sessie` antwoordt met 200 (die route werkt ook zonder login), elke 0,5 s, hoogstens
   240 s.

#### Stap 5: simulator

Zonder `--geen-simulator` start de simulator met `--stil` en de waarden van `--snelheid`, `--start` en
`--dagen`. `--interval` en `--seed` van de simulator geeft `start.py` niet door: die blijven 10 s en 7, dus
dezelfde startdag geeft telkens hetzelfde verloop.

#### Draaien en stoppen

- Daarna toont het script de adressen: dashboard en AI-lab, `/docs`, de 3D-demo (`docs/index.html` of de
  online versie) en, met `--login`, de gebruikersnaam. Zonder `--geen-browser` opent de browser het dashboard.
- Elke 0,5 s controleert `start.py` of de processen nog draaien:
  - de simulator stopt met exitcode 0: hij is klaar. Broker en backend blijven draaien;
  - een ander proces stopt (of de simulator met een andere exitcode): `<naam> is onverwacht gestopt (code N)`,
    alles wordt gestopt en het script eindigt met exitcode 1.
- <kbd>Ctrl</kbd>+<kbd>C</kbd>: de processen worden in omgekeerde volgorde beëindigd (simulator, backend,
  broker). Wie na 5 s nog draait, wordt hard gestopt.

### 21.4 Alle opties van `start.py`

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
`laad()`). Meer over login en beheer: [hoofdstuk 15](#15-backend).

### 21.5 Omgevingsvariabelen die `start.py` doorgeeft

Elk kindproces krijgt je volledige omgeving (`os.environ`) plus deze variabelen:

| Variabele | Broker | Backend | Simulator |
|---|---|---|---|
| `PYTHONUNBUFFERED=1`, `PYTHONIOENCODING=utf-8` | ja | ja | ja |
| `MQTT_HOST=127.0.0.1` | ja | ja | ja |
| `MQTT_POORT=<--mqtt-poort>` | ja | ja | ja |
| `MQTT_GEBRUIKERS=backend:<ww>,simulator:<ww>` | ja | | |
| `MQTT_GEBRUIKER` / `MQTT_WACHTWOORD` | | `backend` + zijn wachtwoord (enkel met de mini-broker) | `simulator` + zijn wachtwoord (enkel met de mini-broker) |
| `GRAMIQ_DASHBOARD_GEBRUIKER` / `GRAMIQ_DASHBOARD_WACHTWOORD` | | met `--login` | |
| `GRAMIQ_BEHEER_WACHTWOORD` | | met `--beheercode` | |

`start.py` zet `GRAMIQ_MODUS` niet: de backend draait dus in demomodus, tenzij je die variabele zelf in je
shell gezet hebt. Andere backendinstellingen (bv. `GRAMIQ_RATE_LIMIT`) geef je mee door ze vóór
`python start.py` in je shell te zetten; de lijst staat in [hoofdstuk 15](#15-backend). Let op: `--schoon` wist
altijd `data/gramiq.db`, ook als je `GRAMIQ_DB` gezet hebt, en `controleer_data()` kijkt niet in
`GRAMIQ_DATA`.

### 21.6 `start.bat`, `start.sh` en `requirements.txt`

| Bestand | Wat het doet |
|---|---|
| `start.bat` | Zet de console op UTF-8 (`chcp 65001`), gaat naar de map van het script, zoekt `py` (dan `py -3`) en anders `python`, en roept `start.py` aan met alle argumenten (`%*`). Geen Python: melding en `pause`. Eindigt `start.py` met een fout, dan blijft het venster open (`pause`) |
| `start.sh` | Gaat naar de map van het script en start `start.py` met `python3`, of anders `python`, met alle argumenten. De versie controleert `start.py` zelf |
| `.gitattributes` | `*.bat` met Windows-regeleindes, `*.sh` met Unix-regeleindes; anders werken de scripts niet |
| `requirements.txt` | `numpy>=1.26,<3`, `pandas>=2.1,<4`, `fastapi>=0.110`, `uvicorn>=0.27`, `paho-mqtt>=1.6,<2` (versie 2 heeft een andere API). Geen scikit-learn: de backend gebruikt de draagbare modellen `ai/model_leeg.json` en `ai/model_bestelling.json`. Om te hertrainen: `pip install -r real_data_prototype/GramIQ_RealData/ai/requirements.txt` ([hoofdstuk 18](#18-ai-modellen-data-weegschaalsimulatie-features-en-training)) |

`start.py` installeert geen testpakketten. Voor de tests: [hoofdstuk 23](#23-tests-en-ci).

### 21.7 De mini-broker: `mqtt_broker.py`

Een MQTT-broker in pure Python (asyncio, geen extra pakketten), zodat `python start.py` overal werkt zonder
Docker of Mosquitto. In productie is Mosquitto de broker ([hoofdstuk 22](#22-deploy-en-onderhoud)).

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

#### Wat de broker kan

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

#### Login en rechten (`mag_publiceren()`, `mag_abonneren()`)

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

#### Limieten

| Limiet | Waarde | Gevolg |
|---|---|---|
| `MAX_PAKKET` | 64 KB (65.536 bytes resterende lengte) | Verbinding dicht |
| `MAX_KLANTEN` | 200 gelijktijdige klanten | CONNACK 3 |

#### Tegenover Mosquitto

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

### 21.8 De simulator: `simulator/simulator.py`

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

#### Van verkoop naar meting

Alles hieronder gebeurt vooraf, in het geheugen, voor de hele periode. Details van het weegschaalmodel:
[hoofdstuk 18](#18-ai-modellen-data-weegschaalsimulatie-features-en-training).

| Stap | Functie | Wat |
|---|---|---|
| 1 | `ai/echte_data.py` → `verkopen_per_bak()` | Verkopen (geen retours) van de vier producten in `PRODUCTEN`, in gram, met het echte tijdstip, van middernacht van de startdag tot het einde + 1 uur. Geen verkopen: `Geen verkopen in die periode. Kies een start tussen 2020-07-01 en 2023-06-30.` |
| 2 | `ai/weegschaal_model.py` → `kassa_naar_klanten()` | Elke verkoop wordt een klant die 2 tot 15 min vóór het afrekenen aan de bak staat (vóór 9u: om 9u, plus 0 tot 2 min) en stuk per stuk neemt, samen exact het gekochte gewicht |
| 3 | `simuleer_bak()` | Wat er fysiek op de bak gebeurt: grijpen, terugleggen, leunen, ochtendvulling (8u30 tot 8u45) en bijvullen door personeel wanneer de bak onder 12 tot 30% van de capaciteit zakt |
| 4 | `meet_tijdstippen()` | Elke `--interval` seconden tussen 8u00 en 22u30, vanaf `--start`; elke weegschaal krijgt een eigen willekeurige verschuiving (0 tot `--interval` s) |
| 5 | `meet()` | Wat de load cell meet: tijdelijke extra krachten, temperatuurdrift (4 g), sensorruis (standaardafwijking 1,5 g), afgerond op 1 g en niet lager dan −3 g; 1% van de metingen valt weg |

#### Tijdsversnelling

De metingen van de vier bakken worden op tijd gesorteerd. Tussen twee berichten wacht de simulator
`verschil / --snelheid` echte seconden. Is het verschil groter dan 1.800 s (de nacht), dan wacht hij niet.
Bij `--snelheid 60` en `--interval 10` stuurt elke weegschaal dus 6 berichten per echte seconde, en duurt
één dag (8u00 tot 22u30) ongeveer 14,5 minuten. Aan het einde: `Simulatie klaar.` en exitcode 0.

### 21.9 Ontwikkelbroker met Docker: `docker-compose.yml` en `mosquitto.conf`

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

### 21.10 Het MQTT-contract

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

### 21.11 Problemen bij het opstarten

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

---

## 22. Deploy en onderhoud

Voor wie GramIQ installeert op een winkel-pc en het daarna onderhoudt (Lidl IT, GramIQ-team). Je vindt hier
elk bestand in `deploy/`, een installatieprocedure stap voor stap, updaten en terugrollen, en
`ops/onderhoud.py` met de aanbevolen planning. Paden zonder map ervoor zijn relatief tegenover
`real_data_prototype/GramIQ_RealData/`.

> **Niet getest:** het Docker-image is nog niet gebouwd en de Compose-opstelling heeft nog niet gedraaid
> (Docker draaide niet in de ontwikkelomgeving, zie [productie/TECHNISCH.md](../productie/TECHNISCH.md)).
> Wel gecontroleerd: `docker compose config` leest `deploy/docker-compose.prod.yml` zonder fouten,
> `maak_certificaten.sh` maakt geldige certificaten, de mini-broker werkt met die certificaten over TLS, en
> alle opdrachten van `ops/onderhoud.py` werken. Zie ook [Bekende problemen](#227-bekende-problemen).

### 22.1 Overzicht

```mermaid
flowchart LR
    W["Weegschalen"] -- "MQTT/TLS :8883" --> M["mosquitto"]
    T["Tablets, pc"] -- "HTTPS :443" --> C["caddy"]
    C -- "http backend:8000" --> B["backend"]
    M -- "MQTT/TLS mosquitto:8883" --> B
    K["backup<br/>elke nacht"] -.-> V[("volume gramiq-data<br/>gramiq.db, logs")]
    B --- V
```

| Dienst | Image | Poorten naar buiten | Rol |
|---|---|---|---|
| `mosquitto` | `eclipse-mosquitto:2.0.20` | `8883` | MQTT-broker, enkel TLS en login |
| `backend` | `gramiq-backend:1.0.0` (gebouwd uit `deploy/Dockerfile`) | geen | API, dashboard, AI-modellen, SQLite |
| `caddy` | `caddy:2.8` | `443`, `80` | HTTPS en reverse proxy naar `backend:8000` |
| `backup` | `gramiq-backend:1.0.0` | geen | Elke nacht `ops/onderhoud.py backup` en `opruimen` |

Alle diensten zitten op het netwerk `intern` en hebben `restart: unless-stopped`. De backend is enkel via
Caddy bereikbaar.

### 22.2 Bestanden in `deploy/`

| Bestand | Inhoud |
|---|---|
| `Dockerfile` | Productie-image van de backend |
| `docker-compose.prod.yml` | De vier diensten, volumes en het netwerk |
| `Caddyfile` | HTTPS-configuratie van Caddy |
| `mosquitto/mosquitto.conf` | Mosquitto: enkel TLS, enkel met login, ACL |
| `mosquitto/acl` | Rechten per MQTT-gebruiker (wordt overschreven door `maak_mqtt_gebruikers.sh`) |
| `maak_certificaten.sh` | Eigen CA en servercertificaat voor de broker |
| `maak_mqtt_gebruikers.sh` | Wachtwoordbestand en ACL voor Mosquitto |
| `.env.voorbeeld` | Voorbeeld van `deploy/.env` (wachtwoorden en instellingen) |
| `requirements-prod.txt` | Vastgepinde Python-pakketten voor het image en de CI |
| `.gitignore` | Houdt `.env`, `certs/`, `mosquitto/wachtwoorden`, `kassadata/` en `backups/` uit git |

#### `Dockerfile`

Bouwen vanuit `real_data_prototype/GramIQ_RealData`: `docker build -f deploy/Dockerfile -t gramiq-backend:1.0.0 .`
(Compose doet dit zelf met `--build`).

| Onderdeel | Waarde |
|---|---|
| Basis | `python:3.12-slim` |
| Omgeving | `GRAMIQ_MODUS=productie`, `GRAMIQ_DB=/var/lib/gramiq/gramiq.db`, `GRAMIQ_LOG_MAP=/var/lib/gramiq/logs`, `GRAMIQ_DATA=/data`, plus `PYTHONDONTWRITEBYTECODE=1`, `PYTHONUNBUFFERED=1`, `PIP_NO_CACHE_DIR=1` |
| Pakketten | `pip install -r deploy/requirements-prod.txt` |
| Gebruiker | `gramiq` (uid 10001), eigenaar van `/var/lib/gramiq`; de code is van root en dus alleen-lezen voor de app |
| Gekopieerd | `backend/`, `ai/*.py`, `ai/*.json`, `data/annex1.csv`, `data/annex3.csv`, `data/annex4.csv`, `data/vraagprofiel.json`, `frontend/dist/`, `ops/`. Niet: `annex2.csv` (komt van de kassa), de `.joblib`-modellen, de simulator, de mini-broker, de tests |
| Werkmap | `/app/backend`, poort 8000 |
| Healthcheck | Elke 30 s (timeout 5 s, start-period 120 s, 3 pogingen): `GET http://127.0.0.1:8000/api/health` moet 200 geven |
| Start | `python -m uvicorn main:app --host 0.0.0.0 --port 8000 --proxy-headers --forwarded-allow-ips * --no-server-header --log-level warning`. `--proxy-headers` zodat de rate limit het echte IP-adres achter Caddy ziet |

#### `docker-compose.prod.yml`

Projectnaam `gramiq`. Relatieve paden gelden tegenover de map `deploy/` (de map van het Compose-bestand).

| Dienst | Instellingen |
|---|---|
| `mosquitto` | Poort `8883:8883`. Leest `mosquitto/mosquitto.conf`, `mosquitto/acl`, `mosquitto/wachtwoorden` en de map `certs/` (alles alleen-lezen). Volume `mosquitto-data` op `/mosquitto/data` |
| `backend` | `build: context ..`, `dockerfile: deploy/Dockerfile`. Omgeving: `GRAMIQ_MODUS: productie`, `GRAMIQ_DASHBOARD_GEBRUIKER`, `GRAMIQ_DASHBOARD_WACHTWOORD`, `GRAMIQ_BEHEER_WACHTWOORD`, `GRAMIQ_ALARM_WEBHOOK`, `GRAMIQ_BEWAAR_DAGEN` (uit `.env`), `MQTT_HOST: mosquitto`, `MQTT_POORT: "8883"`, `MQTT_TLS: "1"`, `MQTT_CA: /certs/ca.crt`, `MQTT_GEBRUIKER: backend`, `MQTT_WACHTWOORD: ${MQTT_WACHTWOORD_BACKEND}`. Volumes: `gramiq-data` op `/var/lib/gramiq`, `certs/ca.crt` op `/certs/ca.crt`, `${GRAMIQ_KASSADATA:-./kassadata}` op `/data/kassa` (alleen-lezen). Verder `read_only: true`, `tmpfs: /tmp`, `cap_drop: ALL`, `no-new-privileges:true` |
| `caddy` | Poorten `443:443` en `80:80` (80 enkel om door te sturen naar HTTPS). `Caddyfile` op `/etc/caddy/Caddyfile`, volume `caddy-data` op `/data`. `GRAMIQ_HOST: ${GRAMIQ_HOST:-gramiq.winkel.lan}` |
| `backup` | Image `gramiq-backend:1.0.0`, `user: "10001"`. Wacht in een lus tot 23:00 (klok van de container) en draait dan `python /app/ops/onderhoud.py backup --map /backups --bewaar 14` en `python /app/ops/onderhoud.py opruimen`. Omgeving `GRAMIQ_DB: /var/lib/gramiq/gramiq.db` en `GRAMIQ_BEWAAR_DAGEN`. Volumes: `gramiq-data` en `${GRAMIQ_BACKUP_MAP:-./backups}` op `/backups` |

Enkel de variabelen die in het Compose-bestand staan, komen in de containers. Een andere backendinstelling
(bv. `GRAMIQ_RATE_LIMIT`, [hoofdstuk 15](#15-backend)) moet je onder `environment:` van `backend` toevoegen.
Wat niet gezet is, krijgt de productiestandaard uit `backend/config.py`: `/docs` uit, tijdcontrole aan,
rate limit 1.200 per minuut.

#### `Caddyfile`

| Regel | Betekenis |
|---|---|
| `{$GRAMIQ_HOST}` | Het adres van de site, uit de omgeving van de `caddy`-dienst |
| `tls internal` | Caddy maakt een eigen certificaat (winkelnetwerk zonder publieke domeinnaam). Installeer de root-CA van Caddy eenmalig op de tablets en pc's. Met een echte domeinnaam: deze regel weghalen, dan haalt Caddy een Let's Encrypt-certificaat |
| `encode gzip` | Compressie |
| `reverse_proxy backend:8000` | Alles naar de backend |
| `header` | `Strict-Transport-Security "max-age=31536000"` toevoegen, `Server` weghalen |
| `log` | Toegangslog in `/data/access.log` (volume `caddy-data`), per 10 MB een nieuw bestand, 5 bewaard |

#### `mosquitto/mosquitto.conf` en `mosquitto/acl`

| Instelling | Waarde |
|---|---|
| Login | `allow_anonymous false`, `password_file /mosquitto/config/wachtwoorden` |
| Rechten | `acl_file /mosquitto/config/acl`, `per_listener_settings false` |
| Listener | `listener 8883`, `protocol mqtt` |
| TLS | `cafile /mosquitto/certs/ca.crt`, `certfile /mosquitto/certs/broker.crt`, `keyfile /mosquitto/certs/broker.key`, `tls_version tlsv1.2` |
| Limieten | `max_packet_size 65536`, `max_connections 200` (dezelfde grenzen als de mini-broker) |
| Opslag | `persistence true` in `/mosquitto/data/` |
| Log | naar stdout (`docker compose logs mosquitto`): `error`, `warning`, `notice`, en `connection_messages true` |

Het ACL-bestand in de repo bevat enkel `user backend` met `topic read gramiq/weegschaal/+`.
`maak_mqtt_gebruikers.sh` voegt per weegschaal `user weegschaal-NN` met `topic write gramiq/weegschaal/NN`
toe. Er is geen gebruiker `simulator` in productie.

#### `maak_certificaten.sh`

```bash
sh deploy/maak_certificaten.sh gramiq.winkel.lan 192.168.10.5   # hostnaam verplicht, IP-adres optioneel
```

| Bestand in `deploy/certs/` | Wat | Geldig |
|---|---|---|
| `ca.key`, `ca.crt` | Eigen CA (`/CN=GramIQ winkel-CA`, RSA 3072). Enkel gemaakt als `ca.key` nog niet bestaat | 3.650 dagen |
| `broker.key`, `broker.crt` | Servercertificaat (RSA 2048), `CN` = hostnaam, `subjectAltName` = `DNS:mosquitto`, `DNS:localhost`, `DNS:<hostnaam>` en eventueel `IP:<ip>`, `extendedKeyUsage=serverAuth` | 730 dagen |
| `ca.srl` | Serienummer van de CA | |

- `ca.crt` gaat naar elke weegschaal (firmware) en naar de backend. `ca.key` bewaar je offline.
- Rechten: `ca.key` 600, `broker.key` 644 (volgens het script moet Mosquitto in de container de sleutel kunnen lezen).
- Het script toont de vervaldatum; zet die in de onderhoudskalender.
- Vernieuwen: het script opnieuw draaien. Staat `ca.key` dan in `deploy/certs/`, dan blijft dezelfde CA en
  hoeft de firmware geen nieuwe `ca.crt`. Ontbreekt `ca.key` (offline bewaard), dan maakt het script een
  **nieuwe** CA en moeten alle weegschalen en de backend de nieuwe `ca.crt` krijgen. Zet `ca.key` dus eerst terug.
- Op Windows met Git Bash: `MSYS_NO_PATHCONV=1` staat in het script.

#### `maak_mqtt_gebruikers.sh`

```bash
sh deploy/maak_mqtt_gebruikers.sh 01 02 03 04   # de nummers van de weegschalen
```

- Heeft Docker (`eclipse-mosquitto:2.0.20` voor `mosquitto_passwd`) en `python3` nodig.
- Begint **telkens van nul**: `mosquitto/wachtwoorden` wordt leeggemaakt en `mosquitto/acl` overschreven.
  Elke keer krijgen `backend` en alle weegschalen een nieuw wachtwoord. Een weegschaal toevoegen met dit
  script betekent dus: alle nummers opnieuw opgeven en alle wachtwoorden vervangen.
- Wachtwoorden: `secrets.token_urlsafe(18)`, gehasht in `mosquitto/wachtwoorden` (rechten 600), en
  **eenmalig** op het scherm: `backend` → `MQTT_WACHTWOORD_BACKEND` in `deploy/.env`, `weegschaal-NN` →
  firmware van weegschaal NN.
- Een nummer met iets anders dan cijfers stopt het script (`Ongeldig nummer`). De backend aanvaardt enkel 1 tot
  3 cijfers.

#### `.env.voorbeeld`

Kopieer naar `deploy/.env` (staat in `.gitignore`). Het voorbeeld raadt wachtwoorden van minstens 16
willekeurige tekens aan: `python -c "import secrets; print(secrets.token_urlsafe(18))"`.

| Variabele | Voorbeeld | Gebruikt door | Uitleg |
|---|---|---|---|
| `GRAMIQ_HOST` | `gramiq.winkel.lan` | `caddy` | Adres van het dashboard |
| `GRAMIQ_DASHBOARD_GEBRUIKER` | `winkel` | `backend` | Filiaallogin |
| `GRAMIQ_DASHBOARD_WACHTWOORD` | leeg | `backend` | Verplicht, minstens 12 tekens; anders weigert de backend te starten |
| `GRAMIQ_BEHEER_WACHTWOORD` | leeg | `backend` | Beheerderscode, minstens 12 tekens en anders dan het dashboardwachtwoord. Leeg = beheer uit |
| `MQTT_WACHTWOORD_BACKEND` | leeg | `backend` (als `MQTT_WACHTWOORD`) | Uit `maak_mqtt_gebruikers.sh` |
| `GRAMIQ_ALARM_WEBHOOK` | leeg | `backend` | Optioneel, moet met `https://` beginnen (Teams/Slack) |
| `GRAMIQ_BEWAAR_DAGEN` | `400` | `backend`, `backup` | Bewaartermijn voor `opruimen` |
| `GRAMIQ_KASSADATA` | `./kassadata` | Compose | Map met de kassa-export, gekoppeld op `/data/kassa` |
| `GRAMIQ_BACKUP_MAP` | `./backups` | Compose | Map voor de back-ups, gekoppeld op `/backups` |

#### `requirements-prod.txt`

Vastgepind en getest met de testsuite op 2026-12-04: `numpy==2.4.6`, `pandas==3.1.2`, `fastapi==0.165.1`,
`starlette==1.10.0`, `pydantic==2.14.4`, `uvicorn==0.55.0`, `paho-mqtt==1.6.1`. Bijwerken volgens het
bestand: `pip install -U …`, `python -m pytest`, `pip-audit`, en dan de lijst aanpassen. De CI installeert
deze lijst ([hoofdstuk 23](#23-tests-en-ci)).

### 22.3 Installatie op de winkel-pc

Voorwaarden: Docker met Docker Compose, `sh`, `openssl` en `python3`, de repo op de pc, en een vaste
hostnaam of IP-adres (bv. `gramiq.winkel.lan`). Netwerk volgens
[productie/INFRASTRUCTUUR.md](../productie/INFRASTRUCTUUR.md): de weegschalen bereiken enkel poort 8883,
de tablets poort 443.

```bash
cd real_data_prototype/GramIQ_RealData

# 1. instellingen
cp deploy/.env.voorbeeld deploy/.env            # GRAMIQ_HOST, wachtwoorden en beheerderscode invullen

# 2. certificaten voor de broker (vervaldatum noteren)
sh deploy/maak_certificaten.sh gramiq.winkel.lan 192.168.10.5

# 3. MQTT-gebruikers: toont de wachtwoorden eenmalig
sh deploy/maak_mqtt_gebruikers.sh 01 02 03 04
#    -> backend-wachtwoord als MQTT_WACHTWOORD_BACKEND in deploy/.env
#    -> weegschaal-wachtwoorden + deploy/certs/ca.crt in de firmware

# 4. kassa-export (zie Bekende problemen) en map voor de back-ups
mkdir -p deploy/kassadata deploy/backups
cp <kassa-export>.csv deploy/kassadata/annex2.csv

# 5. starten
docker compose -f deploy/docker-compose.prod.yml --env-file deploy/.env up -d --build

# 6. controleren
docker compose -f deploy/docker-compose.prod.yml ps
curl -k https://gramiq.winkel.lan/api/health     # {"status":"ok",...}
```

Daarna:

1. Bewaar `deploy/.env`, `deploy/certs/` en `deploy/mosquitto/wachtwoorden` in de wachtwoordkluis van de
   winkel; ze staan niet in git. Zet `ca.key` offline.
2. De back-updienst draait als uid 10001 en schrijft in `deploy/backups`: die map moet voor die gebruiker
   schrijfbaar zijn.
3. Installeer de root-CA van Caddy op de tablets (HTTPS zonder waarschuwing).
4. Meld je aan op `https://<GRAMIQ_HOST>`. Koppel in het tabblad Beheer elke weegschaal aan een product.
5. Draai de belastingstest en test één keer back-up en herstel
   ([productie/SUPPORT_ONDERHOUD.md](../productie/SUPPORT_ONDERHOUD.md)). `tests/belastingstest.py` publiceert
   als één MQTT-gebruiker op de topics vanaf 101; in de productie-ACL bestaat zo'n gebruiker niet
   ([hoofdstuk 23](#23-tests-en-ci)).

`/api/health` geeft 200 als de database leesbaar is en de backend met Mosquitto verbonden is, anders 503.
Weigert de backend te starten, dan staat de reden in `docker compose -f deploy/docker-compose.prod.yml logs backend`
(`Productiemodus geweigerd, de installatie is niet veilig: …`).

Zonder Docker (Windows-dienst met NSSM, Mosquitto voor Windows, Caddy voor Windows): zie
[productie/TECHNISCH.md](../productie/TECHNISCH.md#installatie-in-productie-winkel-pc).

### 22.4 Updaten

1. Back-up maken in de draaiende back-updienst:
   ```bash
   docker compose -f deploy/docker-compose.prod.yml exec backup python /app/ops/onderhoud.py backup --map /backups --bewaar 14
   ```
2. De nieuwe versie ophalen (`git pull`), met groene CI ([hoofdstuk 23](#23-tests-en-ci)).
3. Opnieuw bouwen en starten:
   ```bash
   docker compose -f deploy/docker-compose.prod.yml --env-file deploy/.env up -d --build
   ```
4. `/api/health` en het dashboard nakijken.

De database werkt zichzelf bij bij de start (`backend/database.py` → `Database._migreer()`, schemaversie 3
in de tabel `schema_info`). Een nieuwere Mosquitto- of Caddy-versie: de tag in `docker-compose.prod.yml`
aanpassen (voor Mosquitto ook `IMG` in `maak_mqtt_gebruikers.sh`), dan
`docker compose -f deploy/docker-compose.prod.yml pull mosquitto caddy` en stap 3.

### 22.5 Terugrollen

Het image heet altijd `gramiq-backend:1.0.0`; een nieuwe build overschrijft het vorige. Terugrollen is dus:

1. De vorige versie uit git terugzetten (`git checkout <vorige commit of tag>`).
2. `docker compose -f deploy/docker-compose.prod.yml --env-file deploy/.env up -d --build`.
3. Klopt de data niet meer, de back-up van vóór de update terugzetten:
   ```bash
   docker compose -f deploy/docker-compose.prod.yml stop backend
   docker compose -f deploy/docker-compose.prod.yml run --rm -v /pad/naar/backups:/backups backend \
       python /app/ops/onderhoud.py herstel /backups/gramiq-JJJJMMDD-HHMMSS.db
   docker compose -f deploy/docker-compose.prod.yml start backend
   ```

Of een oudere backend met een nieuwere database werkt, is niet getest. Een vorig AI-model terugzetten gaat
op dezelfde manier: `ai/model_*.json` komen uit git mee in het image ([hoofdstuk 18](#18-ai-modellen-data-weegschaalsimulatie-features-en-training)).

### 22.6 `ops/onderhoud.py`

Kan draaien terwijl de backend draait, behalve `herstel`. De database is `GRAMIQ_DB`, anders
`data/gramiq.db`.

| Opdracht | Opties (standaard) | Wat | Exitcode |
|---|---|---|---|
| `backup` | `--map` (`GRAMIQ_BACKUP_MAP`, anders `data/backups`), `--bewaar` (14) | Consistente kopie met de online-back-up van SQLite (`Database.backup()`), daarna `PRAGMA integrity_check`. Bestand `gramiq-JJJJMMDD-HHMMSS.db`. Enkel de laatste `--bewaar` kopieën blijven staan; `--bewaar 0` verwijdert niets | 0; een beschadigde kopie geeft een fout |
| `opruimen` | `--dagen` (`GRAMIQ_BEWAAR_DAGEN`, anders 400) | Verwijdert metingen en voorspellingen ouder dan `--dagen` vóór de laatste meting, geweigerde berichten ouder dan `--dagen` volgens de klok van de server, en AI-evaluaties ouder dan 2 × `--dagen`. Daarna een WAL-checkpoint. Toont het aantal per tabel | 0 |
| `controle` | geen | `PRAGMA integrity_check`, toont `Database: ok` | 0 als ok, anders 1 |
| `rapport` | `--dagen` (7) | AI-Ops weekrapport: fout van de leeg-voorspellingen en van de bestelling tegenover de testcijfers in `ai/model_rapport.json` en `ai/bestel_rapport.json`, en de geweigerde berichten per reden. Oordeel `ALARM` als er minstens 30 evaluaties zijn en de fout meer dan 1,5 × de testfout is, of als de bestelling op minstens 7 dagen minder dan 60% van de dagen volstond | 1 bij `ALARM`, anders 0 |
| `herstel <bestand>` | geen | Controleert de back-up, bewaart de huidige database als `gramiq.db.voor-herstel`, verwijdert `-wal` en `-shm` en kopieert de back-up op de plaats van de database. **Stop eerst de backend**, start hem daarna opnieuw | 0; 1 als de back-up beschadigd is |

```bash
cd real_data_prototype/GramIQ_RealData
python ops/onderhoud.py backup --map D:/gramiq-backups --bewaar 14
python ops/onderhoud.py opruimen
python ops/onderhoud.py controle
python ops/onderhoud.py rapport
python ops/onderhoud.py herstel D:/gramiq-backups/gramiq-20261204-230000.db
```

**Let op bij `herstel`:** bestaat het opgegeven bestand niet (tikfout), dan maakt SQLite een leeg bestand
aan, slaagt de controle, en wordt de database vervangen door een leeg bestand (gecontroleerd). De vorige
database staat dan nog in `gramiq.db.voor-herstel`. Kijk het pad dus eerst na. Een bestand dat geen
SQLite-database is, geeft een foutmelding en zet niets terug.

#### Planning

Volgens [productie/SUPPORT_ONDERHOUD.md](../productie/SUPPORT_ONDERHOUD.md):

| Wanneer | Opdracht | In Docker |
|---|---|---|
| Elke nacht 23:00 | `backup` (14 bewaard) en `opruimen` | De dienst `backup` doet dit zelf |
| Elke maandagochtend | `rapport` (exitcode 1 = actie nodig, zie [productie/AIOPS.md](../productie/AIOPS.md)) | `docker compose -f deploy/docker-compose.prod.yml exec backup python /app/ops/onderhoud.py rapport` |
| Voor monitoring | `controle` (exitcode 1 = probleem) | idem met `controle` |
| Elk kwartaal | Herstel van een back-up testen | zie [Terugrollen](#225-terugrollen) |

De docstring van `ops/onderhoud.py` noemt `opruimen` wekelijks; de Compose-dienst doet het elke nacht.
Zonder Docker plan je dezelfde opdrachten met cron of de Windows Taakplanner, bv. met cron:

```text
0 23 * * *  cd /pad/naar/GramIQ_RealData && python ops/onderhoud.py backup --map /pad/naar/backups && python ops/onderhoud.py opruimen
0 7  * * 1  cd /pad/naar/GramIQ_RealData && python ops/onderhoud.py rapport
```

Zet `GRAMIQ_DB` als de database niet in `data/gramiq.db` staat.

### 22.7 Bekende problemen

| Probleem | Gevolg | Waar |
|---|---|---|
| De kassa-export wordt gekoppeld op `/data/kassa`, maar `ai/echte_data.py` zoekt `annex2.csv` in `GRAMIQ_DATA` (`/data`), `/app/data` en `archive (1)` | De backend vindt `annex2.csv` niet: het bestelmodel laadt niet (`/api/status` → `"bestelmodel": false`), `/api/bestelling` geeft `{"beschikbaar": false}`. Mogelijke oplossing (nog niet in de code): `GRAMIQ_DATA: /data/kassa` bij de backend in `docker-compose.prod.yml` | `deploy/docker-compose.prod.yml`, `ai/echte_data.py` → `_pad()` |
| `herstel` met een pad dat niet bestaat | Lege database (zie hierboven) | `ops/onderhoud.py` → `herstel()` |
| `maak_mqtt_gebruikers.sh` vervangt altijd alle wachtwoorden | Een weegschaal toevoegen = alle firmware en `deploy/.env` bijwerken | `deploy/maak_mqtt_gebruikers.sh` |
| `maak_certificaten.sh` zonder `ca.key` maakt een nieuwe CA | Alle weegschalen hebben een nieuwe `ca.crt` nodig | `deploy/maak_certificaten.sh` |
| Container-opstelling nooit gebouwd of gestart | Rechten op `certs/`, `mosquitto/wachtwoorden` en `backups/`, de healthcheck en de nachtelijke back-up zijn niet getest | `deploy/` |

---

## 23. Tests en CI

Voor ontwikkelaars die de tests willen draaien, begrijpen of uitbreiden. Dit hoofdstuk beschrijft de testsuite in
`real_data_prototype/GramIQ_RealData/tests/` per bestand, de gedeelde opzet in `conftest.py`, de
regressie-momentopname, de performantie- en belastingstest en de GitHub Actions-workflow. De teststrategie
(wie test wat, wanneer) staat in [productie/TESTPLAN.md](../productie/TESTPLAN.md). Paden zonder map ervoor
zijn relatief tegenover `real_data_prototype/GramIQ_RealData/`.

### 23.1 Snel

```bash
cd real_data_prototype/GramIQ_RealData
python -m pytest                      # 170 tests: alles behalve performantie
python -m pytest -m performance       # de 9 performantietests
python -m pytest tests/test_login.py  # één bestand
python -m pytest --nieuwe-snapshot    # na een bewuste wijziging aan de AI-uitvoer (zie hieronder)
python tests/belastingstest.py        # belastingstest tegen een draaiende installatie
```

Nodig: de pakketten uit `requirements.txt` (hoofdmap) plus `pytest` en `httpx`. Met de omgeving van `start.py`:

```bash
python start.py --installeer                       # maakt .venv in de hoofdmap
.venv/bin/python -m pip install pytest httpx       # Windows: .venv\Scripts\python -m pip install pytest httpx
cd real_data_prototype/GramIQ_RealData
../../.venv/bin/python -m pytest                   # Windows: ..\..\.venv\Scripts\python -m pytest
```

scikit-learn is niet nodig: de tests gebruiken de draagbare modellen (`ai/*.json`).

### 23.2 Resultaat van de laatste run (18 december 2026)

Gedraaid in de ontwikkelomgeving (Linux, Python 3.13.18, pytest 9.1.1), met
`python -m pytest -q -p no:cacheprovider` en `python -m pytest -q -p no:cacheprovider -m performance`:

| Commando | Resultaat | Duur (pytest) |
|---|---|---|
| `python -m pytest` | 169 geslaagd, 1 mislukt, 9 niet geselecteerd | 10,9 s |
| `python -m pytest -m performance` | 9 geslaagd, 170 niet geselecteerd | 10,4 s |

**De ene fout** is `tests/test_beveiliging.py::test_geen_paden_of_gebruikersnamen_in_antwoorden[/api/database]`
en ligt aan de omgeving, niet aan de backend. De test zoekt de gebruikersnaam van het besturingssysteem
(`getpass.getuser()`) in het antwoord. In deze omgeving heet die gebruiker `root`, en dat woord zit toevallig in
de veldnaam `grootte_mb` van `/api/database`. Op een machine met een andere gebruikersnaam (ook in CI) slaagt de
test.

Gemeten in de performantietests van die run:

| Test | Eis | Gemeten |
|---|---|---|
| `test_verwerkingssnelheid` | ≥ 200 berichten/s | 20.679 berichten in 5,2 s = 3.992 berichten/s |
| `test_ongeldige_berichten_zijn_goedkoop` | ≥ 5.000 berichten/s | 230.219 berichten/s |
| `test_api_latentie` `/api/bakken` | p95 < 200 ms | p95 13,3 ms |
| `test_api_latentie` `/api/status` | p95 < 200 ms | p95 4,4 ms |
| `test_api_latentie` `/api/bestelling` | p95 < 200 ms | p95 15,4 ms |
| `test_api_latentie` `/api/historiek/01?uren=4` | p95 < 200 ms | p95 4,8 ms |
| `test_api_latentie` `/api/aiops` | p95 < 300 ms | p95 6,1 ms |
| `test_api_latentie` `/api/lab/leeg?bak=02&kg=4&tijd=15:00` | p95 < 500 ms | p95 8,1 ms |
| `test_databasegroei` | < 300 MB per weegschaal per jaar | 124 bytes per meting, ~229 MB per weegschaal per jaar |

Tijdens de performantietests verschijnt de logregel `AI-Ops status ok -> alarm: 15000 van … berichten
geweigerd (>5%)`. Dat is verwacht: `test_ongeldige_berichten_zijn_goedkoop` stuurt bewust 15.000 foute berichten.

Dezelfde dag, met de commando's uit CI: `bandit -r backend mqtt_broker.py ops -ll` vond geen problemen
(exitcode 0; 3 regels zijn gemarkeerd met `# nosec`), en `npm audit --audit-level=moderate` vond 0
kwetsbaarheden (gedraaid met `--package-lock-only` op een kopie van `package.json` en `package-lock.json`).
`pip-audit` is hier niet gedraaid.

### 23.3 pytest.ini

```ini
[pytest]
testpaths = tests
addopts = -ra -m "not performance"
markers =
    performance: trage belastings- en snelheidstests (python -m pytest -m performance)
filterwarnings =
    ignore::DeprecationWarning
```

- `addopts` sluit de performantietests standaard uit. Een `-m` op de opdrachtregel vervangt die van `addopts`:
  `-m performance` draait enkel de performantietests, `-m ""` alle 179.
- `tests/test_performance.py` zonder `-m performance` geeft *no tests collected (9 deselected)*.
- `-ra` toont op het einde een samenvatting van alles wat niet slaagde (ook overgeslagen tests).
- De enige marker is `performance`. De docstring van `conftest.py` noemt ook `python -m pytest -m "not traag"`,
  maar een marker `traag` bestaat niet: dat commando vervangt `-m "not performance"` en draait dus alle 179
  tests, performantietests inbegrepen.

### 23.4 Aantallen per bestand

Geteld met `python -m pytest --collect-only -q` (geparametriseerde tests tellen per geval):

| Bestand | Testfuncties | Tests | Soort | Wat |
|---|---|---|---|---|
| `test_validatie.py` | 8 | 40 | security | Invoercontrole op MQTT-berichten (`validatie.valideer()`), backend crasht nooit |
| `test_beveiliging.py` | 20 | 49 | security | Login, headers, datalekken, docs, CORS, rate limit, foute API-invoer, productieconfiguratie |
| `test_login.py` | 11 | 17 | security | Aanmeldpagina en sessiecookie |
| `test_mqtt_broker.py` | 7 | 16 | security | Login en rechten op de mini-broker, met echte paho-klanten |
| `test_toezicht_beheer.py` | 20 | 31 | functioneel + security | Bestelling bevestigen, beheer, CSRF, beheerderscode |
| `test_regressie.py` | 3 | 3 | regressie | Momentopname van de AI-uitvoer, kwaliteitsdrempels, API-contract |
| `test_aiops.py` | 10 | 10 | AI-Ops | De monitor rekent fouten juist uit en slaat alarm |
| `test_onderhoud.py` | 4 | 4 | onderhoud | Back-up, rotatie, bewaartermijn, schijf niet vol |
| **Standaard (`python -m pytest`)** | **83** | **170** | | |
| `test_performance.py` | 4 | 9 | performantie | Snelheid, latentie, databasegroei (`-m performance`) |
| **Totaal** | **87** | **179** | | |

Dat komt overeen met de 170 tests + 9 performantietests in [productie/TESTPLAN.md](../productie/TESTPLAN.md),
[productie/README.md](../productie/README.md) en de [README](../README.md).

### 23.5 conftest.py

`tests/conftest.py` laadt de backend één keer, zonder MQTT en met een lege database in een tijdelijke map, zodat
`data/gramiq.db` onaangeroerd blijft. Bij het importeren van `conftest.py` (vóór elke test):

| Omgevingsvariabele | Waarde | Gevolg |
|---|---|---|
| `GRAMIQ_GEEN_MQTT` | `1` | geen MQTT- en AI-Ops-thread; tests sturen berichten rechtstreeks naar `main.verwerk_bericht()` |
| `GRAMIQ_DB` | `<tijdelijke map>/test.db` | eigen database |
| `GRAMIQ_LOG_MAP` | `<tijdelijke map>/logs` | geen logbestanden in `data/logs` |
| `GRAMIQ_MODUS` | `demo` | |
| `GRAMIQ_LOG_NIVEAU` | `WARNING` | minder uitvoer |

De tijdelijke map komt van `tempfile.mkdtemp(prefix="gramiq-test-")` en wordt na de run niet opgeruimd.
Daarnaast zet `conftest.py` `backend/`, `ai/`, `ops/`, `tests/` en de map `GramIQ_RealData/` vooraan in
`sys.path`, zodat de tests `import main`, `import config`, `import onderhoud` enzovoort kunnen doen.

| Fixture | Bereik | Wat |
|---|---|---|
| `main` | sessie | `import main`: de hele backend, één keer per testrun |
| `client` | sessie | `fastapi.testclient.TestClient(main.app)` |
| `inst` | per test | geeft `main.INST` (de instellingen van de draaiende backend); na de test worden alle velden teruggezet. Zo kan een test login, modus, rate limit of docs veranderen zonder de andere tests te storen |

| Optie | Wat |
|---|---|
| `--nieuwe-snapshot` | regressie: schrijf een nieuwe momentopname van de AI-uitvoer (zie [hieronder](#237-regressietest-en-momentopname)) |

Alle tests met `main` of `client` delen dus één backend en één database: metingen die een test verwerkt, blijven
zichtbaar voor de tests erna. Tests die een eigen toestand nodig hebben, maken die zelf: een eigen `Database` in
een tijdelijke map (`test_aiops.py`, `test_onderhoud.py`), een eigen `TestClient` (`test_login.py`,
`test_rate_limit`) of een eigen broker (`test_mqtt_broker.py`).

### 23.6 Per testbestand

#### test_validatie.py (40)

| Test | Aantal | Controleert |
|---|---|---|
| `test_geldig_bericht` | 1 | Een geldig bericht geeft een `Meting` |
| `test_bak_id_als_getal_en_zonder_voorloopnul` | 1 | `bak_id` 1 op topic `…/1` wordt `"01"` |
| `test_ongeldige_berichten_worden_geweigerd` | 26 | Elk soort fout bericht krijgt de juiste reden: `geen_json` (3), `geen_object` (2), `gewicht_geen_getal` (6), `gewicht_niet_eindig` (2), `gewicht_buiten_bereik` (2), `bak_id_ongeldig` (5), `topic_bak_verschilt` (1), `tijdstip_ongeldig` (4), `te_groot` (1) |
| `test_topic_buiten_gramiq_wordt_geweigerd` | 1 | `topic_ongeldig` |
| `test_tijdcontrole_in_productie` | 1 | Met de serverklok: 4 min vooruit en 22 uur oud mag; 30 min vooruit (`tijdstip_toekomst`) en 3 dagen oud (`tijdstip_te_oud`) niet |
| `test_backend_crasht_nooit_op_fout_bericht` | 8 | `main.verwerk_bericht()` geeft `False`, de weigering wordt geteld, `/api/bakken` en `/api/status` blijven 200 (regressie voor de crash uit fase 1) |
| `test_geweigerd_bericht_verandert_niets` | 1 | Na een geweigerd bericht blijft het gewicht in `/api/bakken` gelijk |
| `test_replay_van_oud_bericht_geweigerd_in_productie` | 1 | In productiemodus wordt een ouder bericht geweigerd met `tijdstip_achteruit` |

#### test_beveiliging.py (49)

| Test | Aantal | Controleert |
|---|---|---|
| `test_zonder_login_geen_toegang` | 9 | Met login aan: 9 routes geven 401, zonder `WWW-Authenticate`-header |
| `test_dashboard_zelf_laadt_zonder_login_maar_zonder_gegevens` | 1 | `GET /` geeft de pagina (`<div id="root">`) maar geen gegevens |
| `test_fout_wachtwoord_geweigerd` | 4 | Foute Basic-logins: 401 |
| `test_kapotte_auth_header_geeft_401_geen_500` | 1 | Kapotte `Authorization`-headers: 401, geen 500 |
| `test_juiste_login_geeft_toegang` | 1 | Juiste Basic-login: 200 |
| `test_health_zonder_login_en_zonder_details` | 1 | `/api/health` zonder login, met precies de sleutels `status`, `database`, `mqtt`, `ai_model`, `uptime_s` |
| `test_beveiligingsheaders` | 1 | `nosniff`, `DENY`, `no-referrer`, `frame-ancestors 'none'`, CSP zonder externe bronnen, `Cache-Control: no-store` op `/api/*` |
| `test_geen_cors_wildcard` | 1 | Geen `Access-Control-Allow-Origin` voor een vreemde `Origin` |
| `test_geen_paden_of_gebruikersnamen_in_antwoorden` | 4 | Geen paden of gebruikersnaam in `/api/status`, `/api/database`, `/api/health`, `/api/weegschalen` (zie de fout hierboven) |
| `test_status_toont_geen_wachtwoorden` | 1 | Het MQTT-wachtwoord staat niet in `/api/status` |
| `test_docs_uit_in_productie` | 1 | `/docs`, `/redoc`, `/openapi.json`: 404 als docs uit staan |
| `test_docs_aan_in_demo` | 1 | `/openapi.json`: 200 als docs aan staan |
| `test_rate_limit` | 1 | Limiet 5: vijf keer 200, dan 429; per IP; 0 = uit |
| `test_health_valt_niet_onder_rate_limit` | 1 | `/api/health` blijft 200 |
| `test_foute_invoer_geeft_4xx_nooit_500` | 14 | Foute parameters (`../`, SQL, NaN, negatief, te lang, …): altijd 4xx |
| `test_sql_injectie_via_datum_onmogelijk` | 1 | 422 en de database blijft intact |
| `test_productie_weigert_onveilige_config` | 1 | Productie zonder login en MQTT-login: `OngeldigeInstelling` |
| `test_productie_weigert_kort_wachtwoord_en_cors_wildcard` | 1 | Kort wachtwoord en `GRAMIQ_CORS_ORIGINS=*` geweigerd |
| `test_veilige_productieconfig_start` | 1 | Een veilige productieconfiguratie start, met TLS, poort 8883, docs uit, tijdcontrole aan |
| `test_alarm_webhook_enkel_https` | 3 | `file://`, `ftp://` en `javascript:` geweigerd |

#### test_login.py (17)

| Test | Aantal | Controleert |
|---|---|---|
| `test_sessie_zonder_login_vereist` | 1 | Zonder login ingesteld: `{"login_vereist": false, "aangemeld": true}` |
| `test_aanmelden_geeft_veilige_cookie_en_toegang` | 1 | Cookie `gramiq_sessie` met `HttpOnly` en `SameSite=Strict`, zonder `Secure` in de demo; daarna toegang |
| `test_cookie_secure_in_productie` | 1 | `Secure` in productiemodus |
| `test_foute_aanmelding` | 4 | 401, geen cookie, dezelfde melding voor gebruiker en wachtwoord |
| `test_afmelden_maakt_sessie_meteen_ongeldig` | 1 | Na afmelden is ook een bewaarde (gestolen) cookie ongeldig |
| `test_verzonnen_of_verlopen_token` | 1 | Verzonnen token, te lang token, verlopen na `SESSIE_DUUR_S` |
| `test_nieuw_token_bij_elke_aanmelding` | 1 | Geen session fixation |
| `test_brute_force_wordt_afgeremd` | 1 | Na `LOGIN_MAX_FOUTEN` (10) fouten: 429, ook met het juiste wachtwoord |
| `test_aanmelden_vanaf_andere_website_geweigerd` | 1 | Vreemde `Origin`: 403; formulierdata: 415 |
| `test_aanmelden_strikte_invoer` | 4 | Ontbrekend veld, fout type, extra veld, lijst: 422 |
| `test_basic_blijft_werken_voor_scripts` | 1 | HTTP Basic werkt nog voor scripts |

#### test_mqtt_broker.py (16)

De module-fixture `poort` start `mqtt_broker.Broker` op een vrije poort van `127.0.0.1`, in een eigen thread,
met de gebruikers `backend`, `simulator` en `weegschaal-01`.

| Test | Aantal | Controleert |
|---|---|---|
| `test_login_geweigerd` | 4 | Zonder login, fout wachtwoord, onbekende gebruiker, leeg wachtwoord: CONNACK 4 |
| `test_juiste_login` | 1 | CONNACK 0 |
| `test_weegschaal_kan_niet_voor_andere_bak_sturen` | 1 | `weegschaal-01` publiceert op `…/01` en `…/02`; de backend ontvangt enkel `…/01` |
| `test_weegschaal_mag_niet_meeluisteren` | 1 | Abonnement op `gramiq/#` krijgt `0x80` |
| `test_te_groot_pakket_sluit_verbinding` | 1 | Een CONNECT-kop met een lengte van ~2 MB: geen CONNACK, verbinding dicht |
| `test_acl_regels` | 7 | `mag_publiceren()` voor `simulator`, `weegschaal-07`, `backend` en zonder gebruiker |
| `test_acl_abonneren` | 1 | `mag_abonneren()`: enkel `backend` op `gramiq/weegschaal/+` |

#### test_toezicht_beheer.py (31)

Fixtures: `schone_rem` (autouse, leegt de teller van foute beheerderscodes), `voorstel` (verwerkt een meting
van bak 01 en neemt de eerste bak uit `/api/bestelling`), `nieuwe_weegschaal` (weegschaal 77 meldt zich, en wordt
na de test weer ontkoppeld).

| Test | Aantal | Controleert |
|---|---|---|
| `test_voorstel_bevestigen` | 1 | `POST /api/bestelling/{bak}` bewaart de bestelling naast het voorstel |
| `test_grote_afwijking_vraagt_een_reden` | 1 | 20 kg meer: 422 zonder reden, 200 met reden |
| `test_kleine_afwijking_mag_zonder_reden` | 1 | 0,3 kg meer: 200 |
| `test_bevestigen_strikte_invoer` | 7 | Negatief, te groot, tekst, leeg, vrije tekst als reden, extra velden: 422 |
| `test_nan_en_oneindig_geweigerd` | 1 | `NaN` en `Infinity`: 422 |
| `test_bak_zonder_voorstel` | 1 | Bak 999: 404 |
| `test_aiops_toont_menselijk_toezicht` | 1 | `/api/aiops` → `menselijk_toezicht` |
| `test_reden_is_vaste_lijst_zonder_vrije_tekst` | 1 | De redenen zijn vaste codes |
| `test_andere_website_kan_niet_bestellen` | 1 | Vreemde `Origin`, `Sec-Fetch-Site: cross-site`, `Origin: null`: 403; formulierdata: 415 |
| `test_eigen_dashboard_mag_wel` | 1 | Eigen `Origin` en `same-origin`: 200 |
| `test_te_groot_verzoek` | 1 | Meer dan 8 KB: 413 |
| `test_bevestigen_vraagt_login` | 1 | Met login aan en zonder login: 401 |
| `test_weegschaal_koppelen_aan_product` | 1 | `PUT /api/weegschalen/77` koppelt aan Broccoli, de bak verschijnt, het logboek telt de wijziging |
| `test_product_toevoegen_en_koppelen` | 1 | `POST /api/producten`: 201, dubbele naam 409, koppelen, geen bestelvoorstel zonder kassacode |
| `test_product_strikte_invoer` | 6 | `<script>`, SQL, stukgewicht 0, te grote capaciteit, lege naam, extra veld `ai_code`: 422 |
| `test_weegschaal_fouten` | 1 | Onbekend product of weegschaal 404, lege body 422, te grote tarra 422, veld `id` 422 |
| `test_beheer_vraagt_beheerderscode` | 1 | Zonder of met foute `X-GramIQ-Beheer`: 403; juiste code: 200 |
| `test_brute_force_op_beheerderscode_wordt_afgeremd` | 1 | Na `BEHEER_MAX_FOUTEN` (10) fouten: 429, ook met de juiste code |
| `test_productie_zonder_beheerderscode_is_beheer_uit` | 1 | Productie zonder code: 403 *uitgeschakeld* |
| `test_configuratie_beheerderscode` | 1 | `config.laad()` weigert een korte code en een code gelijk aan het dashboardwachtwoord |

#### test_regressie.py (3)

| Test | Controleert |
|---|---|
| `test_voorspellingen_gelijk_aan_momentopname` | De AI-uitvoer voor vaste scenario's is gelijk aan `tests/regressie_snapshot.json` |
| `test_model_beter_dan_simpele_regel` | De kwaliteitsdrempels uit de testrapporten (zie hieronder) |
| `test_api_contract_dashboard` | Velden die het dashboard gebruikt, in `/api/bakken`, `/api/status`, `/api/bestelling` en `/api/model` |

#### test_aiops.py (10)

Elke test (behalve de laatste) maakt een `AiMonitor` met een eigen tijdelijke `Database` (`flush_interval=0.05`)
en vaste referentiecijfers (`REF_LEEG`, `REF_BESTEL`), en speelt een scenario met een gekende uitkomst.

| Test | Controleert |
|---|---|
| `test_fout_wordt_juist_berekend` | Fout model 10 min, simpele regel 50 min, binnen de marge |
| `test_fout_in_open_minuten_nacht_telt_niet` | Van 21:30 tot de volgende ochtend telt de nacht niet mee |
| `test_bijvullen_censureert` | Bijgevuld vóór leeg: geen evaluatie, één gecensureerde voorspelling |
| `test_zeker_gemist_als_bovengrens_voorbij_en_niet_leeg` | `zeker_gemist` telt |
| `test_alarm_bij_slechte_kwaliteit` | 7 dagen slechter dan de simpele regel: status *alarm* |
| `test_onvoldoende_data_geeft_geen_vals_alarm` | Status *onvoldoende_data* |
| `test_bestelling_alarm_als_ze_te_vaak_niet_volstond` | Volstond < 60%: *alarm* |
| `test_datakwaliteit_alarm_bij_veel_geweigerde_berichten` | Meer dan 5% geweigerd: *alarm*, per reden geteld |
| `test_stille_weegschaal` | Een weegschaal die zwijgt, staat in `stille_weegschalen` |
| `test_aiops_endpoint` | `GET /api/aiops` geeft 200 met de verwachte onderdelen |

#### test_onderhoud.py (4)

Een eigen tijdelijke `Database` met één product.

| Test | Controleert |
|---|---|
| `test_backup_is_consistent_en_volledig` | `Database.backup()`: integriteit ok, alle 500 metingen aanwezig |
| `test_backup_rotatie` | `onderhoud.backup(..., bewaar=3)` laat enkel de 3 nieuwste kopieën staan |
| `test_bewaartermijn` | `Database.opruimen(60)` verwijdert enkel de te oude meting |
| `test_geweigerde_berichten_vullen_de_schijf_niet` | 5.100 geweigerde berichten geven hoogstens 4 rijen; vreemde topics worden `(ander topic)` |

`onderhoud.herstel()`, `controle` en `rapport` hebben geen test, al noemt de docstring van het bestand ook *herstel*.

#### test_performance.py (9)

Alle tests hebben de marker `performance` (`pytestmark`). De autouse-fixture `geen_rate_limit` zet de rate limit
uit; de module-fixture `een_dag` maakt met `replay.berichten("2023-06-02 08:30", dagen=1)` één dag
weegschaalberichten.

| Test | Aantal | Controleert |
|---|---|---|
| `test_verwerkingssnelheid` | 1 | Eén dag berichten door `main.verwerk_bericht()`: ≥ 200 per seconde |
| `test_ongeldige_berichten_zijn_goedkoop` | 1 | 15.000 foute berichten: ≥ 5.000 per seconde |
| `test_api_latentie` | 6 | 100 verzoeken per route; p95 onder de grens (200, 300 of 500 ms, zie de tabel bovenaan) |
| `test_databasegroei` | 1 | Na `VACUUM` en een WAL-checkpoint: bytes per meting × 6 × 60 × 14 × 365 < 300 MB |

De eisen en hun herkomst staan in de docstring van het bestand en in [productie/SLA.md](../productie/SLA.md).

### 23.7 Regressietest en momentopname

`tests/regressie_snapshot.json` bevat de uitvoer van de AI voor vaste scenario's:

| Deel | Scenario's | Bewaarde waarden |
|---|---|---|
| `leeg` | 5 aanroepen van `/api/lab/leeg` (`LEEG_SCENARIOS`: bak, kg, tijd, weekdag, drukte) | `minuten`, `minuten_min`, `minuten_max`, `baseline_min`, `status` |
| `bestelling` | 4 aanroepen van `/api/lab/bestelling` (`BESTEL_SCENARIOS`: bak en datum) | `verwacht_kg`, `veilig_kg`, `bestel_kg` |

**Vergelijken.** Kommagetallen mogen 0,15 verschillen (`pytest.approx(v, abs=0.15)`), al de rest (status,
gehele getallen, de invoer) moet exact gelijk zijn. De scenario's worden in volgorde vergeleken met `zip()`.

**Kwaliteitsdrempels** (`test_model_beter_dan_simpele_regel`), gelezen uit `ai/model_rapport.json` en
`ai/bestel_rapport.json`, dus uit het rapport van de laatste training:

| Drempel | Nu in het rapport |
|---|---|
| `MAE_model_bak_laag` < `MAE_baseline_bak_laag` | 49,7 < 80,9 min |
| `MAE_model_min` < `MAE_baseline_min` | 80,3 < 122,6 min |
| `dekking_marge` ≥ 0,75 | 0,843 |
| bestelmodel `MAE_model_kg` < `MAE_vorige_week_kg` | 4,65 < 6,55 kg |
| bestelmodel `genoeg_met_bestelling` ≥ 0,70 | 0,781 |

**Wanneer een nieuwe momentopname?** Enkel na een *bewuste* wijziging aan de AI-uitvoer: een hertraind model,
nieuwe features, andere marges. Faalt de test zonder dat je zoiets bedoelde, dan heeft je wijziging de
voorspellingen onbedoeld veranderd.

**Hoe:**

```bash
cd real_data_prototype/GramIQ_RealData
python -m pytest tests/test_regressie.py --nieuwe-snapshot   # schrijft tests/regressie_snapshot.json
git diff tests/regressie_snapshot.json                        # nakijken wat er veranderde
python -m pytest                                              # alles opnieuw, nu tegen de nieuwe momentopname
```

Met `--nieuwe-snapshot` schrijft de test het bestand en wordt hij overgeslagen met de melding *Nieuwe
momentopname geschreven; controleer en commit tests/regressie_snapshot.json*. Hetzelfde gebeurt als het bestand
ontbreekt. Leg in de commit uit waarom de cijfers veranderden (zie ook [productie/TECHNISCH.md](../productie/TECHNISCH.md#ontwikkelen)).
Voeg je een scenario toe, maak dan ook een nieuwe momentopname: `zip()` vergelijkt enkel zoveel scenario's als
er in de oude momentopname staan.

### 23.8 replay.py

`tests/replay.py` → `berichten(start="2023-06-01 08:30", dagen=1, interval=10.0, seed=7)` geeft een lijst
`(topic, payload_bytes)` in tijdsvolgorde: dezelfde stappen als `simulator/simulator.py`, maar zonder wachten en
zonder broker. Enkel `test_performance.py` gebruikt het (de docstring van `replay.py` noemt ook de AI-Ops- en
regressietests, maar die importeren het niet). Zelf gebruiken, vanuit `GramIQ_RealData/` en met dezelfde
`sys.path` als de tests:

```python
import sys
sys.path[:0] = ["backend", "ai", "tests"]
import replay
berichten = replay.berichten("2023-06-02 08:30", dagen=1)
# bv. elk bericht door main.verwerk_bericht(topic, payload) sturen
```

### 23.9 belastingstest.py

`tests/belastingstest.py` test een **draaiende** installatie (broker + backend): N weegschalen die elk om de
`--interval` seconden een meting sturen (QoS 1, met de huidige tijd als `timestamp`) en M dashboards die elke
seconde `/api/bakken`, `/api/historiek/01?uren=4` en `/api/bestelling` opvragen.

| Optie | Standaard | Betekenis |
|---|---|---|
| `--url` | `http://127.0.0.1:8000` | adres van de backend |
| `--gebruiker`, `--wachtwoord` | – | dashboardlogin (HTTP Basic) |
| `--broker` | `127.0.0.1` | MQTT-broker |
| `--mqtt-poort` | 1883, of 8883 met `--tls` | |
| `--mqtt-gebruiker`, `--mqtt-wachtwoord` | – | MQTT-login |
| `--tls`, `--ca` | uit, – | MQTT over TLS; `--ca` wordt ook gebruikt voor een `https://`-URL |
| `--weegschalen` | 40 | aantal weegschalen |
| `--eerste-nummer` | 101 | nummer van de eerste weegschaal |
| `--interval` | 10 | seconden tussen twee metingen per weegschaal |
| `--dashboards` | 10 | aantal dashboards |
| `--duur` | 60 | seconden |

**Geslaagd** (exitcode 0) als: p95 van de API < 200 ms, geen HTTP-fouten (enkel 200 en 404 tellen als goed),
geen geweigerde berichten, en minstens 99% van de verstuurde berichten aanvaard (verschil in
`/api/aiops` → `datakwaliteit` voor en na de test).

Let op:

- Alle dashboards komen van één IP-adres: zet `GRAMIQ_RATE_LIMIT=0` op de backend, anders meet je de rate limit.
- De backend registreert de testweegschalen (101 en hoger) als nieuwe weegschalen in de database. Gebruik een
  testinstallatie of een aparte `GRAMIQ_DB`.
- De broker van `python start.py` vraagt een login met wachtwoorden die enkel `start.py` kent. Start voor een
  lokale belastingstest daarom zelf een broker en backend, bijvoorbeeld zo (zo gedraaid op 18 december 2026
  met `--duur 15`: 450 verzoeken, p95 24 ms, 80 berichten verstuurd en aanvaard, *GESLAAGD*):

```bash
cd real_data_prototype/GramIQ_RealData
python mqtt_broker.py --poort 1883 --stil              # terminal 1; zonder MQTT_GEBRUIKERS: anoniem
cd backend                                             # terminal 2
GRAMIQ_RATE_LIMIT=0 GRAMIQ_DB=/tmp/belasting.db python -m uvicorn main:app --port 8000
python tests/belastingstest.py --weegschalen 40 --dashboards 10 --duur 60   # terminal 3, vanuit GramIQ_RealData
```

### 23.10 GitHub Actions

`.github/workflows/tests.yml` (workflow `tests`):

| | |
|---|---|
| Wanneer | bij elke `push`, elke `pull_request`, en elke maandag om 06:00 UTC (`cron: "0 6 * * 1"`, om nieuwe kwetsbaarheden in afhankelijkheden op te sporen). De wekelijkse run draait beide jobs volledig |
| Rechten | `contents: read` |
| Gevolg | faalt één stap, dan is de build rood: niet uitrollen |

**Job `backend`** (`ubuntu-latest`, werkmap `real_data_prototype/GramIQ_RealData`):

| Stap | Commando |
|---|---|
| | `actions/checkout@v4` |
| | `actions/setup-python@v5` met Python `3.12` |
| Pakketten | `pip install -r deploy/requirements-prod.txt pytest httpx pip-audit bandit` |
| Tests (functioneel, security, regressie, AI-Ops, onderhoud) | `python -m pytest` (de 170 tests) |
| Performantietests | `python -m pytest -m performance` (de 9 tests) |
| Kwetsbaarheden in Python-pakketten | `pip-audit -r deploy/requirements-prod.txt` |
| Statische securityscan | `bandit -r backend mqtt_broker.py ops -ll` (enkel bevindingen van ernst *medium* en hoger) |

**Job `frontend`** (`ubuntu-latest`, werkmap `real_data_prototype/GramIQ_RealData/frontend`):

| Stap | Commando |
|---|---|
| | `actions/checkout@v4` |
| | `actions/setup-node@v4` met Node `22` |
| | `npm ci` |
| | `npm audit --audit-level=moderate` (faalt vanaf ernst *moderate*) |
| | `npm run build` |

Goed om te weten:

- CI installeert de vastgepinde versies uit `deploy/requirements-prod.txt`, zonder scikit-learn: de tests
  draaien met de draagbare JSON-modellen, net als in productie. `pytest`, `httpx`, `pip-audit` en `bandit` zijn
  niet vastgepind.
- `pip-audit` controleert enkel `deploy/requirements-prod.txt`, niet `requirements.txt` in de hoofdmap of
  `ai/requirements.txt`. `bandit` scant `backend/`, `mqtt_broker.py` en `ops/`, niet `ai/`, `simulator/` of `tests/`.
- De twee jobs zijn onafhankelijk en draaien naast elkaar. De frontend-build in CI is enkel een controle: CI
  zet niets terug in de repo.

### 23.11 Lokaal alles draaien zoals CI

In een nieuwe virtuele omgeving buiten de repo, best met Python 3.12 zoals CI:

```bash
python -m venv ~/venvs/gramiq-ci
. ~/venvs/gramiq-ci/bin/activate                  # Windows: %USERPROFILE%\venvs\gramiq-ci\Scripts\activate
cd real_data_prototype/GramIQ_RealData
pip install -r deploy/requirements-prod.txt pytest httpx pip-audit bandit
python -m pytest
python -m pytest -m performance
pip-audit -r deploy/requirements-prod.txt
bandit -r backend mqtt_broker.py ops -ll

cd frontend                                       # Node.js 22
npm ci
npm audit --audit-level=moderate
npm run build
```

`npm run build` bouwt `frontend/dist/` opnieuw, en die map staat in git: kijk daarna met `git status` wat er
veranderde. Meer over bouwen en de vingerafdruk die `start.py` bijhoudt staat in [hoofdstuk 19](#19-frontend-het-react-dashboard).

### 23.12 Een test toevoegen

- Een nieuw bestand `tests/test_<onderwerp>.py` wordt vanzelf gevonden (`testpaths = tests`).
- Gebruik de fixtures `main` en `client` voor de echte backend, en `inst` als je een instelling wil veranderen:
  die wordt na de test teruggezet.
- Stuur berichten rechtstreeks naar `main.verwerk_bericht(topic, payload_bytes)`; er draait geen MQTT.
- Gebruik voor schrijfverzoeken `Content-Type: application/json`, anders geeft de middleware 415.
- Een trage test krijgt `@pytest.mark.performance` (of `pytestmark` voor een heel bestand), zodat hij niet in de
  standaardrun zit.

---

## 24. Vorige versie v2

`GramIQ_Project_v2_Met_Dashboard/` is de vorige versie van GramIQ: de eerste volledige keten met dashboard
(simulator → MQTT → backend met AI en SQLite → React-dashboard). De klanten komen er uit een verzonnen
kassabestand met tomaten, appels en bananen, en er is maar één AI-model (*wanneer is de bak leeg?*).
Dit hoofdstuk beschrijft wat er in v2 zit, hoe je het opstart en hoe het verschilt van de huidige versie in
`real_data_prototype/GramIQ_RealData/`.

> **Paden in dit hoofdstuk.** Anders dan in de rest van dit document zijn paden zonder map ervoor hier relatief
> tegenover `GramIQ_Project_v2_Met_Dashboard/`. In de vergelijkingstabellen hoort elk pad bij zijn eigen kolom.

### 24.1 Status: waarom v2 nog in de repo staat

De bestaande documentatie noemt v2 de *vorige versie*: [README.md](../README.md) ("Vorige versie, met
gesimuleerde kassadata") en [13.1 Versies](#131-versies).
Ze zegt niet uitdrukkelijk dat v2 niet meer onderhouden wordt. In de code zie je wel dat alle verdere
ontwikkeling enkel in de huidige versie gebeurt:

| Waar | Wat je ziet |
|---|---|
| `start.py` (hoofdmap) | Start enkel `real_data_prototype/GramIQ_RealData` (`APP`) |
| `.github/workflows/tests.yml` | Test enkel `real_data_prototype/GramIQ_RealData` |
| v2 zelf | Geen tests, geen login, geen bestelmodel, en geen invoercontrole buiten de aanwezigheid van `bak_id` en `gewicht_gram` |

v2 blijft staan als **vergelijkingspunt** waarnaar documentatie en code verwijzen:

- [GramIQ_RealData/README.md](../real_data_prototype/GramIQ_RealData/README.md) en
  [6.6](#66-hoe-de-cijfers-te-lezen) vergelijken de fout van de
  huidige AI met de 15 minuten van v2.
- `real_data_prototype/GramIQ_RealData/ai/vergelijk_sim_echt.py` → `synthetische_klanten_v2()` bootst de
  v2-manier van klanten simuleren na, om te meten of gesimuleerde vraag volstaat om de AI te trainen.
  Het verslag daarvan (`Vergelijking_gesimuleerd_vs_echt.docx`, zie [hoofdstuk 25](#25-presentatiemateriaal)) noemt
  `GramIQ_Project_v2_Met_Dashboard/data/kassa_data_groot.csv` als bron.
- [9.4](#94-problemen-oplossen): zie je tomaten, appels of
  bananen op het dashboard, dan draait v2 in plaats van de huidige versie.

Nieuwe functies en fixes horen in de huidige versie. Gebruik v2 om na te lezen of te vergelijken.

### 24.2 Wat zit erin

#### ai/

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

#### backend/

| Bestand | Inhoud |
|---|---|
| `backend/main.py` | FastAPI-app, MQTT-client in een thread, verwerking van metingen (`verwerk()`), voorspelling (`voorspel()`), status (`bepaal_status()`), herstel na herstart (`herstel_uit_database()`), alle routes |
| `backend/database.py` | SQLite: `SCHEMA` (versie 1), klasse `Database` met schrijfthread, lees- en statistiekfuncties |
| `backend/requirements.txt` | `fastapi`, `uvicorn`, `paho-mqtt==1.6.1`, `influxdb-client`, `numpy`, `pandas`, `scikit-learn`, `joblib` |

#### frontend/

| Bestand | Inhoud |
|---|---|
| `frontend/src/App.jsx` | Het hele dashboard in één bestand: `BakKaart`, de grafiek en de regel over het model |
| `frontend/src/main.jsx`, `frontend/src/index.css`, `frontend/index.html` | Start van de React-app, basisstijl, HTML-pagina |
| `frontend/vite.config.js` | Vite met de React-plugin, ontwikkelserver op poort 3000 |
| `frontend/package.json`, `frontend/package-lock.json` | `react` ^18.2.0, `react-dom` ^18.2.0, `recharts` ^2.12.0, `vite` ^5.2.0, `@vitejs/plugin-react` ^4.2.1 |

#### simulator/

| Bestand | Inhoud |
|---|---|
| `simulator/simulator.py` | Speelt de kassadata af als weegschaalmetingen over MQTT |
| `simulator/requirements.txt` | `paho-mqtt==1.6.1`, `numpy`, `pandas` |

#### data/

| Bestand | Inhoud |
|---|---|
| `data/kassa_data_groot.csv` | 6.434 verzonnen kassatransacties van 19 tot 31 oktober 2026 (12 dagen, zondag 25 oktober ontbreekt), kolommen `timestamp`, `kassa_id`, `bak_id`, `product_naam`, `aantal_verkocht` (1 tot 14 stuks), `geschat_gewicht_gram`. De code gebruikt `timestamp`, `bak_id` en `aantal_verkocht`. Er is geen script in de repo dat dit bestand maakt. |
| `data/test_kassa.csv` | 5.159 testvoorbeelden (features + `label_min`), gemaakt door `ai/genereer_dataset.py` |
| `data/.gitkeep` | Houdt de map in git |

Niet in de repo (zie `.gitignore`): `data/training_synthetisch.csv`, `data/gramiq.db` (+ `-wal`, `-shm`),
`node_modules/`, `__pycache__/`.

#### Hoofdmap van v2

| Bestand | Inhoud |
|---|---|
| `README.md` | Uitleg en opstartstappen van v2 |
| `docker-compose.yml` | Dienst `mqtt` (`eclipse-mosquitto:latest`, poort 1883, met `./mosquitto.conf`) en dienst `influxdb` (`influxdb:2.0`, poort 8086, gebruiker `admin`, org `gramiq`, bucket `weegdata`). De v2-code gebruikt InfluxDB nergens. |
| `mosquitto.conf` | `listener 1883` en `allow_anonymous true`: iedereen mag verbinden zonder login |

### 24.3 Hoe het werkt

#### Weegschaalmodel en simulator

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

#### Backend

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

#### AI 1: wanneer is de bak leeg?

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
met die van de huidige versie (zie [hoofdstuk 25.6](#256-vergelijking-gesimuleerd-vs-echt)).

#### Database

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

#### API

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

#### Dashboard

`frontend/src/App.jsx` vraagt `GET /api/model` één keer op, en `GET /api/bakken` en
`GET /api/historiek/{bak}` elke seconde, rechtstreeks op `http://localhost:8000` (vast in `API`). Je ziet:

- per bak een kaart met status (*In orde*, *Binnenkort bijvullen*, *Nu bijvullen!*, *LEEG*), vulniveau,
  gewicht, geschat aantal stuks, verbruik over 30 min en *leeg om* met marge, of *Nog te weinig data (min. 10 min)*;
- een grafiek van het gefilterde gewicht en de voorspelling van de laatste 4 uur voor de gekozen bak
  (standaard bak 07);
- onderaan de testfout van het model, of een waarschuwing als er geen model geladen is.

### 24.4 Opstarten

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

### 24.5 Vergelijking met de huidige versie

Paden in de kolom *Huidige versie* zijn relatief tegenover `real_data_prototype/GramIQ_RealData/`.
Details van de huidige versie: [hoofdstuk 14](#14-architectuur-in-detail), [hoofdstuk 15](#15-backend), [hoofdstuk 16](#16-rest-api-van-de-backend),
[hoofdstuk 17](#17-database), [hoofdstuk 18](#18-ai-modellen-data-weegschaalsimulatie-features-en-training), [hoofdstuk 19](#19-frontend-het-react-dashboard),
[hoofdstuk 23](#23-tests-en-ci).

#### Overzicht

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

#### Beveiliging

| | v2 | Huidige versie |
|---|---|---|
| Invoercontrole | Enkel: zijn `bak_id` en `gewicht_gram` aanwezig? | `backend/validatie.py` → `valideer()`: grootte, JSON, bak-nummer gelijk aan het topic, gewicht binnen de grenzen, tijdstip |
| Login dashboard en API | Geen | `backend/beveiliging.py`: sessiecookie of HTTP Basic, rate limit, beveiligingsheaders |
| Wijzigingen aan de configuratie | Niet via de API | Beheerderscode in de header `X-GramIQ-Beheer` |
| CORS | `allow_origins=["*"]` | Enkel origins uit `GRAMIQ_CORS_ORIGINS`, enkel `GET` |
| `/docs` | Open | Standaard uit in productiemodus (`GRAMIQ_DOCS`) |
| Databasepad in antwoorden | In `GET /` en `GET /api/database` | Niet: `/api/database` geeft enkel de bestandsnaam |
| Productiemodus | Geen | `GRAMIQ_MODUS=productie` weigert te starten als een instelling onveilig is (`backend/config.py`) |

#### API-routes

| Route | v2 | Huidige versie |
|---|---|---|
| `GET /` | Status als JSON, met databasepad | Het dashboard (`frontend/dist`); zonder `dist` de status zonder databasepad |
| `GET /api/bakken`, `/api/historiek/{bak_id}`, `/api/metingen/{bak_id}`, `/api/producten`, `/api/weegschalen`, `/api/database`, `/api/model` | Ja | Ja, met strengere controle van `bak_id`, `van` en `tot`; `/api/model` geeft ook `bron` |
| `GET /api/sessie`, `POST /api/login`, `POST /api/logout` | Nee | Ja |
| `GET /api/status`, `GET /api/health`, `GET /api/aiops` | Nee | Ja |
| `GET /api/bestelling`, `POST /api/bestelling/{bak_id}` | Nee | Ja |
| `GET /api/wijzigingen`, `PUT /api/weegschalen/{bak_id}`, `POST /api/producten` | Nee | Ja |
| `GET /api/lab/leeg`, `GET /api/lab/producten`, `GET /api/lab/bestelling` | Nee | Ja |

#### Databasetabellen

| Tabel | v2 | Huidige versie |
|---|---|---|
| `producten` | Ja | Ja, plus kolom `kassa_code` |
| `weegschalen`, `metingen`, `voorspellingen`, `schema_info` | Ja | Ja |
| `ai_evaluaties`, `bestel_evaluaties`, `geweigerde_berichten`, `bestellingen`, `wijzigingen` | Nee | Ja |
| Schemaversie | 1 | 3 |
| Index `idx_metingen_weegschaal_tijd` | Aangemaakt | Verwijderd (`UNIQUE (weegschaal_id, tijdstip)` volstaat) |

#### Wat hetzelfde bleef

- Mediaanfilter over 7 metingen, dalingen onder 50 g per minuut als ruis, vensters van 10, 30, 60 en 120 min,
  horizon van 600 min, bijvulling bij een stijging van minstens 1 kg of 10% van de capaciteit (`ai/features.py`).
- De instellingen van het model en de grenzen van de foutmarge in `ai/train_model.py`.
- `voorspel()`, `bepaal_status()` en de statusdrempels in `backend/main.py`.
- MQTT-topic `gramiq/weegschaal/<bak_id>` en de velden van het bericht van de simulator.
- De schrijfthread en de tabellen `producten`, `weegschalen`, `metingen` en `voorspellingen`.

---

## 25. Presentatiemateriaal

Dit hoofdstuk beschrijft de map `presentatie/` en het overige presentatiemateriaal in de repo: de demovideo's,
het script `presentatie/maak_demo_video.py` dat de demovideo maakt, het materiaal van practicum 1, het
verbetervoorstel van fase 2 en het verslag *Gesimuleerde vs echte data*. Per bestand staat erbij welk
script het maakte, als dat in de repo zit.

### 25.1 Overzicht

| Bestand | Wat | Formaat | Gemaakt door |
|---|---|---|---|
| `presentatie/GramIQ_in_productie.mp4` | Demovideo: een werkdag in het pilotfiliaal | 1920×1080, 30 fps, H.264, zonder geluid, 2:22 (142,4 s), 12,1 MB | `presentatie/maak_demo_video.py` |
| `presentatie/GramIQ_in_productie_met_muziek.mp4` | Dezelfde demovideo met muziek | 1920×1080, 30 fps, H.264 + AAC stereo 44,1 kHz, 2:22 (142,4 s), 15,9 MB | Geen script in de repo |
| `presentatie/maak_demo_video.py` | Script dat de demovideo opneemt | Python | – |
| `presentatie/practicum1/GramIQ_causale_grafiek_AS-IS.png` | Causale grafiek zonder GramIQ | PNG, 3840×2008 | Geen script in de repo |
| `presentatie/practicum1/GramIQ_causale_grafiek_TO-BE.png` | Causale grafiek met GramIQ | PNG, 3840×2008 | Geen script in de repo |
| `presentatie/practicum1/GramIQ_uitleg_grafieken.mp4` | Uitlegvideo bij de twee grafieken | 1920×1080, 30 fps, H.264, zonder geluid, 1:59 (119,0 s), 17,0 MB | Geen script in de repo |
| `presentatie/practicum1/Spreektekst_practicum1.md` | Spreektekst bij de grafieken (± 2 minuten) | Markdown | – |
| `GramIQ verbetervoorstel fase 2 (samengevoegd).pptx` (hoofdmap) | Verbetervoorstel fase 2 | PowerPoint, 14 slides, 16:9, met sprekersnotities | – |
| `real_data_prototype/GramIQ_RealData/Vergelijking_gesimuleerd_vs_echt.docx` | Verslag: is gesimuleerde data goed genoeg? | Word | Volgens `docProps/app.xml` geëxporteerd uit Claude Docs |
| `real_data_prototype/GramIQ_RealData/resultaat_ai_vs_simpel.png` | Staafgrafiek AI tegenover de simpele berekening | PNG, 2000×960 (Matplotlib 3.11.2 volgens de metadata) | Geen script in de repo |

Duur en resolutie komen van `ffprobe`. De PNG-maten zijn de echte pixelmaten van de bestanden.

### 25.2 De demovideo

`GramIQ_in_productie.mp4` toont het dashboard van de huidige versie zoals in productie: met aanmelden en een
beheerderscode. Het script speelt een zaterdag uit de testperiode af (`START = "2023-06-03 10:30"`).
Elke stap krijgt een ondertitel met een groen stapnummer.

| Stap | Wat er gebeurt |
|---|---|
| Titelkaart | *GramIQ in productie*, 5,5 s |
| 1 | Aanmelden: eerst een fout wachtwoord, dan het juiste |
| 2 | De live bakken (bak 02, 04 en 01) en de grafiek *Gewicht en voorspelling* |
| 3 | Bestelvoorstel: bak 02 bevestigen zoals voorgesteld, bak 01 aanpassen naar 45 kg met de reden *Feestdag, actie of evenement* |
| 4 | Paneel *Kwaliteit van de AI*, met het blok *Medewerkers beslissen* |
| 5 | Beheer: weegschaal 05 meldt zich, product *Witloof* toevoegen (eerst zonder beheerderscode, dan met), weegschaal 05 aan Witloof koppelen, logboek |
| 6 | Terug naar *Live winkel*: bak 05 staat op het dashboard |
| 7 | Afmelden |
| Slotkaart | *Klaar voor de pilot*, 6,5 s |

### 25.3 maak_demo_video.py

#### Wat het doet

Het script start een eigen opstelling van de huidige versie (broker met login, backend met aanmeldpagina en
beheerderscode, simulator), laat een headless Microsoft Edge het dashboard doorlopen terwijl Playwright het
scherm opneemt, en monteert daarna titelkaart, opname en slotkaart met ffmpeg tot
`presentatie/GramIQ_in_productie.mp4`. De versie met muziek maakt het niet.

#### Vereisten

| Wat | Waarom |
|---|---|
| `.venv` in de hoofdmap, gemaakt door `start.py` (bv. `python start.py --installeer`) | Broker, backend en simulator draaien met die Python (`PY` in het script) |
| Een aparte omgeving met `playwright`, `imageio-ffmpeg` en `paho-mqtt<2` | Het script zelf importeert `playwright.sync_api`, `imageio_ffmpeg` en `paho.mqtt.client` |
| Microsoft Edge | `pw.chromium.launch(channel="msedge", headless=True)` |
| Vrije poorten 8020 en 1895 | `POORT` en `MQTT_POORT` |

ffmpeg hoef je niet apart te installeren: het script gebruikt het programma uit `imageio-ffmpeg`
(`imageio_ffmpeg.get_ffmpeg_exe()`).

#### De video opnieuw maken

Vanuit de hoofdmap van de repo. Windows, zoals in de uitleg bovenaan het script:

```bat
python start.py --installeer
python -m venv opname-venv
opname-venv\Scripts\python -m pip install playwright imageio-ffmpeg "paho-mqtt<2"
opname-venv\Scripts\python presentatie\maak_demo_video.py
```

macOS of Linux (het script kiest zelf `.venv/bin/python`):

```bash
python3 start.py --installeer
python3 -m venv opname-venv
opname-venv/bin/python -m pip install playwright imageio-ffmpeg "paho-mqtt<2"
opname-venv/bin/python presentatie/maak_demo_video.py
```

Het bestaande `presentatie/GramIQ_in_productie.mp4` wordt overschreven (ffmpeg met `-y`). De opname loopt in
echte tijd: de wachttijden in het script bepalen de lengte van de video.

#### Instellingen

Het script heeft geen opdrachtregelopties. Alles staat als constante bovenaan:

| Constante | Waarde | Betekenis |
|---|---|---|
| `POORT`, `MQTT_POORT` | `8020`, `1895` | Eigen poorten, zodat een draaiende demo niet geraakt wordt |
| `GEBRUIKER`, `WACHTWOORD` | `winkel`, `Groenten-2026!` | Login van het dashboard (`GRAMIQ_DASHBOARD_GEBRUIKER`, `GRAMIQ_DASHBOARD_WACHTWOORD`) |
| `BEHEERCODE` | `Beheer-GramIQ-77` | Beheerderscode (`GRAMIQ_BEHEER_WACHTWOORD`) |
| `START` | `2023-06-03 10:30` | Starttijd van de simulator |
| `SNELHEID` | `60` | 1 seconde video = 1 minuut in de winkel |
| `UIT` | `presentatie/GramIQ_in_productie.mp4` | Uitvoerbestand |
| `TITEL`, `SLOT` | `kaart(...)` | Tekst van titel- en slotkaart |

De ondertitels staan in `main()` als aanroepen van `zeg(stap, titel, tekst, wacht)`.

#### Hoe het werkt

1. **Opstelling** (`opstelling()`): maakt een tijdelijke map `gramiq-video-*` en twee willekeurige
   MQTT-wachtwoorden (`secrets.token_urlsafe(12)`). Start met de Python uit `.venv`:
   - `mqtt_broker.py --poort 1895` met `MQTT_GEBRUIKERS="backend:…,simulator:…"`;
   - `uvicorn main:app --host 127.0.0.1 --port 8020` in `backend/`, met een eigen database (`GRAMIQ_DB`) en
     logmap (`GRAMIQ_LOG_MAP`) in de tijdelijke map, login, beheerderscode, `GRAMIQ_DOCS="0"` en de
     MQTT-instellingen;
   - wacht tot `GET /api/status` antwoordt (hoogstens 240 pogingen);
   - `simulator.py --stil --snelheid 60 --start "2023-06-03 10:30" --dagen 1 --broker 127.0.0.1 --poort 1895`
     als gebruiker `simulator`;
   - wacht tot `GET /api/bakken` voor vier bakken een voorspelling heeft (hoogstens 120 s).
   Elk proces schrijft zijn uitvoer naar een logbestand in de tijdelijke map. De API wordt aangesproken met
   HTTP Basic (`api()`).
2. **Kaarten**: titel- en slotkaart zijn HTML (`kaart()`), als PNG vastgelegd in een browsercontext van
   1536×864 met `device_scale_factor=1.25`, dus 1920×1080.
3. **Opname**: een tweede context van 1536×864 met `record_video_dir` en `locale="nl-BE"`. `CURSOR_JS` tekent
   een zichtbare cursor, `ONDERTITEL_JS` de ondertitel. `naar()` beweegt de muis in 28 stappen naar een
   element en klikt, `typ()` typt met 85 ms per teken, `scroll_naar()` scrolt vloeiend.
4. **Nieuwe weegschaal** (`NieuweWeegschaal`, een thread vanaf stap 5): publiceert als gebruiker
   `simulator` elke 0,4 s op `gramiq/weegschaal/05`, met het tijdstip uit `simulatietijd` van `/api/status`
   en een gewicht dat vanaf 6600 g telkens 9 g daalt (minstens 300 g).
5. **Montage**: ffmpeg schaalt alles naar 1920×1080 met 30 fps, knipt het begin van de opname weg (alles vóór
   het aanmeldformulier), zet titelkaart (5,5 s, uitfaden), opname (infaden) en slotkaart (6,5 s, infaden)
   achter elkaar en codeert met `libx264` (`-preset slow`, `-crf 18`, `-movflags +faststart`), zonder geluid.
6. **Opruimen** (`finally`): stopt de processen en verwijdert de tijdelijke map.

#### Invoer en uitvoer

| | |
|---|---|
| Invoer | De code van `real_data_prototype/GramIQ_RealData/` (`mqtt_broker.py`, `backend/`, `simulator/`, het gebouwde dashboard in `frontend/dist`, de modellen in `ai/` en de verkoopdata) |
| Uitvoer | `presentatie/GramIQ_in_productie.mp4` |
| Tijdelijk | Logbestanden, `video.db`, `logs/`, `titel.png`, `slot.png` en de ruwe opname in `gramiq-video-*`; wordt op het einde verwijderd |

De opstelling raakt `data/gramiq.db` en een draaiende demo niet aan (eigen database en eigen poorten).

#### Problemen

| Wat je ziet | Oorzaak |
|---|---|
| Foutmelding meteen bij het starten van de broker | `.venv` ontbreekt: eerst `python start.py --installeer` |
| Playwright kan de browser niet starten | Microsoft Edge staat niet op de computer |
| `Backend start niet; zie …` | De backend antwoordde niet op `/api/status`. De genoemde map wordt in `finally` verwijderd; wil je de logs lezen, zet dan tijdelijk `shutil.rmtree(TMP, ignore_errors=True)` in commentaar |

### 25.4 Practicum 1

#### De causale grafieken

`GramIQ_causale_grafiek_AS-IS.png` en `GramIQ_causale_grafiek_TO-BE.png` tonen één winkeldag (tijdas van
04:00 's nachts tot 04:00 de volgende ochtend) met een swimlane per actor: Klant, Kassa, Groentebak,
GramIQ en Medewerker. Beide grafieken hebben dezelfde actoren, tijdas en posities; alleen de genummerde
punten 1 tot 6 verschillen. De legende onderscheidt oorzaak → gevolg, datastroom, feedbacklus, zwakke of
ontbrekende link, beslissing door een mens, AI-voorspelling, en (AS-IS) pijnpunt of (TO-BE) verandert door GramIQ.
Linksboven staan de verborgen factoren *Z* (weer, feestdag, promotie, vakantie).

| Punt | Zonder GramIQ (AS-IS) | Met GramIQ (TO-BE) |
|---|---|---|
| 1 | Niemand ziet hoeveel er nog in de bak ligt | Weegschaal ziet elke gram die uit de bak gaat |
| 2 | Niemand weet wanneer de bak leeg is | AI 1 voorspelt wanneer de bak leeg is |
| 3 | Bijvullen hangt af van toeval | Bijvullen op melding, niet op toeval |
| 4 | Klant vindt een lege bak: gemiste verkoop | Klant vindt verse groenten |
| 5 | Bestelling op gevoel | AI 2 berekent de bestelling uit kassadata |
| 6 | Geen terugkoppeling, kassadata onbenut | Dagrapport: vandaag leert morgen |

De details in de TO-BE volgen de code: mediaan van 7 metingen, verbruik van het laatste halfuur, marge van
80%, bijvul-lus van 9u tot 22u, de klant rekent 2–15 min na het nemen af, en AI 2 rekent om 04:00 met de
verkopen tot en met gisteren.

#### De uitlegvideo

`GramIQ_uitleg_grafieken.mp4` begint met een titelkaart (*Waar zit GramIQ in het winkelproces?*) en loopt
daarna over de AS-IS en de TO-BE, met ondertitels bij de punten, en eindigt met een vergelijking van beide
grafieken. De video heeft geen geluidsspoor: de spreektekst wordt live gebracht.

#### De spreektekst

[Spreektekst_practicum1.md](../presentatie/practicum1/Spreektekst_practicum1.md) (± 2 minuten) loopt de AS-IS
en de TO-BE punt per punt door, legt de twee lussen uit (de bijvul-lus overdag en de dag-lus van vandaag naar
morgen), en heeft antwoorden op drie verwachte vragen: waarom een marge van 80%, of de weegschaal echt is, en
waarom de levering niet in de grafiek staat.

### 25.5 Verbetervoorstel fase 2

`GramIQ verbetervoorstel fase 2 (samengevoegd).pptx` in de hoofdmap: 14 slides in 16:9, elk met
sprekersnotities. De titels en de inhoud in het kort:

| Slide | Titel | Inhoud |
|---|---|---|
| 1 | GramIQ: eerst veilig, dan slimmer, dan in één echte winkel | Vier weken verbeteren, acht weken pilot, dan beslissen over de uitrol; gevraagd: budget voor fase 2 |
| 2 | De AI werkt al. Nu de invoer nog. | 29% minder fout op de bestelling, 38% minder fout op *wanneer is de bak leeg*, bestelling volstaat op 78% van de dagen; voorwaarde: eerst de beveiliging |
| 3 | Vier problemen ondermijnen het besteladvies | Beveiliging, drukke dagen onderschat, leegstand dubbel geteld, dashboard toont niet of het advies klopte |
| 4 | Het model mist feestdagen, geen training | De drukste testdag (20 januari 2023, vlak voor Chinees Nieuwjaar): 168 kg verwacht, 420 kg verkocht; grafiek van drie testdagen |
| 5 | Gradient Boosting blijft, en wordt bijgestuurd | Vaste regel, Gradient Boosting, Prophet en LSTM vergeleken; bijsturen met feestdagen, promoties en zwaarder wegende drukke dagen |
| 6 | Vijf snelle winsten, twee grote stappen | Tien verbeterpunten in een matrix impact × inspanning |
| 7 | Wat we bouwen en wat we laten | MoSCoW van de verbeterpunten |
| 8 | Laag risico, zolang het om groenten gaat | AI Act (minimaal risico), privacy, werkdruk (61 tegenover 31 bijvulbeurten op de drukste dag) |
| 9 | Vijf dingen die we bewust niet doen | O.a. automatisch bestellen, personeel beoordelen, camera's, data naar externe AI-diensten |
| 10 | Wat nog ontbreekt vóór de livegang | Per onderdeel de toestand *nu* en wat nodig is vóór de livegang |
| 11 | Vier weken verbeteren, acht weken pilot | Planning van week 0 tot week 13, met wie je per fase aanspreekt |
| 12 | Wat we vragen | 27 werkdagen × €650 = €17.550, plus de weegschalen voor één filiaal |
| 13 | Het idee bleef, de oplossing werd scherper | Wat behouden, gewijzigd en nieuw is tegenover fase 1 |
| 14 | Waar AI hielp en waar ik zelf besliste | Gebruik van Claude bij het voorstel en wat zelf gecontroleerd werd |

Slide 3 en 10 beschrijven weegschalen zonder login en zonder invoercontrole. In de huidige code zijn die er
wel (`real_data_prototype/GramIQ_RealData/mqtt_broker.py`, `deploy/mosquitto/`, `backend/validatie.py`).
Feestdagen zitten nog niet in het bestelmodel (`ai/bestelmodel.py` → `BESTEL_FEATURES`).

### 25.6 Vergelijking gesimuleerd vs echt

#### Het verslag

`real_data_prototype/GramIQ_RealData/Vergelijking_gesimuleerd_vs_echt.docx` (*Gesimuleerde vs echte data in
GramIQ*, 30 oktober 2026) beantwoordt de vraag of de gesimuleerde data van v2 goed genoeg is om de AI te
trainen en te beoordelen. Inhoud:

| Deel | Inhoud |
|---|---|
| Samenvatting en context | v2 en de huidige versie naast elkaar: kassadata, periode, producten, training en test |
| Vergelijking van de data | Zeven kenmerken (drukte in het weekend, drukste uren, hoeveelheid per aankoop, grote aankopen, verschil tussen dagen, klanten in golven, seizoenen): enkel het weekendeffect klopt ongeveer |
| Experiment | Dezelfde AI twee keer getraind, op gesimuleerde vraag volgens de v2-methode en op echte verkopen, getest op echte verkopen van jan–jun 2023 |
| Beperkingen, conclusie | Simulatie is nuttig om te bouwen, echte data is nodig om te meten; aanbevelingen |
| Reproduceren | Welk script welke cijfers maakt |

De cijfers van het experiment komen uit `ai/vergelijking_sim_echt.json`, gemaakt door
`ai/vergelijk_sim_echt.py` (beide in `real_data_prototype/GramIQ_RealData/`). Afgerond:

| Getraind op | Test op | Fout, alle momenten | Fout, bak onder 25% |
|---|---|---|---|
| Echte verkopen (`A_echt`) | echte verkopen | 81 min | 50 min |
| Gesimuleerde vraag (`B_gesimuleerd`) | echte verkopen | 121 min | 53 min |
| Gesimuleerde vraag (`B_gesimuleerd`) | gesimuleerde dagen | 67 min | 37 min |
| Simpele berekening | echte verkopen | 123 min | 81 min |

Beide modellen kregen 182.208 trainingsrijen; de test op echte verkopen telt 110.437 rijen.

Het document zelf is niet door een script in de repo gemaakt: volgens `docProps/app.xml` is het geëxporteerd
uit Claude Docs. Het bevat één afbeelding: een staafgrafiek met de vier foutwaarden op echte verkopen en,
als stippellijn, de 37 min op gesimuleerde dagen.

#### resultaat_ai_vs_simpel.png

`real_data_prototype/GramIQ_RealData/resultaat_ai_vs_simpel.png` toont de gemiddelde fout van *wanneer is de
bak leeg?* op echte verkopen van jan–jun 2023, in twee groepen: alle momenten (simpele berekening 123 min,
AI 81 min, 34% minder fout) en een bak onder 25% (81 min tegenover 50 min, 39% minder fout), met als bron
110.437 testmomenten. Die getallen komen overeen met `A_echt` in `ai/vergelijking_sim_echt.json`. Het
afgeleverde model in `ai/model_rapport.json` haalt over alle momenten 80 min. De figuur wordt gebruikt in
[UITLEG_DASHBOARD.md](../real_data_prototype/GramIQ_RealData/UITLEG_DASHBOARD.md).

---

## 26. Overzicht van de documentatie

| Document | Voor wie | Inhoud |
|---|---|---|
| [README.md](../README.md) | Iedereen | Proberen, opstarten, wat je kan testen, problemen |
| **Dit document** | Iedereen | Volledig overzicht van het project (hoofdstuk 1 tot 13) en technische naslag per onderdeel van de code (hoofdstuk 14 tot 25) |
| [GramIQ_RealData/README.md](../real_data_prototype/GramIQ_RealData/README.md) | Ontwikkelaars | Dataset, opstarten per onderdeel, AI en API in detail |
| [UITLEG_DASHBOARD.md](../real_data_prototype/GramIQ_RealData/UITLEG_DASHBOARD.md) | Presentatie, demo | Wat elk onderdeel van het dashboard betekent |
| [docs/README.md](../docs/README.md) | Iedereen | De 3D-demo en het spel |
| [productie/README.md](../productie/README.md) | Opdrachtgever, IT | Stand van zaken POC → MVP, go/no-go-criteria |
| [productie/TECHNISCH.md](../productie/TECHNISCH.md) | Ontwikkelaars, IT | Architectuur, firmware-contract, configuratie, API, installatie |
| [productie/GEBRUIKERSHANDLEIDING.md](../productie/GEBRUIKERSHANDLEIDING.md) | Medewerkers | Het dashboard gebruiken in de winkel |
| [productie/TESTPLAN.md](../productie/TESTPLAN.md) · [ACCEPTATIETEST.md](../productie/ACCEPTATIETEST.md) | Team, opdrachtgever | Teststrategie en acceptatiescenario's |
| [productie/INFRASTRUCTUUR.md](../productie/INFRASTRUCTUUR.md) · [SLA.md](../productie/SLA.md) | IT, opdrachtgever | Hosting, schaal, kosten, beschikbaarheid |
| [productie/BEVEILIGING_PRIVACY_AVG.md](../productie/BEVEILIGING_PRIVACY_AVG.md) · [AI_ACT.md](../productie/AI_ACT.md) | DPO, juridisch | Beveiliging, privacy en AI-regelgeving |
| [productie/SUPPORT_ONDERHOUD.md](../productie/SUPPORT_ONDERHOUD.md) · [AIOPS.md](../productie/AIOPS.md) | Beheerder | RACI, incidenten, onderhoud, bewaking van de AI |

---

## 27. Woordenlijst

| Term | Betekenis |
|---|---|
| **Load cell** | Sensor in een weegschaal die gewicht omzet in een elektrisch signaal |
| **Tarra** | Gewicht van de lege bak, dat van de meting wordt afgetrokken |
| **MQTT** | Licht berichtenprotocol voor sensoren: apparaten publiceren op een *topic*, een *broker* verdeelt de berichten |
| **Broker** | Server die MQTT-berichten ontvangt en doorgeeft (Mosquitto of de mini-broker) |
| **Mediaanfilter** | Neemt de middelste waarde van de laatste metingen; haalt korte pieken weg zonder echte dalingen te vertragen |
| **Feature** | Een kenmerk dat het model als invoer krijgt, bv. het verbruik van het laatste halfuur |
| **Label** | Het juiste antwoord waarop het model getraind wordt |
| **Gradient Boosting** | Machine-learningmethode die veel kleine beslisbomen na elkaar bouwt, elk ter correctie van de vorige |
| **Kwantiel** | Het 80%-kwantiel is de waarde waaronder 80% van de uitkomsten valt |
| **MAE** | *Mean absolute error*: de gemiddelde afwijking tussen voorspelling en werkelijkheid |
| **Baseline** | Eenvoudige regel om de AI mee te vergelijken (bv. gewicht ÷ verbruik) |
| **Kalibratie** | Of de voorspellingen gemiddeld kloppen: als de AI *30–60 min* zegt, is de bak dan ook echt na zo'n 45 min leeg? |
| **Vraagprofiel** | Normale verkoop per minuut, per product en weekdag, berekend uit de trainingsperiode |
| **Drukte** | Verkoop van vandaag gedeeld door wat het vraagprofiel verwachtte (1 = normaal) |
| **AI-Ops** | Het bewaken van de kwaliteit van een AI-model nadat het in gebruik is genomen |
| **POC / MVP** | *Proof of concept* (toont dat het idee werkt) / *minimum viable product* (klaar voor een eerste echte gebruiker) |
| **WAL-modus** | Instelling van SQLite waardoor lezen en schrijven tegelijk kunnen |
