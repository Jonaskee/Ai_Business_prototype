# De 3D-demo en het spel (`docs/`)

Voor wie de 3D-winkelsimulatie in `docs/index.html` wil begrijpen of aanpassen. Je vindt hier de opbouw van het
bestand, de ingebouwde data en waar die vandaan komt, de simulatielus, de drie winkels, het bijvulplan, de
vereenvoudigde voorspelling, het spel en hoe je een dag, een snelheid of een bak toevoegt en publiceert.
Hoe je de demo gebruikt, staat in [docs/README.md](../docs/README.md).

## Bestanden

| Bestand | Inhoud |
|---|---|
| `docs/index.html` | De hele pagina in één bestand: CSS, HTML, de ingebouwde data (`const DATA`) en alle JavaScript |
| `docs/three.min.js` | three.js r128 (MIT), geladen met `<script src="three.min.js">` |
| `docs/README.md` | Uitleg voor gebruikers en hoe je GitHub Pages aanzet |

Er is geen bouwstap, geen backend en geen netwerkverkeer: de pagina werkt ook als lokaal bestand. Er worden
geen webfonts geladen (Google Fonts is verwijderd voor de privacy); de CSS-variabelen `--kop`, `--tekst` en
`--cijfer` vallen terug op systeemlettertypes.

## Opbouw van `index.html`

| Deel | Inhoud |
|---|---|
| `<style>` | Kleuren als CSS-variabelen (`--ok`, `--waarschuwing`, `--kritiek`, `--leeg`, `--signaal`, `--p-broccoli`, …), een donker thema via `prefers-color-scheme: dark` (uit te zetten met `data-theme="light"` op `<html>`, te forceren met `data-theme="dark"`), en de opmaak per sectie |
| HTML | Kop met *🎮 Speel zelf* (`#speel-zelf`); bediening (`#speel`, `#klok`, `#dag`, `#snelheid`, `#wereld`, `#opnieuw`); het spelpaneel `#spel` (verborgen); de winkelvloer (`canvas#winkel3d`, `canvas#winkel` voor 2D, `#labels`); het scherm met `#plan`, `#zonder`, `#jouw` en `#log`; `#kaarten`; `canvas#dagplan`; de scoretabel; `canvas#grafiek`; *Zo werkt het*; *Wat is echt*; `dialog#uitslag` |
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

## De ingebouwde data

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

## De simulatie

### Constanten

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

### Van verkopen naar klanten: `bouwDag(dag, profiel)`

Met `maakRng(20230101 + dag.wd)`, per verkoop:

- de klant staat aan de bak op `max(OPEN + 20…240 s, verkoop − 120…900 s)`; valt dat na `DICHT − 120`, dan
  vervalt de klant;
- de klant neemt `max(1, round(gram / stuk))` stuks, elk `max(stuk × 0,5, normaal(stuk, sd))`, herschaald
  zodat ze samen exact het verkochte gewicht zijn, met 1,5–4 s tussen twee stuks;
- `tKlaar` = laatste stuk + 1 s, `tKassa` = `max(verkoop, tKlaar + 90 s)`.

Per bak komen er `poisson(2.5)` momenten bij waarop iemand leunt: 3–15 s, 800–3000 g extra op de meting.
`bouwDag` geeft `{klanten, stukken, leun, prof, ai}` terug, met `prof = profiel[String(dag.wd)]` en
`ai = dag.ai.map(a => a.verwacht)`.

### Drie winkels: `maakWereld(met, seed)`

`start(dagId, tot)` maakt drie werelden met dezelfde seed `7 + S.ronde * 101` en dezelfde klanten:

| Wereld | Wie vult bij |
|---|---|
| `S.met` (`met = true`) | Met GramIQ: één medewerker volgt de regel *aan de beurt* (zie hieronder) |
| `S.zonder` | Zonder GramIQ: iemand merkt een bak op onder een toevallige drempel van 12–30% en komt na `reactietijd()` |
| `S.jij` (`speler = true`) | In het spel: enkel wanneer jij het vraagt; wordt enkel gesimuleerd als het spel loopt |

Elke bak start op 90–100% van `cap`. `reactietijd()` is lognormaal met mediaan 14 minuten, hoogstens 90 minuten,
zoals in `ai/weegschaal_model.py`.

### Eén stap: `stap(w, t, dag)`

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

### De voorspelling *leeg om*: `voorspel()`

Een vereenvoudigde versie die in de browser draait, niet het getrainde model:

1. de eerste 10 minuten na opening: geen voorspelling (*nog te weinig data*);
2. `drukte` = wat de weegschaal het laatste uur (of sinds opening) zag dalen ÷ wat het profiel verwachtte,
   begrensd op 0,3–8 (1 als het profiel minder dan 30 g verwachtte);
3. minuut per minuut `profiel × drukte` aftrekken van `filt` tot de bak leeg is; is hij dat niet vóór 22u,
   dan is er geen tijdstip (*vandaag niet meer*);
4. de marge: `vroegst` en `laatst` = voorspelde minuten × de factoren van `MARGE` voor die grootteorde.

### Het bijvulplan: `maakPlan(w, t, dag)`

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

### Tijd en lus

`lus(nu)` draait op `requestAnimationFrame`. Per frame schuift de simulatietijd `S.simT` op met
`dt × S.snelheid × 60` seconden, met `dt` de echte tijd sinds het vorige frame (hoogstens 0,1 s). `S.snelheid`
is in minuten per seconde: 1, 3 (standaard) of 10. Daarna volgen stappen van 10 s voor `S.met`, `S.zonder` en,
in het spel, `S.jij`. Om 22u stopt alles; in het spel volgt de uitslag. De 3D-winkel wordt elk frame getekend,
het scherm en de twee grafieken hoogstens om de 160 ms.

Bij het laden start de eerste dag en wordt meteen tot 10u30 gerekend (`start(DATA.dagen[0].id, OPEN + 90 * 60)`).
Een andere dag kiezen start om 10u (in het spel om 9u). *Opnieuw* verhoogt `S.ronde` (nieuwe seed: andere
reactietijden, dezelfde klanten). Met *prefers-reduced-motion* start de simulatie gepauzeerd.

### Wat elk deel toont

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

## Het spel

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
| 🏆 Je hebt de AI verslagen! | rang lager dan de AI |
| 🤝 Gelijkspel met de AI | zelfde rang |
| 😅 Bijna! | evenveel klanten, meer beurten |
| 👍 Beter dan zonder GramIQ | minder klanten dan zonder GramIQ |
| 😬 Zware dag in de winkel | anders |

Blind gespeeld voegt een zin toe. De tabel toont klanten, gemiste kg, minuten met een lege bak en
bijvulbeurten voor jij, AI en zonder, met 🏆 bij de beste waarde. Knoppen: *Nog eens*, *Andere dag* (volgende
dag in de lijst), *Kopieer je score*, *Stoppen*.

**Kopieer je score** zet met `navigator.clipboard.writeText` deze tekst op het klembord: *Ik speelde de
GramIQ-winkel (label): N klanten vonden niet alles, met N bijvulbeurten. De AI: N klanten en N beurten. Kun
jij beter?* gevolgd door de URL zonder `#`. Lukt het niet, dan toont de knop *Kopiëren lukt hier niet*.

## Aanpassen

### Een andere snelheid

Voeg in `#snelheid` een `<input type="radio" name="snelheid" value="30">` met label toe; de listener zet
`S.snelheid = +value`. De standaard staat op twee plaatsen: `snelheid: 3` in `S` en `checked` op `#sn3`.

### Een andere standaarddag

De eerste dag in `DATA.dagen` start bij het laden; zet een andere dag vooraan.

### Een nieuwe dag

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

### Een nieuwe bak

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

## Publiceren via GitHub Pages

GitHub Pages serveert de map `/docs` van de branch `main` (eenmalig aan te zetten in **Settings → Pages →
Deploy from a branch**, zie [docs/README.md](../docs/README.md)). Elke push naar `main` die `docs/index.html`
of `docs/three.min.js` verandert, staat na de volgende Pages-build online. Test eerst lokaal door
`docs/index.html` te openen. `start.py` toont het adres
`https://jonaskee.github.io/Ai_Business_prototype/`.
