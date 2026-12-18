# AI-modellen: data, weegschaalsimulatie, features en training

Naslag op codeniveau voor wie de AI van GramIQ wil begrijpen, aanpassen of opnieuw trainen. Je vindt hier
alles uit `ai/` en `data/`: hoe de Kaggle-data ingelezen wordt, hoe een aankoop een weegschaalsignaal wordt,
elke feature van beide modellen, de training, de rapporten, het draagbare JSON-formaat en hoe de backend
de modellen gebruikt. Het waarom en de cijfers voor een breed publiek staan in
[GramIQ_Projectdocumentatie.md](GramIQ_Projectdocumentatie.md#6-ai-1-wanneer-is-de-bak-leeg) (hoofdstuk 6 tot 8).

Alle paden zijn relatief tegenover `real_data_prototype/GramIQ_RealData/`, tenzij anders vermeld.

## Overzicht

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

## Periodes: train, validatie, test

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

## 1. Echte data inlezen: `ai/echte_data.py`

### Bestanden en kolommen

Kaggle-dataset *Supermarket Sales Data*: groenten van één supermarkt, 1 juli 2020 – 30 juni 2023.

| Bestand | Originele kolommen | Hernoemd naar | Inhoud |
|---|---|---|---|
| `annex1.csv` | `Item Code`, `Item Name`, `Category Code`, `Category Name` | `item_code`, `naam`, –, `categorie` | 251 producten in 6 categorieën |
| `annex2.csv` | `Date`, `Time`, `Item Code`, `Quantity Sold (kilo)`, `Unit Selling Price (RMB/kg)`, `Sale or Return`, `Discount (Yes/No)` | `ts` (uit `Date` + `Time`), `item_code`, `kg`, `prijs`, `soort` → `is_retour`, `korting` | 878.503 transacties, waarvan 461 retours |
| `annex3.csv` | `Date`, `Item Code`, `Wholesale Price (RMB/kg)` | `datum`, `item_code`, `inkoopprijs` | groothandelsprijs per product per dag |
| `annex4.csv` | `Item Code`, `Item Name`, `Loss Rate (%)` | `item_code`, –, `verlies_pct` | verlies (bederf) per product; gelezen met `encoding="utf-8-sig"` |

### Waar de CSV's gezocht worden

`DATA_MAPPEN` wordt bij het importeren opgebouwd; `_pad(naam)` neemt de eerste map waarin het bestand bestaat:

1. de map in de omgevingsvariabele `GRAMIQ_DATA` (optioneel);
2. `data/` van het prototype;
3. `real_data_prototype/archive (1)/` (in de code: `ai/../../archive (1)`).

In de repo staan `annex1.csv`, `annex3.csv` en `annex4.csv` in `data/`; `annex2.csv` (52 MB) staat enkel in
`real_data_prototype/archive (1)/` en wordt daar gevonden. Zet `GRAMIQ_DATA` vóór het importeren, want de
lijst wordt maar één keer berekend. Ontbreekt een bestand overal, dan volgt een `FileNotFoundError` met
alle doorzochte mappen en de Kaggle-link.

### Functies

| Functie | Cache | Geeft terug |
|---|---|---|
| `transacties()` | `lru_cache(maxsize=1)` | Alle rijen van annex2: `ts`, `item_code`, `kg`, `prijs`, `korting` (bool, `Yes`), `is_retour` (bool, `return`), gesorteerd op `ts`. `ts` = `Date + " " + Time` met `format="ISO8601"` (tot op de milliseconde) |
| `verkopen_per_bak(producten, van=None, tot=None)` | nee (gebruikt wel de cache van `transacties()`) | `ts`, `bak_id`, `gram` (= `kg × 1000`) voor de producten van de bakken. **Retours tellen niet mee**: die gaan terug naar de kassa, niet in de bak. `van` inclusief, `tot` exclusief |
| `productinfo()` | ja | `item_code`, `naam`, `categorie`, `verlies_pct` (annex1 links samengevoegd met annex4) |
| `groothandelsprijzen()` | ja | `datum`, `item_code`, `inkoopprijs`: gemiddelde per (datum, product) |
| `dagverkopen()` | ja | Per product per dag: `kg` = netto verkocht (verkoop − retour), `transacties` = aantal rijen (ook retours), `korting_aandeel` = kg met korting ÷ netto kg (0 als netto ≤ 0, begrensd op 0–1), `verkoopprijs` = omzet van de verkopen ÷ netto kg (0 als netto ≤ 0) |

De cache geldt per proces: een gewijzigde CSV wordt pas gelezen na een herstart.

## 2. Weegschaalmodel: `ai/weegschaal_model.py`

Een echte weegschaal ziet geen kassabon maar een gewicht dat stuk per stuk daalt, met ruis en pieken. Dit
model maakt van elke echte aankoop zo'n signaal. Het wordt gebruikt door `simulator/simulator.py`,
`ai/genereer_dataset.py`, `ai/vergelijk_sim_echt.py` en `tests/replay.py`; de backend gebruikt er
`PRODUCTEN`, `PRODUCT_CODE`, `OPENING_UUR`, `SLUITING_UUR` en `_ts` uit.

### `PRODUCTEN`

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

### Constanten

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

### Van aankoop naar klant: `kassa_naar_klanten()`

Per echte verkoop één `Klant(tijd, aantal, gram)`:

- `tijd` = kassatijd − uniform(2, 15) minuten; valt dat vóór 9 uur, dan 9:00 + uniform(0, 120) s;
- `aantal` = `max(1, round(gram / stuk_gewicht))`;
- `gram` = exact het gekochte gewicht.

### Fysieke gebeurtenissen: `simuleer_bak()`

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

### Van echt gewicht naar meting: `meet()` en `meet_tijdstippen()`

`meet(sim, t, rng, uitval_kans=0.01)` geeft `(tijdstippen, metingen)`:

1. echt gewicht op elk tijdstip;
2. plus de transiënten: `grijp` × uniform(0, 1), `leun` × uniform(0.8, 1.1), `krat` × uniform(0.3, 1.0) per meting;
3. plus drift `4.0 × sin(2π × fractie van de dag)` en ruis normaal(0, 1.5);
4. afgerond op 1 g, met een minimum van −3 g (een lege bak kan net onder 0 zakken);
5. elke meting valt weg met kans `uitval_kans` (wifi).

`meet_tijdstippen(start, eind, interval_s, van_uur=8.0, tot_uur=22.5)` geeft elke `interval_s` seconden een
tijdstip, per dag van 8:00 tot 22:30. Training en simulator gebruiken een interval van 10 s.

## 3. Trainingsdata maken: `ai/genereer_dataset.py`

```bash
cd ai
python genereer_dataset.py                 # standaard: --seed 42 --bakken 01,02,03,04
python genereer_dataset.py --bakken 01,03  # enkel enkele bakken
```

Alle bakken gebruiken na elkaar dezelfde toevalsgenerator: met een andere `--bakken`-lijst krijgt een bak
andere toevalsgetallen.

### Werkwijze

1. Alle verkopen van de vier producten (`verkopen_per_bak(PRODUCTEN)`), van de dag van de eerste tot de dag
   na de laatste verkoop.
2. Vraagprofiel uit de trainingsperiode → `data/vraagprofiel.json` (zie hieronder).
3. Per bak: `kassa_naar_klanten` → `simuleer_bak` (tot één dag na het einde) → `maak_samples`.
4. Alles samen in `data/samples_echt.csv.gz`.

### Samples en label: `maak_samples()`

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

### Uitvoer

`data/samples_echt.csv.gz`, één rij per sample, kolommen in deze volgorde: de 20 features, `label_min`,
`echt_gewicht`, `tijd`, `bak_id` en `periode` (`train`, `val` of `test`, volgens de datum). pandas leest
`bak_id` terug als getal (`1` in plaats van `01`); daarom doen de scripts `astype(str).str.zfill(2)`.

### Vraagprofiel: `bouw_vraagprofiel()` → `data/vraagprofiel.json`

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

## 4. Features van AI 1: `ai/features.py`

### Eén code voor training en backend

`genereer_dataset.py` en de backend (`backend/main.py` → `verwerk()`) roepen dezelfde
`BakHistoriek.voeg_toe()` en `features()` op. Zo ziet het model live exact wat het tijdens het trainen zag.

| | Training (`maak_samples`) | Live (`backend/main.py` → `nieuwe_historiek()`) |
|---|---|---|
| `product` | `PRODUCTEN[bak]` | product uit de database (`product_van()`) |
| `product_code` | `PRODUCT_CODE[bak]` | `ai_code` van het product (`NULL` voor niet-getrainde producten) |
| `profiel` | profiel van de bak | profiel dat hoort bij de `ai_code`, dus het volgt het product mee na omkoppelen |
| gewicht | gesimuleerde meting | meting − `tarra_gram` |

### Constanten

| Constante | Waarde | Betekenis |
|---|---|---|
| `MEDIAAN_VENSTER` | 7 | aantal ruwe metingen in de mediaanfilter |
| `MIN_AFNAME_GRAM` | 50 | kleinere daling per minuut = ruis of drift |
| `MAX_HORIZON_MIN` | 600 | voorspellingen en labels worden hierop afgekapt |
| `VENSTERS` | `(10, 30, 60, 120)` | vensters in minuten voor het verbruik |
| `OPEN_MIN_PER_DAG` | `(SLUITING_UUR - OPENING_UUR) * 60` = 780 | open minuten per dag |

### Ruisfilter en verbruik: `BakHistoriek.voeg_toe()`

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

### De 20 features (`FEATURE_NAMEN`)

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

### Open minuten

| Functie | Doel |
|---|---|
| `_open_minuten_op_dag(d)` | open minuten verstreken op dag `d` tot tijdstip `d` (0–780) |
| `open_minuten_tussen(a, b)` | open minuten tussen twee tijdstippen in seconden; gebruikt voor het label |
| `tel_open_minuten_op(t, minuten)` | tijdstip `t` + zoveel open minuten; de backend maakt er *leeg om* van |

Voorbeeld: van 21:30 tot 10:00 de volgende dag zijn 90 open minuten (30 vandaag, 60 morgen).

### Foutmarge: `pas_marges_toe(pred, marges)`

Voor een voorspelling `p` in bereik `i` van `marges["grenzen"]` met factoren `(f_laag, f_hoog)`:

```text
ondergrens = max(0, (p + 1) × f_laag − 1), en nooit boven p
bovengrens = (p + 1) × f_hoog − 1,         en nooit onder p
```

De factoren worden geleerd in `train_model.py` (zie hieronder).

## 5. AI 1: wanneer is de bak leeg? (`ai/train_model.py`)

### Model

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

### Verloop van `main()`

1. `data/samples_echt.csv.gz` inlezen en splitsen op `periode`.
2. `hoofd` trainen op train.
3. Foutmarge leren op de validatie (`leer_marges`).
4. Validatie en test evalueren (`evalueer`), plus de dekking van de marge; daarna de test per bak.
5. Finaal model trainen op train + validatie.
6. Opslaan: `ai/model_leeg.joblib` (`joblib.dump(..., compress=3)`, pakket
   `{"features", "hoofd", "marges", "max_horizon_min"}`), `ai/model_rapport.json` en via `schrijf_json`
   `ai/model_leeg.json`.

### Foutmarge: `leer_marges()`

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

### `ai/model_rapport.json`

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

## 6. AI 2: hoeveel bestellen? (`ai/bestelmodel.py`)

### Vraag en producten

De groothandel levert 's ochtends vroeg. Op dat moment zijn de verkopen tot en met gisteren en de inkoopprijs
van vandaag bekend. Het model voorspelt de netto verkochte kg van vandaag, per product.

- Producten: alle producten met minstens `MIN_VERKOOPDAGEN` = 300 verkoopdagen, plus de vier bakken (altijd).
  Dat zijn er 57; één model voor allemaal.
- `bouw_features()` maakt een rooster met één rij per product per kalenderdag (ook dagen zonder verkoop).
  `aangeboden` = er werd die dag netto meer dan 0 kg verkocht.
- Doel: `kg` (netto verkochte kg van die dag), enkel op rijen met `aangeboden` en een ingevulde `gem28`.

### De 18 features (`BESTEL_FEATURES`)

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

### Modellen en bestelling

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

### `ai/bestel_rapport.json`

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

## 7. Draagbare modellen: `ai/draagbaar_model.py`

Een `.joblib`-bestand is een pickle en laadt enkel met (ongeveer) dezelfde scikit-learn-versie als bij het
trainen; de huidige bestanden zijn gemaakt met 1.5.1 (veld `sklearn` in de JSON). Daarom bewaart dit bestand
de bomen als gewone JSON en voorspelt het er zelf mee, met enkel numpy. De train-scripts schrijven de JSON
automatisch mee weg (`schrijf_json`).

### Formaat (`FORMAAT = "gramiq-pakket-1"`)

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

### Voorspellen zonder scikit-learn: `DraagbaarHGB`

1. `_transformeer(X)`: naar een float-matrix (één rij mag 1-D), controle op het aantal kolommen, kolommen in
   `volgorde`, categoriewaarden → code; een onbekende categorie wordt `NaN`.
2. Per boom vanaf knoop 0: `NaN` volgt `m`; categorische knoop: code in `c` → links, andere gekende code →
   rechts, anders volgt `m`; numerieke knoop: `x <= w` → links.
3. Resultaat = `basis` + de bladwaarden van alle bomen.

Tot `KLEIN` = 32 rijen rekent gewone Python (`_een`), daarboven numpy (`_veel`).

### Laden: `laad_pakket(naam, map=HIER)`

Geeft `(pakket, bron)`. `bron` verschijnt in `/api/status` als `ai_model_bron`.

| Situatie | Wat er gebeurt | `bron` |
|---|---|---|
| De JSON bestaat en hoort bij het huidige `.joblib` (zelfde `bron_sha256`), of er is geen `.joblib` | JSON laden | `naam.json (draagbaar)` |
| Anders, het `.joblib` laadt (bv. net opnieuw getraind) | `.joblib` gebruiken **en de JSON opnieuw wegschrijven** | `naam.joblib` |
| Anders, er is een oudere JSON | waarschuwing afdrukken, oudere JSON gebruiken | `naam.json (verouderd)` |
| Niets bruikbaar | `RuntimeError` | – |

### Opdrachtregel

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

## 8. Experiment gesimuleerd vs echt: `ai/vergelijk_sim_echt.py`

Vraag: is gesimuleerde vraag (zoals in de vorige versie, zie [VORIGE_VERSIE_V2.md](VORIGE_VERSIE_V2.md))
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

## 9. Grafiek: `ai/visualiseer.py`

```bash
python visualiseer.py --bak 01 --dag 2023-06-10   # standaardwaarden
```

Laadt `model_leeg` via `laad_pakket` (werkt met elke scikit-learn-versie) en de samples van die bak en dag
uit `data/samples_echt.csv.gz`. Boven: het gefilterde gewicht (`gewicht`) in kg. Onder: de foutmarge, het
echte label, de AI-voorspelling en de baseline (afgekapt op 1,5 × het grootste label). Uitvoer:
`ai/voorbeeld_voorspelling.png`. Zonder samples voor die bak en dag stopt het script met een melding.

## 10. Hoe de backend de modellen gebruikt

Details per route staan in [BACKEND.md](BACKEND.md) en [API.md](API.md).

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

## 11. Hertrainen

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

### Controle achteraf: `tests/test_regressie.py`

| Test | Wat |
|---|---|
| `test_voorspellingen_gelijk_aan_momentopname` | 5 scenario's van `/api/lab/leeg` en 4 van `/api/lab/bestelling` moeten gelijk blijven aan `tests/regressie_snapshot.json` (getallen tot op 0,15) |
| `test_model_beter_dan_simpele_regel` | uit de rapporten: `MAE_model_bak_laag` < `MAE_baseline_bak_laag`, `MAE_model_min` < `MAE_baseline_min`, `dekking_marge` ≥ 0,75; bestelling: `MAE_model_kg` < `MAE_vorige_week_kg`, `genoeg_met_bestelling` ≥ 0,70 |
| `test_api_contract_dashboard` | de velden die het dashboard gebruikt bestaan nog |

Na hertrainen verandert de uitvoer bewust: maak een nieuwe momentopname met
`python -m pytest --nieuwe-snapshot` (de test schrijft het bestand en wordt overgeslagen), controleer de
cijfers en leg in de commit uit waarom ze veranderden. De drempeltest is de go/no-go: zie
[productie/AIOPS.md](../productie/AIOPS.md#hertrainen-wanneer-en-hoe) en
[TESTS_EN_CI.md](TESTS_EN_CI.md).

## 12. Aandachtspunten in de code

| Waar | Wat |
|---|---|
| `train_model.py`, `bestelmodel.py` → `main()` | De rapportcijfers horen bij het model dat enkel op train getraind is; het opgeslagen model is opnieuw getraind op train + validatie. De foutmarge van AI 1 is geleerd met het train-model en wordt op het finale model toegepast |
| `features.py` → `tel_open_minuten_op()` | De docstring zegt dat zondag overgeslagen wordt, maar `GESLOTEN_WEEKDAGEN` is leeg: elke dag telt |
| `features.py` → `BakHistoriek.__init__()` | De docstring zegt dat de training zonder `product` werkt, maar `maak_samples()` geeft `product` en `product_code` mee; enkel het AI-lab laat ze weg |
| `weegschaal_model.py` → `simuleer_bak()` | Bij een product met `tros=True` en een gekend gewicht wordt per tros maar één stukgewicht weggenomen. Geen huidig product gebruikt `tros` |
