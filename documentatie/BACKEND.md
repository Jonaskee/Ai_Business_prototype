# Backend

Naslag voor ontwikkelaars die de kern van `backend/` willen begrijpen of aanpassen: wat er gebeurt bij het
opstarten, hoe één meting door de code loopt, het bestelvoorstel en de bevestiging door een medewerker, het
AI-lab, alle instellingen, de beveiliging van de HTTP-kant, de invoercontrole en AI-Ops. Paden zonder map
ervoor zijn relatief tegenover `real_data_prototype/GramIQ_RealData/`. Elke route staat uitgewerkt in
[API.md](API.md), het databaseschema in [DATABASE.md](DATABASE.md), de features en modellen in
[AI_MODELLEN.md](AI_MODELLEN.md).

## Bestanden

| Bestand | Verantwoordelijkheid |
|---|---|
| `backend/main.py` | Opstarten, globale toestand, MQTT-client, verwerking van metingen, voorspellen, bestelvoorstel, AI-lab, alle API-routes, serveert `frontend/dist` |
| `backend/config.py` | Alle instellingen uit omgevingsvariabelen, demo- of productiemodus, *fail closed*, logging |
| `backend/beveiliging.py` | Eén ASGI-middleware: rate limit, CSRF-controle, login (sessiecookie of HTTP Basic), beveiligingsheaders, docs uit; plus de beheerderscode |
| `backend/validatie.py` | Regels voor een geldig weegschaalbericht en de weigerredenen |
| `backend/aiops.py` | Voorspellingen achteraf toetsen, alarmen, webhook |
| `backend/database.py` | SQLite en de schrijfthread, zie [DATABASE.md](DATABASE.md) |
| `ai/features.py` | Ruisfilter en features (`BakHistoriek`), gedeeld met de training, zie [AI_MODELLEN.md](AI_MODELLEN.md) |

## Opstarten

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
    (zie [Dashboard serveren](#dashboard-serveren)).

Bij het afsluiten roept `levensloop()` `db.sluit()` op: de schrijfthread schrijft de wachtrij leeg.

### Threads

| Thread | Gestart door | Wat |
|---|---|---|
| MQTT | `start_mqtt()`, bij het opstarten | `loop_forever()` van paho-mqtt; elk bericht gaat naar `on_message()` |
| AI-Ops | `aiops_lus()`, bij het opstarten | Wacht 60 s, roept `MONITOR.rapport()` op, opnieuw; zo komt een alarm ook als niemand kijkt |
| `db-schrijver` | `Database()` | Bundelt metingen, voorspellingen en evaluaties en schrijft ze weg ([DATABASE.md](DATABASE.md)) |
| bestel-evaluatie | `verwerk()`, bij de eerste meting van een nieuwe dag | `evalueer_bestelling(vorige datum)` |
| webhook | `AiMonitor._meld_overgang()` | POST naar `GRAMIQ_ALARM_WEBHOOK` |

De routes zijn gewone `def`-functies; FastAPI voert ze uit in zijn threadpool. Gedeelde toestand wordt
daarom beschermd met `lock`.

### Globale toestand in `main.py`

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

## MQTT-client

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

## Verwerking van één meting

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

### `verwerk_bericht(topic, payload) -> bool`

Het enige ingangspunt voor MQTT-berichten. Roept `valideer()` op met de grenzen uit `INST`
(`min_gewicht_gram`, `max_gewicht_gram`, `max_bericht_bytes`, `max_toekomst_s`, `max_verleden_s`) en
`nu=datetime.now()` als `INST.tijdcontrole` aan staat, anders `nu=None`. Daarna `verwerk(m)`. Geeft
`True` als het bericht aanvaard werd en gooit **nooit** een fout:

- `OngeldigBericht` → `MONITOR.bericht_geweigerd(e.reden, topic)` en een debuglog;
- elke andere fout → `MONITOR.bericht_geweigerd("interne_fout", topic)` en `log.exception(...)`.

### `verwerk(m: Meting)`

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

### `dashboard_info(bak_id, h, ruw, timestamp)`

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

### `voorspel(f)`

| | Leeg-model geladen en `f["product_code"]` niet `None` | Anders |
|---|---|---|
| Voorspelling | `MODEL["hoofd"].predict(...)`, begrensd tot 0–`MAX_HORIZON_MIN` (600) | `f["baseline_min"]` (gewicht ÷ verbruik) |
| Marge | `pas_marges_toe([m], MODEL["marges"])`: factoren per voorspellingsbereik uit `ai/model_leeg.json` | Geen: `minuten_min = minuten_max = minuten` |
| `methode` | `AI (gradient boosting)` | `baseline (gewicht / verbruik)` |

Daarna wordt alles begrensd tot 0–600, met `minuten_min ≤ minuten ≤ minuten_max`, en afgerond op 0,1.
Een product zonder `ai_code` (toegevoegd via beheer, met een kassacode die het model niet kent) krijgt
dus altijd de simpele regel.

### `bepaal_status(pct, minuten)`

De eerste regel die klopt, wint. `minuten` is `None` als er nog geen voorspelling is.

| Code | Label op het dashboard | Voorwaarde |
|---|---|---|
| `leeg` | LEEG | `pct < 3` |
| `kritiek` | Nu bijvullen! | `minuten <= 15` of `pct < 10` |
| `laag` | Binnenkort bijvullen | `minuten <= 45` of `pct < 25` |
| `ok` | In orde | anders |

### Herstel na een herstart

`herstel_uit_database()` doet voor elke actieve weegschaal met een product:

1. `db.laatste_dag_metingen(bak_id)`: alle metingen van de dag van de laatste meting;
2. een nieuwe `BakHistoriek` en elke meting opnieuw door `voeg_toe()` (met de huidige tarra), zodat
   filter en verbruik kloppen;
3. `dashboard_info()` voor de laatste meting;
4. de laatste voorspelling uit de database, maar enkel als ze van dezelfde minuut is als de laatste
   meting; anders `voorspelling = None` tot de volgende minuut;
5. `status`, en een log `Bak … hersteld uit database (… metingen van …)`.

Wat niet hersteld wordt: de tellers en open voorspellingen van `MONITOR`, `huidige_dag` en de sessies.

## Bestelvoorstel en menselijk toezicht

### `bestelvoorstel(item_code, datum) -> dict | None`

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

### `GET /api/bestelling` → `get_bestelling()`

"Vandaag" is de datum van de meest recente meting over alle bakken (de simulatietijd). Per actieve bak
met een product én een `kassa_code` komt er een voorstel, met `product`, `verkocht_tot_nu_kg` (echte
verkopen van vandaag tot de laatste meting, zonder retours) en `bevestigd` (de bevestiging van vandaag of
`None`). Verder in het antwoord: `datum`, `tijd`, `kwantiel`, `test` (testresultaten uit
`bestel_rapport.json`) en `redenen`. Zonder bestelmodel: `{"beschikbaar": false}`.

### `POST /api/bestelling/{bak_id}` → `bevestig_bestelling()`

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

### `evalueer_bestelling(datum)` en `verkocht_kg(item_code, datum)`

Bij de eerste meting van een nieuwe dag legt `evalueer_bestelling()` voor elke actieve bak met product en
kassacode het voorstel van de vorige dag naast de echte verkoop:
`MONITOR.bestelling_geevalueerd(datum, bak_id, verwacht_kg, veilig_kg, verkocht_kg)`. Fouten worden
gelogd, nooit doorgegeven.

`verkocht_kg()` telt de kg van alle transacties van dat product op die dag uit `echte_data.transacties()`,
zonder retours. In de demo is dat de kassadata van de dataset; in productie is dit het enige koppelpunt met
de kassa-export van de winkel (zie [productie/TECHNISCH.md](../productie/TECHNISCH.md#koppeling-met-de-kassa)).

## Beheer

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

## AI-lab

Zelf waarden invullen en de echte modellen laten rekenen. De parameters staan in [API.md](API.md).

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

## Dashboard serveren

Bestaat `frontend/dist/index.html`, dan wordt `frontend/dist` als laatste gemount op `/`
(`StaticFiles(..., html=True)`), zodat dashboard en API op één adres draaien. Bestaat het niet, dan geeft
`GET /` hetzelfde als `/api/status`. De bestanden van het dashboard laden zonder login: ze bevatten geen
gegevens, die komen pas via de API.

## Configuratie (`config.py`)

### Omgevingsvariabelen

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

`GRAMIQ_BACKUP_MAP` (enkel `ops/onderhoud.py`) staat in [DEPLOY_EN_ONDERHOUD.md](DEPLOY_EN_ONDERHOUD.md);
de variabelen van de mini-broker en de simulator in [OPSTARTEN_EN_SIMULATIE.md](OPSTARTEN_EN_SIMULATIE.md).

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

### Fail closed in productiemodus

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

### Logging

`stel_logging_in()` zet de logger `gramiq` op (de modules loggen via `gramiq.beveiliging` en
`gramiq.aiops`): een console-uitvoer met enkel de boodschap, en een roterend bestand `gramiq.log` in
`GRAMIQ_LOG_MAP` (5.000.000 bytes, 10 reservebestanden, UTF-8, met tijdstip, niveau en naam). Kan de map
niet aangemaakt worden, dan enkel de console.

## Beveiliging van de HTTP-kant (`beveiliging.py`)

### Volgorde per verzoek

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

### Beveiligingsheaders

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

### Login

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

### Beheerderscode

`controleer_beheer()` voor `PUT /api/weegschalen/{bak_id}` en `POST /api/producten`, met de code uit de
header `X-GramIQ-Beheer`. Dit komt bovenop de login (least privilege: de filiaallogin leest en bevestigt
bestellingen, enkel de beheerder wijzigt de configuratie).

| Situatie | Resultaat |
|---|---|
| Geen `GRAMIQ_BEHEER_WACHTWOORD`, demomodus | Toegelaten |
| Geen `GRAMIQ_BEHEER_WACHTWOORD`, productiemodus | 403 `Beheer is uitgeschakeld: stel GRAMIQ_BEHEER_WACHTWOORD in` |
| `BEHEER_MAX_FOUTEN` (10) foute codes in 60 s van dit IP-adres | 429, ook met de juiste code |
| Code ontbreekt of is fout | 403 `Beheerderscode vereist of fout`; de fout wordt geteld en gelogd |

### CSRF en herkomst

De browser stuurt een cookie of Basic-login ook mee vanaf een andere website. Daarom aanvaardt
`_zelfde_herkomst()` een schrijfverzoek enkel als:

- `Sec-Fetch-Site` ontbreekt of `same-origin` of `none` is, **en**
- `Origin` ontbreekt, of (zonder het schema) gelijk is aan `X-Forwarded-Host` of, zonder die header,
  `Host`. `Origin: null` wordt altijd geweigerd.

Samen met *enkel JSON* (een HTML-formulier op een andere site kan geen JSON sturen) en `SameSite=Strict`
op de cookie. Achter een reverse proxy moet uvicorn met `--proxy-headers` draaien, anders deelt iedereen
één IP-adres voor de rate limits.

### CORS

Enkel als `GRAMIQ_CORS_ORIGINS` gezet is: `CORSMiddleware` met die origins, `allow_methods=["GET"]`,
`allow_headers=["Authorization"]` en `allow_credentials=True`. Het dashboard zelf draait op hetzelfde adres
en heeft geen CORS nodig. Let op: de CORS-middleware zit binnen `BeveiligingsMiddleware`, dus met een login
krijgt een CORS-preflight (`OPTIONS`, zonder login) 401.

## Invoercontrole (`validatie.py`)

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

## AI-Ops (`aiops.py`)

`AiMonitor` meet live, met de echte uitkomst, hoe goed de voorspellingen waren. De procesuitleg (wat je
doet bij een alarm, wanneer hertrainen) staat in [productie/AIOPS.md](../productie/AIOPS.md); hier staat
hoe de code het berekent.

### Wat `main.py` doorgeeft

| Methode | Opgeroepen in | Doet |
|---|---|---|
| `bericht_ontvangen(bak_id, gekoppeld)` | `verwerk()` | Telt aanvaarde berichten; enkel voor gekoppelde weegschalen wordt het tijdstip (echte klok) bijgehouden voor *stil gevallen* |
| `bericht_geweigerd(reden, topic)` | `verwerk_bericht()` | Telt per reden en bewaart in `geweigerde_berichten` |
| `voorspelling(...)` | `verwerk()`, één keer per minuut | Drifttellers; bij een bak onder `LAAG_PCT` (25%) die niet al leeg was, komt de voorspelling in een lijst open voorspellingen (hoogstens 2000 per bak) |
| `meting(bak_id, t, pct, laatste_bijvulling_t)` | `verwerk()`, na elke meting | Beslist of de open voorspellingen getoetst, gecensureerd of *zeker gemist* zijn |
| `bestelling_geevalueerd(...)` | `evalueer_bestelling()` | Bewaart `volstond = veilig_kg >= verkocht_kg` in `bestel_evaluaties` |

### "Wanneer is de bak leeg?" toetsen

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

### Rapport en drempels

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
[API.md](API.md).

### Weekrapport

`python ops/onderhoud.py rapport [--dagen 7]` leest dezelfde samenvattingen uit de database (kan terwijl de
backend draait), toont ze naast de testcijfers, en somt de geweigerde berichten per reden op. Exitcode 1
(`ALARM: plan hertrainen`) als er minstens 30 voorspellingen getoetst zijn met een fout boven 1,5 × de
testfout, of minstens 7 dagen met een bestelling die op minder dan 60% van de dagen volstond; anders 0.
Dat is een deel van de regels van `rapport()`: dekking, het minimum aantal leeg-momenten, de simpele regel,
de datakwaliteit en het menselijk toezicht tellen hier niet mee. Meer in
[DEPLOY_EN_ONDERHOUD.md](DEPLOY_EN_ONDERHOUD.md).

## Waar pas je wat aan?

| Je wil… | Plaats |
|---|---|
| de drempels van de status op het dashboard veranderen | `backend/main.py` → `bepaal_status()` |
| bepalen wanneer een reden verplicht is | `backend/main.py` → `afwijking_groot()` (en dezelfde grens in `database.py` → `bestelling_samenvatting()`) |
| een reden toevoegen aan de lijst | `backend/main.py` → `REDENEN` |
| een regel voor weegschaalberichten toevoegen | `backend/validatie.py` → `valideer()`, met een test in `tests/test_validatie.py` |
| een nieuwe instelling toevoegen | `backend/config.py` → `Instellingen` en `laad()`; voor een veiligheidseis ook `problemen()` |
| een route toevoegen | `backend/main.py`, vóór het mounten van het dashboard (dat moet de laatste route blijven) |
| AI-Ops-drempels bijstellen | `backend/aiops.py`: de constanten bovenaan, `_oordeel_leeg()`, `_oordeel_bestel()` en `rapport()` |
