# REST-API van de backend

Voor ontwikkelaars die het dashboard, een script of monitoring op de backend aansluiten. Je vindt hier
elke route van `backend/main.py` met parameters, antwoord en foutcodes, plus de algemene regels uit
`backend/beveiliging.py` en `backend/config.py` (login, CSRF, rate limit, `/docs`). De voorbeeldantwoorden
zijn echt opgehaald met een afgespeelde verkoopdag (2–3 juni 2023) en waar nodig ingekort met `…`.

Code: [`backend/main.py`](../real_data_prototype/GramIQ_RealData/backend/main.py) ·
[`backend/beveiliging.py`](../real_data_prototype/GramIQ_RealData/backend/beveiliging.py) ·
[`backend/config.py`](../real_data_prototype/GramIQ_RealData/backend/config.py).
De database achter de routes staat in [DATABASE.md](DATABASE.md).

## Overzicht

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

## Algemene regels

### Volgorde van de controles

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
| 8 | Beheerderscode (enkel `PUT /api/weegschalen/{bak_id}` en `POST /api/producten`) | `403` of `429`, zie [Beheer](#beheer) |
| 9 | Validatie van pad, query en body | `422` met een lijst fouten |
| 10 | Controles in de route zelf | `404`, `409`, `422` of `503` met een tekst |

### Login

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

### Schrijfverzoeken: herkomst, JSON en grootte (CSRF)

Een schrijfverzoek wordt enkel aanvaard als het van het dashboard zelf komt (`_zelfde_herkomst()`):

- `Sec-Fetch-Site`, als die header er is, moet `same-origin` of `none` zijn;
- `Origin`, als die header er is, mag niet `null` zijn en moet (zonder `http://` of `https://`) gelijk zijn
  aan `X-Forwarded-Host` of anders `Host`.

`curl` stuurt geen van beide headers mee en wordt dus aanvaard. Verder: `Content-Type` moet
`application/json` zijn (een `; charset=…` erachter mag) en de body hoogstens 8192 bytes. Dat geldt ook voor
`/api/login` en `/api/logout`.

### Rate limit

Per IP-adres, schuivend venster van 60 seconden, standaard 1200 verzoeken per minuut
(`GRAMIQ_RATE_LIMIT`, `0` = uit). Alles telt mee (ook het dashboard zelf, ook verzoeken die daarna geweigerd
worden), behalve `/api/health` en de docs-paden als de docs uit staan. Achter een reverse proxy moet uvicorn met `--proxy-headers` draaien, anders
deelt iedereen het IP-adres van de proxy (de Dockerfile doet dat).

Daarnaast zijn er twee aparte remmen tegen raden, ook per IP en per minuut:

| Rem | Na | Antwoord |
|---|---|---|
| Foute aanmeldingen op `POST /api/login` | 10 fouten | `429 {"detail":"Te veel foute pogingen, probeer over een minuut opnieuw"}`, ook met het juiste wachtwoord |
| Foute beheerderscodes | 10 fouten | `429 {"detail":"Te veel foute beheerderscodes, probeer over een minuut opnieuw"}`, ook met de juiste code |

### Beveiligingsheaders

Op elk antwoord: `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`,
`Permissions-Policy: camera=(), microphone=(), geolocation=()`, `Cross-Origin-Opener-Policy: same-origin` en een
`Content-Security-Policy` zonder externe bronnen. Op de docs-paden geldt een ruimere CSP die
`https://cdn.jsdelivr.net` toelaat (Swagger UI). Onder `/api/` komt er `Cache-Control: no-store` bij.

### CORS

Standaard uit: het dashboard draait op hetzelfde adres. Met `GRAMIQ_CORS_ORIGINS` (komma-lijst, nooit `*`)
komt er een `CORSMiddleware` bij die enkel `GET` en de header `Authorization` toelaat. Die middleware wordt
enkel bij het opstarten toegevoegd.

### `/docs`

`GRAMIQ_DOCS`: standaard aan in demomodus, uit in productie (en in productie weigert de backend te starten
als ze aan staan). Staan ze aan en is er een login, dan vragen ook `/docs`, `/redoc` en `/openapi.json` een
login. Demo: <http://127.0.0.1:8000/docs>.

### Foutformaat

| Bron | Vorm |
|---|---|
| Middleware en `HTTPException` in de routes | `{"detail": "tekst"}` |
| Validatie van pad, query of body (`ongeldige_invoer()`) | `{"detail": [{"veld": "body.besteld_kg", "fout": "Input should be greater than or equal to 0"}]}` |

De validatiefout stuurt de ingestuurde waarde bewust niet terug (FastAPI doet dat standaard wel). `veld`
begint met `path.`, `query.` of `body.`. Let op: `POST /api/bestelling/{bak_id}` kan ook een `422` met een
tekst geven (reden ontbreekt), zie verder.

## Gezondheid en status

### `GET /api/health`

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

### `GET /api/status`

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

## Login

### `GET /api/sessie`

Zonder login bereikbaar. `{"login_vereist": true, "aangemeld": false}`. Zonder ingestelde login altijd
`{"login_vereist": false, "aangemeld": true}`.

### `POST /api/login`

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

### `POST /api/logout`

Geen body nodig, wel `Content-Type: application/json`. Maakt de sessie meteen ongeldig op de server en
wist de cookie. Antwoord: `{"aangemeld": false}`.

## Bakken en historiek

`bak_id` in het pad: 1 tot 3 cijfers (`^\d{1,3}$`), anders `422`. Deze routes vullen aan tot twee cijfers,
dus `1` en `01` zijn dezelfde bak.

### `GET /api/bakken`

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

### `GET /api/historiek/{bak_id}`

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

### `GET /api/metingen/{bak_id}`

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

## Bestelling

### `GET /api/bestelling`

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

### `POST /api/bestelling/{bak_id}`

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

## AI-lab

Zelf waarden invullen en de echte modellen laten rekenen (tabblad 🧪 van het dashboard). Deze routes lezen
of schrijven niets in de database.

### `GET /api/lab/leeg`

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

### `GET /api/lab/producten`

Producten waarvoor het bestelmodel kan voorspellen, de vier bakken eerst, daarna op aantal verkoopdagen.

```json
{"beschikbaar": true,
 "producten": [{"item_code": 102900005116714, "naam": "Broccoli", "naam_dataset": "Broccoli", "categorie": "Kool",
                "verlies_pct": 9.26, "verkoopdagen": 1076, "bak": "01"}, …],
 "van": "2020-07-29", "tot": "2023-06-30", "test_vanaf": "2023-01-01"}
```

Er zijn 57 producten. Zonder bestelmodel: `{"beschikbaar": false, "producten": []}`.

### `GET /api/lab/bestelling`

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

## AI-Ops

### `GET /api/aiops`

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

## Beheer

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

### `GET /api/weegschalen`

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

### `PUT /api/weegschalen/{bak_id}`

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

### `GET /api/producten`

```json
[{"id": 1, "naam": "Broccoli", "stuk_gewicht_gram": 400.0, "stuk_sd_gram": 60.0, "capaciteit_gram": 15000.0,
  "per_tros": 0, "ai_code": 0, "kassa_code": 102900005116714}, …]
```

### `POST /api/producten`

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

### `GET /api/wijzigingen`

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

## Info

### `GET /api/model`

`{"geladen": true, "bron": "model_leeg.json (draagbaar)", "rapport": {…}}`. `rapport` is de inhoud van
`ai/model_rapport.json` (sleutels `features`, `marges`, `Validatie (jul-dec 2022)`, `Test (jan-jun 2023)`,
`Test per bak`), of `null` als het model niet geladen is.

### `GET /api/database`

```json
{"bestand": "gramiq.db", "grootte_mb": 8.35,
 "aantallen": {"producten": 4, "weegschalen": 4, "metingen": 33494, "voorspellingen": 5560},
 "eerste_meting": "2023-06-02 08:30:01", "laatste_meting": "2023-06-03 17:29:57", "wachtrij": 0}
```

`grootte_mb` = databasebestand + WAL-bestand. `wachtrij` = rijen die nog niet weggeschreven zijn. Enkel de
bestandsnaam, nooit het pad (dat kan een gebruikersnaam bevatten).

### `GET /` en het dashboard

Bestaat `frontend/dist/index.html`, dan serveert de backend het gebouwde dashboard op `/` (zonder login: het
bevat geen gegevens). Bestaat het niet, dan geeft `GET /` hetzelfde antwoord als `/api/status`, ook zonder login.

## Bekende beperkingen

Gevonden bij het schrijven van deze documentatie (stand van de code op deze branch):

| Wat | Gevolg |
|---|---|
| `PUT /api/weegschalen/{bak_id}` met `{"tarra_gram": null}` of `{"actief": null}` | `500 Internal Server Error` in plaats van een `422` |
| `POST /api/producten` met een naam van enkel spaties | wordt aanvaard (`201`) en bewaard als lege naam |
| `GRAMIQ_CORS_ORIGINS` samen met een login | de CORS-preflight (`OPTIONS`) krijgt `401 Login vereist`, dus een andere website kan de API toch niet met Basic aanspreken |

## Voorbeelden met `curl`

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
