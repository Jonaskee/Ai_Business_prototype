# Frontend: het React-dashboard

Voor wie het dashboard in `real_data_prototype/GramIQ_RealData/frontend/` wil begrijpen of aanpassen. Je vindt
hier de opbouw van de componenten, welke API-routes ze aanroepen en hoe vaak, hoe login, beheerderscode en
fouten werken, en hoe je bouwt, ontwikkelt en een paneel of tabblad toevoegt. Paden zonder map ervoor zijn
relatief tegenover `real_data_prototype/GramIQ_RealData/`.

Wat elk getal betekent voor een gebruiker, staat in
[UITLEG_DASHBOARD.md](../real_data_prototype/GramIQ_RealData/UITLEG_DASHBOARD.md) en
[GEBRUIKERSHANDLEIDING.md](../productie/GEBRUIKERSHANDLEIDING.md). De routes zelf staan in [API.md](API.md).

## Technologie en bestanden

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

## Componentenboom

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

## Het API-adres

`src/App.jsx` → `const API = import.meta.env.VITE_API_URL || ''`. Leeg betekent: hetzelfde adres als het
dashboard. Elke component krijgt dat adres mee als prop `api` en plakt er het pad achter (`${api}/api/...`).

- **Gebouwde versie**: de backend serveert het dashboard zelf, dus `/api/...` gaat naar dezelfde server.
- **`npm run dev`**: de Vite-proxy stuurt alles onder `/api` door naar `http://127.0.0.1:8000`.
- **`VITE_API_URL`** (bv. `VITE_API_URL=http://192.168.0.10:8000 npm run dev`): de browser vraagt die
  backend rechtstreeks, dus cross-origin. Dan moet de backend de herkomst van het dashboard toelaten met
  `GRAMIQ_CORS_ORIGINS`. De CORS-instelling in `backend/main.py` laat enkel `GET` toe: lezen werkt, schrijven
  (bevestigen, beheer, aanmelden) wordt door de preflight geweigerd. De `fetch`-aanroepen sturen ook geen
  cookies mee naar een ander adres, dus dit werkt enkel met een backend zonder login.

## Verversen: alle aanroepen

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

## App en Login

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

### Sessie verlopen (401)

Enkel de status-poll kijkt naar de statuscode: `Dashboard` → `useEffect` met `/api/status` roept bij 401
`onVerlopen()` op, en `App` toont opnieuw de aanmeldpagina. Dat gebeurt na 12 uur of na een herstart van de
backend (sessies staan enkel in het geheugen). Lukt het verzoek helemaal niet, dan wordt `status` `null`.

De andere aanroepen kijken niet naar `r.ok` (behalve `/api/historiek`, AI-lab en `schrijf()`): bij een
foutantwoord komt het JSON-object `{ "detail": ... }` in de state terecht. Zie
[Bekende beperkingen](#bekende-beperkingen).

## Tabbladen

`Dashboard` leest het tabblad uit de hash van de URL (`tabUitHash`): `#lab` → *AI-lab*, `#beheer` → *Beheer*,
al de rest → *Live winkel*. Een `hashchange`-listener volgt de wijzigingen; de tabs zijn gewone links
(`<a href="#lab">`) met `aria-current="page"` op het actieve tabblad. Omdat de hash nooit naar de server gaat,
heeft de backend geen aparte route per tabblad nodig.

`AiLab` en `Beheer` worden pas gemaakt als hun tabblad actief is, en afgebroken als je wegklikt. Hun state
(ook de ingevulde beheerderscode) is dan weg.

## Tabblad Live winkel

### StatusBalk

| `status` | Tekst |
|---|---|
| `undefined` | *Verbinden met de backend …* |
| `null` | rode stip, *Backend niet bereikbaar. Draait start.py nog?* |
| object | groene of rode stip + *MQTT verbonden / niet verbonden* (`mqtt.verbonden`), aantal ontvangen metingen (`mqtt.berichten`), *winkeltijd* uit `simulatietijd` (of *wachten op de simulator …*), *AI-model geladen* of *geen AI-model (baseline)* (`ai_model`), en de knop *Afmelden* |

### BakKaart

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

### Grafiek

Een recharts-`LineChart` met de data van `/api/historiek/{geselecteerd}`: `gewicht` als blauwe `stepAfter`-lijn
op de linkeras (in kg), `voorspelling_min` als oranje stippellijn op de rechteras (in minuten, `connectNulls`).
De x-as is `tijd` (`UU:MM`).

### BestelPaneel en BevestigCel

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
- Is er al een bevestiging, dan toont de cel *✓ N kg*, de reden en *bevestigd UU:MM* (uit `bevestigd_op`,
  de klok van de server), met de knop *Wijzig*.
- De `key` is `${data.datum}-${id}`: op een nieuwe dag begint de cel opnieuw.

### AiKwaliteit

Toont `/api/aiops` (zie `backend/aiops.py` en [../productie/AIOPS.md](../productie/AIOPS.md)): de totale
status in de titel, de lijst `alarmen` in rood, en vier blokken met elk een eigen status.

| Blok | Velden |
|---|---|
| ⏱️ Wanneer leeg? | `leeg_model`: `leeg_momenten`, `mae_model_min`, `mae_baseline_min`, `dekking_marge`, met `referentie_test` tussen haakjes |
| 🚚 Bestelling | `bestelmodel`: `dagen`, `volstond`, `mae_kg`, met `referentie_test.volstond` |
| 📡 Weegschalen | `datakwaliteit`: `ontvangen`, `geweigerd`, `stille_weegschalen` |
| 🧑 Medewerkers beslissen | `menselijk_toezicht`: `bevestigd`, `aangepast_pct`, de eerste sleutel van `redenen` (de code, met `_` vervangen door spaties) |

| Code (`AIOPS_STATUS`) | Kleur | Label |
|---|---|---|
| `ok` | `#27ae60` | In orde |
| `onvoldoende_data` | `#95a5a6` | Nog te weinig gegevens |
| `waarschuwing` | `#f39c12` | Opvolgen |
| `alarm` | `#e74c3c` | Alarm |

Onderaan de pagina staat de regel over het AI-model uit `/api/model`: met `geladen` en het rapport
`Test (jan-jun 2023)` de fout `MAE_model_min` naast `MAE_baseline_min`, anders *Geen AI-model geladen*.

## Tabblad AI-lab

`src/AiLab.jsx` → `AiLab` toont `LeegLab` en `BestelLab`. Beide gebruiken `useVertraagd(url, wacht)`: die
vraagt `url` pas op als de invoer `wacht` ms stilstaat, breekt een oudere vraag af met een `AbortController`,
houdt het vorige resultaat zichtbaar zolang `bezig` waar is (klasse `bezig`, doorzichtiger), en zet bij een
foutantwoord de `detail`-tekst van de backend (of de statustekst) in `fout`.

### LeegLab: wanneer is de bak leeg?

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

Knoppen: *🎲 Verras me* (`verras`: willekeurige bak, 0,4 kg tot 75% van de capaciteit, 9u30–21u in stappen
van 10 min, willekeurige dag, drukte 0,5–2) en vier voorbeelden (`PRESETS`):

| Voorbeeld | Bak | kg | Tijd | Weekdag | Drukte |
|---|---|---|---|---|---|
| 🔥 Zaterdagpiek | 01 | 6 | 17:00 | 5 | 1,4 |
| ☕ Rustige ochtend | 03 | 7 | 09:40 | 1 | 0,7 |
| ⚠️ Bijna leeg | 04 | 1,2 | 18:10 | 4 | 1,2 |
| 🌙 Vlak voor sluiting | 02 | 3 | 21:20 | 6 | 1 |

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

### BestelLab: hoeveel bestellen?

- Bij het openen: `/api/lab/producten`. Lukt dat niet, dan geldt `{ beschikbaar: false, producten: [] }`;
  zonder bestelmodel toont de kaart *Het bestelmodel is niet geladen in de backend.*
- State `product` (standaard `102900005116714`, broccoli) en `datum` (standaard `'2023-06-01'`).
- De keuzelijst heeft twee groepen: *De vier bakken* (producten met `bak`) en *Andere producten van de winkel*.
- ◀ en ▶ verschuiven een dag binnen `van` – `tot`. *🎲 Willekeurige dag* kiest tussen `van` en `tot`,
  *🧪 Dag uit de testperiode* tussen `test_vanaf` en `tot`.
- Uitvoer: een badge (*Trainingsperiode* of *Testperiode*, uit `gezien_tijdens_training`), vier tegels
  (`verwacht_kg`, `veilig_kg`, `bestel_kg` met `verlies_pct`, `kost` met `inkoopprijs_per_kg`), wat er echt
  verkocht werd (`echt_kg`, `aangeboden`, `volstond`, `fout_kg`, `vorige_week_kg`, `fout_vorige_week_kg`), een
  grafiek van `reeks` (staven `echt_kg`, de laatste dag donker; lijnen `verwacht_kg` en `bestel_kg`) en de
  testcijfers.

## Tabblad Beheer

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

## Schrijven: `schrijf()`

`src/schrijf.js` → `schrijf(api, methode, pad, body, beheerCode)` is de enige plek die POST of PUT doet:

- altijd `Content-Type: application/json` en `JSON.stringify(body)`; de backend weigert iets anders (415) en
  controleert dat het verzoek van het dashboard zelf komt (`Origin`/`Sec-Fetch-Site`, anders 403);
- `X-GramIQ-Beheer` enkel als `beheerCode` gegeven is;
- de sessiecookie stuurt de browser zelf mee (zelfde adres);
- is het antwoord niet `ok`, dan gooit `schrijf()` een `Error` met de tekst van de backend. Is `detail` een
  lijst (422 van de backend: `{ veld, fout }`), dan wordt dat `veld: fout`, met `body.` vooraan weggelaten en
  `·` tussen meerdere fouten. Zonder `detail`: `Fout <status>`.

## Opmaak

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

## Hoe de backend het dashboard serveert

`backend/main.py` zet `DASHBOARD_MAP` op `frontend/dist`. Bestaat `frontend/dist/index.html`, dan koppelt hij
als allerlaatste route `StaticFiles(directory=DASHBOARD_MAP, html=True)` op `/`; de API-routes gaan dus voor.
Bestaat dat bestand niet, dan geeft `GET /` het statusobject van `/api/status`. Het dashboard zelf (HTML, JS,
CSS) laadt zonder login; enkel `/api/...` vraagt een login als die ingesteld is.

## Bouwen en `dist/.bron-sha256`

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
`npm audit --audit-level=moderate` en `npm run build` (zie [TESTS_EN_CI.md](TESTS_EN_CI.md)).

## Ontwikkelen met hot reload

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

## Een paneel of tabblad toevoegen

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

## Bekende beperkingen

- Enkel `/api/status` reageert op 401. De polls van `/api/bakken`, `/api/bestelling`, `/api/aiops` en
  `/api/model`, en `Beheer` → `laad`, kijken niet naar de statuscode en zetten bij een foutantwoord
  `{ "detail": ... }` in de state. Komt de 401 van `/api/bakken` vóór die van `/api/status` binnen (na een
  herstart van de backend of na 12 uur), dan wordt `"detail"` als bak getoond en struikelt `BakKaart` op
  `info.pct_vol.toFixed`; er is geen error boundary, dus de pagina wordt leeg tot je herlaadt. Hetzelfde
  geldt voor `Beheer` (`weegschalen.map`) en voor een 429 van de rate limit.
- Schrijven via de Vite-proxy geeft 403 (zie [Ontwikkelen met hot reload](#ontwikkelen-met-hot-reload)).
- De uitleg in *Beheer* zegt dat de code verdwijnt bij herladen; ze verdwijnt ook als je naar een ander
  tabblad gaat.
- De vier bakken van het AI-lab (`BAKKEN` in `AiLab.jsx`) staan los van de database: een nieuw product uit
  *Beheer* verschijnt daar niet.
