# Presentatiemateriaal

Dit document beschrijft de map `presentatie/` en het overige presentatiemateriaal in de repo: de demovideo's,
het script `presentatie/maak_demo_video.py` dat de demovideo maakt, het materiaal van practicum 1, het
verbetervoorstel van fase 2 en het verslag *Gesimuleerde vs echte data*. Per bestand staat erbij welk
script het maakte, als dat in de repo zit.

## Overzicht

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

## De demovideo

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

## maak_demo_video.py

### Wat het doet

Het script start een eigen opstelling van de huidige versie (broker met login, backend met aanmeldpagina en
beheerderscode, simulator), laat een headless Microsoft Edge het dashboard doorlopen terwijl Playwright het
scherm opneemt, en monteert daarna titelkaart, opname en slotkaart met ffmpeg tot
`presentatie/GramIQ_in_productie.mp4`. De versie met muziek maakt het niet.

### Vereisten

| Wat | Waarom |
|---|---|
| `.venv` in de hoofdmap, gemaakt door `start.py` (bv. `python start.py --installeer`) | Broker, backend en simulator draaien met die Python (`PY` in het script) |
| Een aparte omgeving met `playwright`, `imageio-ffmpeg` en `paho-mqtt<2` | Het script zelf importeert `playwright.sync_api`, `imageio_ffmpeg` en `paho.mqtt.client` |
| Microsoft Edge | `pw.chromium.launch(channel="msedge", headless=True)` |
| Vrije poorten 8020 en 1895 | `POORT` en `MQTT_POORT` |

ffmpeg hoef je niet apart te installeren: het script gebruikt het programma uit `imageio-ffmpeg`
(`imageio_ffmpeg.get_ffmpeg_exe()`).

### De video opnieuw maken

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

### Instellingen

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

### Hoe het werkt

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

### Invoer en uitvoer

| | |
|---|---|
| Invoer | De code van `real_data_prototype/GramIQ_RealData/` (`mqtt_broker.py`, `backend/`, `simulator/`, het gebouwde dashboard in `frontend/dist`, de modellen in `ai/` en de verkoopdata) |
| Uitvoer | `presentatie/GramIQ_in_productie.mp4` |
| Tijdelijk | Logbestanden, `video.db`, `logs/`, `titel.png`, `slot.png` en de ruwe opname in `gramiq-video-*`; wordt op het einde verwijderd |

De opstelling raakt `data/gramiq.db` en een draaiende demo niet aan (eigen database en eigen poorten).

### Problemen

| Wat je ziet | Oorzaak |
|---|---|
| Foutmelding meteen bij het starten van de broker | `.venv` ontbreekt: eerst `python start.py --installeer` |
| Playwright kan de browser niet starten | Microsoft Edge staat niet op de computer |
| `Backend start niet; zie …` | De backend antwoordde niet op `/api/status`. De genoemde map wordt in `finally` verwijderd; wil je de logs lezen, zet dan tijdelijk `shutil.rmtree(TMP, ignore_errors=True)` in commentaar |

## Practicum 1

### De causale grafieken

`GramIQ_causale_grafiek_AS-IS.png` en `GramIQ_causale_grafiek_TO-BE.png` tonen één winkeldag (tijdas van
04:00 's nachts tot 04:00 de volgende ochtend) met een swimlane per actor: Klant, Kassa, Groentebak,
GramIQ en Medewerker. Beide grafieken hebben dezelfde actoren, tijdas en posities; alleen de genummerde
punten ① tot ⑥ verschillen. De legende onderscheidt oorzaak → gevolg, datastroom, feedbacklus, zwakke of
ontbrekende link, beslissing door een mens, AI-voorspelling, en (AS-IS) pijnpunt of (TO-BE) verandert door GramIQ.
Linksboven staan de verborgen factoren *Z* (weer, feestdag, promotie, vakantie).

| Punt | Zonder GramIQ (AS-IS) | Met GramIQ (TO-BE) |
|---|---|---|
| ① | Niemand ziet hoeveel er nog in de bak ligt | Weegschaal ziet elke gram die uit de bak gaat |
| ② | Niemand weet wanneer de bak leeg is | AI 1 voorspelt wanneer de bak leeg is |
| ③ | Bijvullen hangt af van toeval | Bijvullen op melding, niet op toeval |
| ④ | Klant vindt een lege bak: gemiste verkoop | Klant vindt verse groenten |
| ⑤ | Bestelling op gevoel | AI 2 berekent de bestelling uit kassadata |
| ⑥ | Geen terugkoppeling, kassadata onbenut | Dagrapport: vandaag leert morgen |

De details in de TO-BE volgen de code: mediaan van 7 metingen, verbruik van het laatste halfuur, marge van
80%, bijvul-lus van 9u tot 22u, de klant rekent 2–15 min na het nemen af, en AI 2 rekent om 04:00 met de
verkopen tot en met gisteren.

### De uitlegvideo

`GramIQ_uitleg_grafieken.mp4` begint met een titelkaart (*Waar zit GramIQ in het winkelproces?*) en loopt
daarna over de AS-IS en de TO-BE, met ondertitels bij de punten, en eindigt met een vergelijking van beide
grafieken. De video heeft geen geluidsspoor: de spreektekst wordt live gebracht.

### De spreektekst

[Spreektekst_practicum1.md](../presentatie/practicum1/Spreektekst_practicum1.md) (± 2 minuten) loopt de AS-IS
en de TO-BE punt per punt door, legt de twee lussen uit (de bijvul-lus overdag en de dag-lus van vandaag naar
morgen), en heeft antwoorden op drie verwachte vragen: waarom een marge van 80%, of de weegschaal echt is, en
waarom de levering niet in de grafiek staat.

## Verbetervoorstel fase 2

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

## Vergelijking gesimuleerd vs echt

### Het verslag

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

### resultaat_ai_vs_simpel.png

`real_data_prototype/GramIQ_RealData/resultaat_ai_vs_simpel.png` toont de gemiddelde fout van *wanneer is de
bak leeg?* op echte verkopen van jan–jun 2023, in twee groepen: alle momenten (simpele berekening 123 min,
AI 81 min, 34% minder fout) en een bak onder 25% (81 min tegenover 50 min, 39% minder fout), met als bron
110.437 testmomenten. Die getallen komen overeen met `A_echt` in `ai/vergelijking_sim_echt.json`. Het
afgeleverde model in `ai/model_rapport.json` haalt over alle momenten 80 min. De figuur wordt gebruikt in
[UITLEG_DASHBOARD.md](../real_data_prototype/GramIQ_RealData/UITLEG_DASHBOARD.md).
