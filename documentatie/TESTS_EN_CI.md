# Tests en CI

Voor ontwikkelaars die de tests willen draaien, begrijpen of uitbreiden. Dit document beschrijft de testsuite in
`real_data_prototype/GramIQ_RealData/tests/` per bestand, de gedeelde opzet in `conftest.py`, de
regressie-momentopname, de performantie- en belastingstest en de GitHub Actions-workflow. De teststrategie
(wie test wat, wanneer) staat in [productie/TESTPLAN.md](../productie/TESTPLAN.md). Paden zonder map ervoor
zijn relatief tegenover `real_data_prototype/GramIQ_RealData/`.

## Snel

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

## Resultaat van de laatste run (18 december 2026)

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

## pytest.ini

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

## Aantallen per bestand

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

## conftest.py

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
| `--nieuwe-snapshot` | regressie: schrijf een nieuwe momentopname van de AI-uitvoer (zie [hieronder](#regressietest-en-momentopname)) |

Alle tests met `main` of `client` delen dus één backend en één database: metingen die een test verwerkt, blijven
zichtbaar voor de tests erna. Tests die een eigen toestand nodig hebben, maken die zelf: een eigen `Database` in
een tijdelijke map (`test_aiops.py`, `test_onderhoud.py`), een eigen `TestClient` (`test_login.py`,
`test_rate_limit`) of een eigen broker (`test_mqtt_broker.py`).

## Per testbestand

### test_validatie.py (40)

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

### test_beveiliging.py (49)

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

### test_login.py (17)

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

### test_mqtt_broker.py (16)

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

### test_toezicht_beheer.py (31)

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

### test_regressie.py (3)

| Test | Controleert |
|---|---|
| `test_voorspellingen_gelijk_aan_momentopname` | De AI-uitvoer voor vaste scenario's is gelijk aan `tests/regressie_snapshot.json` |
| `test_model_beter_dan_simpele_regel` | De kwaliteitsdrempels uit de testrapporten (zie hieronder) |
| `test_api_contract_dashboard` | Velden die het dashboard gebruikt, in `/api/bakken`, `/api/status`, `/api/bestelling` en `/api/model` |

### test_aiops.py (10)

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

### test_onderhoud.py (4)

Een eigen tijdelijke `Database` met één product.

| Test | Controleert |
|---|---|
| `test_backup_is_consistent_en_volledig` | `Database.backup()`: integriteit ok, alle 500 metingen aanwezig |
| `test_backup_rotatie` | `onderhoud.backup(..., bewaar=3)` laat enkel de 3 nieuwste kopieën staan |
| `test_bewaartermijn` | `Database.opruimen(60)` verwijdert enkel de te oude meting |
| `test_geweigerde_berichten_vullen_de_schijf_niet` | 5.100 geweigerde berichten geven hoogstens 4 rijen; vreemde topics worden `(ander topic)` |

`onderhoud.herstel()`, `controle` en `rapport` hebben geen test, al noemt de docstring van het bestand ook *herstel*.

### test_performance.py (9)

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

## Regressietest en momentopname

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

## replay.py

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

## belastingstest.py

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

## GitHub Actions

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

## Lokaal alles draaien zoals CI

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
veranderde. Meer over bouwen en de vingerafdruk die `start.py` bijhoudt staat in [FRONTEND.md](FRONTEND.md).

## Een test toevoegen

- Een nieuw bestand `tests/test_<onderwerp>.py` wordt vanzelf gevonden (`testpaths = tests`).
- Gebruik de fixtures `main` en `client` voor de echte backend, en `inst` als je een instelling wil veranderen:
  die wordt na de test teruggezet.
- Stuur berichten rechtstreeks naar `main.verwerk_bericht(topic, payload_bytes)`; er draait geen MQTT.
- Gebruik voor schrijfverzoeken `Content-Type: application/json`, anders geeft de middleware 415.
- Een trage test krijgt `@pytest.mark.performance` (of `pytestmark` voor een heel bestand), zodat hij niet in de
  standaardrun zit.
