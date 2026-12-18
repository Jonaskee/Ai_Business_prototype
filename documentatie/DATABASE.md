# Database

Voor ontwikkelaars en beheerders die de opslag van GramIQ willen begrijpen, inspecteren of onderhouden.
Je vindt hier elke tabel met haar kolommen, hoe het schema ontstaat en bijgewerkt wordt, de schrijfthread,
de pragma's, back-up en bewaartermijn, en een reeks SQL-query's om zelf te kijken. Alles volgt
[`backend/database.py`](../real_data_prototype/GramIQ_RealData/backend/database.py) (klasse `Database`) en
[`ops/onderhoud.py`](../real_data_prototype/GramIQ_RealData/ops/onderhoud.py).

## In het kort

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

## Waar staat het bestand?

`database.standaard_pad()` geeft `GRAMIQ_DB` als die omgevingsvariabele bestaat, anders
`backend/../data/gramiq.db`. `Database()` maakt de map aan als ze nog niet bestaat.

| Situatie | Pad |
|---|---|
| Demo (`python start.py`, uvicorn in `backend/`) | `real_data_prototype/GramIQ_RealData/data/gramiq.db` |
| Docker (`deploy/Dockerfile`) | `GRAMIQ_DB=/var/lib/gramiq/gramiq.db`, in het volume `gramiq-data` |
| Tests (`tests/conftest.py`) | `test.db` in een tijdelijke map `gramiq-test-…`; de echte database blijft onaangeroerd |

Naast het bestand staan in WAL-modus `gramiq.db-wal` en `gramiq.db-shm`. Alle drie staan in `.gitignore`.
`python start.py --schoon` verwijdert ze, zodat je met een lege database begint.

## Schema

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

### `producten`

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

### `weegschalen`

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

### `metingen`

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

### `voorspellingen`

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

### `ai_evaluaties`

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

### `bestel_evaluaties`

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

### `geweigerde_berichten`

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

### `bestellingen`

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

### `wijzigingen`

Logboek van elke beheerwijziging, zonder gebruiker (gedeelde filiaallogin).

| Kolom | Type | Betekenis |
|---|---|---|
| `id` | INTEGER, primaire sleutel, AUTOINCREMENT | |
| `tijdstip` | TEXT NOT NULL, standaard serverklok | |
| `actie` | TEXT NOT NULL | `weegschaal_gewijzigd` of `product_toegevoegd` |
| `details` | TEXT NOT NULL | JSON met de velden, afgekapt op 1000 tekens |

### `schema_info`

`sleutel` (TEXT, primaire sleutel) en `waarde` (TEXT). Enige rij: `versie` = `3`, bij elke start opnieuw gezet.

## Hoe het schema ontstaat en bijgewerkt wordt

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

Daarna is de database de bron: weegschalen en producten veranderen via de API (zie [API.md](API.md#beheer)).

## Verbindingen en pragma's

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
standaard van SQLite. Lees bij voorkeur alleen-lezen, zie [Nuttige query's](#nuttige-sql-querys).

## Schrijven: wachtrij en schrijfthread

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

## Back-up, herstel, bewaartermijn en controle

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

### Wat `opruimen` verwijdert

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

### Integriteit

| Controle | Waar |
|---|---|
| `integriteit_snel()`: `SELECT 1` (kan de database gelezen worden?) | `GET /api/health` |
| `integriteit()`: `PRAGMA integrity_check` | `ops/onderhoud.py controle`, tests |
| `PRAGMA integrity_check` op elke kopie | `backup()` en `herstel` |

## Functies van `Database`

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

## Nuttige SQL-query's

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
beheerroutes van de [API](API.md#beheer).
