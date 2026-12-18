# Deploy en onderhoud

Voor wie GramIQ installeert op een winkel-pc en het daarna onderhoudt (Lidl IT, GramIQ-team). Je vindt hier
elk bestand in `deploy/`, een installatieprocedure stap voor stap, updaten en terugrollen, en
`ops/onderhoud.py` met de aanbevolen planning. Paden zonder map ervoor zijn relatief tegenover
`real_data_prototype/GramIQ_RealData/`.

> **Niet getest:** het Docker-image is nog niet gebouwd en de Compose-opstelling heeft nog niet gedraaid
> (Docker draaide niet in de ontwikkelomgeving, zie [productie/TECHNISCH.md](../productie/TECHNISCH.md)).
> Wel gecontroleerd: `docker compose config` leest `deploy/docker-compose.prod.yml` zonder fouten,
> `maak_certificaten.sh` maakt geldige certificaten, de mini-broker werkt met die certificaten over TLS, en
> alle opdrachten van `ops/onderhoud.py` werken. Zie ook [Bekende problemen](#bekende-problemen).

## Overzicht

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

## Bestanden in `deploy/`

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

### `Dockerfile`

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

### `docker-compose.prod.yml`

Projectnaam `gramiq`. Relatieve paden gelden tegenover de map `deploy/` (de map van het Compose-bestand).

| Dienst | Instellingen |
|---|---|
| `mosquitto` | Poort `8883:8883`. Leest `mosquitto/mosquitto.conf`, `mosquitto/acl`, `mosquitto/wachtwoorden` en de map `certs/` (alles alleen-lezen). Volume `mosquitto-data` op `/mosquitto/data` |
| `backend` | `build: context ..`, `dockerfile: deploy/Dockerfile`. Omgeving: `GRAMIQ_MODUS: productie`, `GRAMIQ_DASHBOARD_GEBRUIKER`, `GRAMIQ_DASHBOARD_WACHTWOORD`, `GRAMIQ_BEHEER_WACHTWOORD`, `GRAMIQ_ALARM_WEBHOOK`, `GRAMIQ_BEWAAR_DAGEN` (uit `.env`), `MQTT_HOST: mosquitto`, `MQTT_POORT: "8883"`, `MQTT_TLS: "1"`, `MQTT_CA: /certs/ca.crt`, `MQTT_GEBRUIKER: backend`, `MQTT_WACHTWOORD: ${MQTT_WACHTWOORD_BACKEND}`. Volumes: `gramiq-data` op `/var/lib/gramiq`, `certs/ca.crt` op `/certs/ca.crt`, `${GRAMIQ_KASSADATA:-./kassadata}` op `/data/kassa` (alleen-lezen). Verder `read_only: true`, `tmpfs: /tmp`, `cap_drop: ALL`, `no-new-privileges:true` |
| `caddy` | Poorten `443:443` en `80:80` (80 enkel om door te sturen naar HTTPS). `Caddyfile` op `/etc/caddy/Caddyfile`, volume `caddy-data` op `/data`. `GRAMIQ_HOST: ${GRAMIQ_HOST:-gramiq.winkel.lan}` |
| `backup` | Image `gramiq-backend:1.0.0`, `user: "10001"`. Wacht in een lus tot 23:00 (klok van de container) en draait dan `python /app/ops/onderhoud.py backup --map /backups --bewaar 14` en `python /app/ops/onderhoud.py opruimen`. Omgeving `GRAMIQ_DB: /var/lib/gramiq/gramiq.db` en `GRAMIQ_BEWAAR_DAGEN`. Volumes: `gramiq-data` en `${GRAMIQ_BACKUP_MAP:-./backups}` op `/backups` |

Enkel de variabelen die in het Compose-bestand staan, komen in de containers. Een andere backendinstelling
(bv. `GRAMIQ_RATE_LIMIT`, [BACKEND.md](BACKEND.md)) moet je onder `environment:` van `backend` toevoegen.
Wat niet gezet is, krijgt de productiestandaard uit `backend/config.py`: `/docs` uit, tijdcontrole aan,
rate limit 1.200 per minuut.

### `Caddyfile`

| Regel | Betekenis |
|---|---|
| `{$GRAMIQ_HOST}` | Het adres van de site, uit de omgeving van de `caddy`-dienst |
| `tls internal` | Caddy maakt een eigen certificaat (winkelnetwerk zonder publieke domeinnaam). Installeer de root-CA van Caddy eenmalig op de tablets en pc's. Met een echte domeinnaam: deze regel weghalen, dan haalt Caddy een Let's Encrypt-certificaat |
| `encode gzip` | Compressie |
| `reverse_proxy backend:8000` | Alles naar de backend |
| `header` | `Strict-Transport-Security "max-age=31536000"` toevoegen, `Server` weghalen |
| `log` | Toegangslog in `/data/access.log` (volume `caddy-data`), per 10 MB een nieuw bestand, 5 bewaard |

### `mosquitto/mosquitto.conf` en `mosquitto/acl`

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

### `maak_certificaten.sh`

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

### `maak_mqtt_gebruikers.sh`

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

### `.env.voorbeeld`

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

### `requirements-prod.txt`

Vastgepind en getest met de testsuite op 2026-12-04: `numpy==2.4.6`, `pandas==3.1.2`, `fastapi==0.165.1`,
`starlette==1.10.0`, `pydantic==2.14.4`, `uvicorn==0.55.0`, `paho-mqtt==1.6.1`. Bijwerken volgens het
bestand: `pip install -U …`, `python -m pytest`, `pip-audit`, en dan de lijst aanpassen. De CI installeert
deze lijst ([TESTS_EN_CI.md](TESTS_EN_CI.md)).

## Installatie op de winkel-pc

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
   ([TESTS_EN_CI.md](TESTS_EN_CI.md)).

`/api/health` geeft 200 als de database leesbaar is en de backend met Mosquitto verbonden is, anders 503.
Weigert de backend te starten, dan staat de reden in `docker compose -f deploy/docker-compose.prod.yml logs backend`
(`Productiemodus geweigerd, de installatie is niet veilig: …`).

Zonder Docker (Windows-dienst met NSSM, Mosquitto voor Windows, Caddy voor Windows): zie
[productie/TECHNISCH.md](../productie/TECHNISCH.md#installatie-in-productie-winkel-pc).

## Updaten

1. Back-up maken in de draaiende back-updienst:
   ```bash
   docker compose -f deploy/docker-compose.prod.yml exec backup python /app/ops/onderhoud.py backup --map /backups --bewaar 14
   ```
2. De nieuwe versie ophalen (`git pull`), met groene CI ([TESTS_EN_CI.md](TESTS_EN_CI.md)).
3. Opnieuw bouwen en starten:
   ```bash
   docker compose -f deploy/docker-compose.prod.yml --env-file deploy/.env up -d --build
   ```
4. `/api/health` en het dashboard nakijken.

De database werkt zichzelf bij bij de start (`backend/database.py` → `Database._migreer()`, schemaversie 3
in de tabel `schema_info`). Een nieuwere Mosquitto- of Caddy-versie: de tag in `docker-compose.prod.yml`
aanpassen (voor Mosquitto ook `IMG` in `maak_mqtt_gebruikers.sh`), dan
`docker compose -f deploy/docker-compose.prod.yml pull mosquitto caddy` en stap 3.

## Terugrollen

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
op dezelfde manier: `ai/model_*.json` komen uit git mee in het image ([AI_MODELLEN.md](AI_MODELLEN.md)).

## `ops/onderhoud.py`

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

### Planning

Volgens [productie/SUPPORT_ONDERHOUD.md](../productie/SUPPORT_ONDERHOUD.md):

| Wanneer | Opdracht | In Docker |
|---|---|---|
| Elke nacht 23:00 | `backup` (14 bewaard) en `opruimen` | De dienst `backup` doet dit zelf |
| Elke maandagochtend | `rapport` (exitcode 1 = actie nodig, zie [productie/AIOPS.md](../productie/AIOPS.md)) | `docker compose -f deploy/docker-compose.prod.yml exec backup python /app/ops/onderhoud.py rapport` |
| Voor monitoring | `controle` (exitcode 1 = probleem) | idem met `controle` |
| Elk kwartaal | Herstel van een back-up testen | zie [Terugrollen](#terugrollen) |

De docstring van `ops/onderhoud.py` noemt `opruimen` wekelijks; de Compose-dienst doet het elke nacht.
Zonder Docker plan je dezelfde opdrachten met cron of de Windows Taakplanner, bv. met cron:

```text
0 23 * * *  cd /pad/naar/GramIQ_RealData && python ops/onderhoud.py backup --map /pad/naar/backups && python ops/onderhoud.py opruimen
0 7  * * 1  cd /pad/naar/GramIQ_RealData && python ops/onderhoud.py rapport
```

Zet `GRAMIQ_DB` als de database niet in `data/gramiq.db` staat.

## Bekende problemen

| Probleem | Gevolg | Waar |
|---|---|---|
| De kassa-export wordt gekoppeld op `/data/kassa`, maar `ai/echte_data.py` zoekt `annex2.csv` in `GRAMIQ_DATA` (`/data`), `/app/data` en `archive (1)` | De backend vindt `annex2.csv` niet: het bestelmodel laadt niet (`/api/status` → `"bestelmodel": false`), `/api/bestelling` geeft `{"beschikbaar": false}`. Mogelijke oplossing (nog niet in de code): `GRAMIQ_DATA: /data/kassa` bij de backend in `docker-compose.prod.yml` | `deploy/docker-compose.prod.yml`, `ai/echte_data.py` → `_pad()` |
| `herstel` met een pad dat niet bestaat | Lege database (zie hierboven) | `ops/onderhoud.py` → `herstel()` |
| `maak_mqtt_gebruikers.sh` vervangt altijd alle wachtwoorden | Een weegschaal toevoegen = alle firmware en `deploy/.env` bijwerken | `deploy/maak_mqtt_gebruikers.sh` |
| `maak_certificaten.sh` zonder `ca.key` maakt een nieuwe CA | Alle weegschalen hebben een nieuwe `ca.crt` nodig | `deploy/maak_certificaten.sh` |
| Container-opstelling nooit gebouwd of gestart | Rechten op `certs/`, `mosquitto/wachtwoorden` en `backups/`, de healthcheck en de nachtelijke back-up zijn niet getest | `deploy/` |
