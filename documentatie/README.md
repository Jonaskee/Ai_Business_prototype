# Documentatie

Deze map bevat alle documentatie van GramIQ voor wie het project wil begrijpen, opstarten, aanpassen of
verder ontwikkelen. Begin met de **projectdocumentatie** voor het grote plaatje; de andere documenten zijn
naslag per onderdeel van de code, tot op het niveau van functies, routes, tabellen en instellingen.

## Waar begin je?

| Je wil… | Lees |
|---|---|
| begrijpen wat GramIQ is en hoe goed de AI werkt | [GramIQ_Projectdocumentatie.md](GramIQ_Projectdocumentatie.md) |
| het systeem op je eigen computer laten draaien | [OPSTARTEN_EN_SIMULATIE.md](OPSTARTEN_EN_SIMULATIE.md) |
| weten welke processen, poorten en berichten er zijn | [ARCHITECTUUR.md](ARCHITECTUUR.md) |
| iets aanpassen in de backend | [BACKEND.md](BACKEND.md), [API.md](API.md), [DATABASE.md](DATABASE.md) |
| een AI-model hertrainen of verbeteren | [AI_MODELLEN.md](AI_MODELLEN.md) |
| iets aanpassen aan het dashboard | [FRONTEND.md](FRONTEND.md) |
| de 3D-demo of het spel aanpassen | [DEMO_3D.md](DEMO_3D.md) |
| GramIQ installeren op een winkel-pc en onderhouden | [DEPLOY_EN_ONDERHOUD.md](DEPLOY_EN_ONDERHOUD.md) |
| de tests draaien of een test toevoegen | [TESTS_EN_CI.md](TESTS_EN_CI.md) |

## Alle documenten

| Document | Inhoud |
|---|---|
| [GramIQ_Projectdocumentatie.md](GramIQ_Projectdocumentatie.md) | Volledig overzicht voor iedereen: probleem en oplossing, architectuur, data, beide AI-modellen met resultaten, installatie, testen, beperkingen, woordenlijst |
| [ARCHITECTUUR.md](ARCHITECTUUR.md) | Processen en threads, poorten, MQTT-topics, de reis van één meting en van één dashboardverzoek door de code, afhankelijkheden tussen modules, bestanden die tijdens het draaien gelezen en geschreven worden, ontwerpkeuzes |
| [BACKEND.md](BACKEND.md) | `backend/`: opstartvolgorde, MQTT-client, verwerkingspijplijn met alle drempels, bestelvoorstel en menselijk toezicht, AI-lab, alle omgevingsvariabelen, login en beveiliging, invoercontrole, AI-Ops |
| [API.md](API.md) | Elke REST-route: parameters, body, antwoord met voorbeeld, foutcodes, welke login nodig is, met `curl`-voorbeelden |
| [DATABASE.md](DATABASE.md) | SQLite-schema (tabellen, kolommen, indexen), schrijfthread, back-up, herstel, bewaartermijn, handige query's |
| [AI_MODELLEN.md](AI_MODELLEN.md) | `ai/`: dataset inlezen, weegschaalmodel, features, training van AI 1 en AI 2, rapporten, draagbare JSON-modellen, hertrainen |
| [FRONTEND.md](FRONTEND.md) | Het React-dashboard: componenten, API-aanroepen en verversing, login, beheer, bouwen en ontwikkelen |
| [DEMO_3D.md](DEMO_3D.md) | De 3D-winkel en het spel in `docs/index.html`: opbouw, ingebouwde data, simulatie, bijvulplan, scoring, aanpassen en publiceren |
| [OPSTARTEN_EN_SIMULATIE.md](OPSTARTEN_EN_SIMULATIE.md) | `start.py` met alle opties, de mini-broker, de simulator en het MQTT-contract |
| [DEPLOY_EN_ONDERHOUD.md](DEPLOY_EN_ONDERHOUD.md) | `deploy/` (Docker, Mosquitto, Caddy, scripts), installatie op de winkel-pc, updaten, `ops/onderhoud.py` |
| [TESTS_EN_CI.md](TESTS_EN_CI.md) | De testsuite per bestand, regressie-momentopname, performantie- en belastingstest, GitHub Actions |
| [VORIGE_VERSIE_V2.md](VORIGE_VERSIE_V2.md) | De vorige versie `GramIQ_Project_v2_Met_Dashboard/` en hoe ze verschilt van de huidige |
| [PRESENTATIE.md](PRESENTATIE.md) | De map `presentatie/`, het script dat de demovideo maakt, en het overige presentatiemateriaal |

## Documentatie elders in de repo

| Document | Voor wie | Inhoud |
|---|---|---|
| [README.md](../README.md) | Iedereen | Proberen, opstarten, wat je kan testen, problemen |
| [GramIQ_RealData/README.md](../real_data_prototype/GramIQ_RealData/README.md) | Ontwikkelaars | Dataset, elk onderdeel apart opstarten, AI trainen |
| [UITLEG_DASHBOARD.md](../real_data_prototype/GramIQ_RealData/UITLEG_DASHBOARD.md) | Demo en presentatie | Wat elk getal op het dashboard betekent |
| [docs/README.md](../docs/README.md) | Iedereen | De 3D-demo en het spel gebruiken |
| [productie/](../productie/README.md) | Opdrachtgever, IT, beheerder | Van prototype naar pilot: testplan, infrastructuur, SLA, beveiliging en AVG, AI Act, handleiding, RACI, AI-Ops, go/no-go |

## Afspraken voor deze documentatie

- De code is de bron van waarheid. Verwijzingen naar de code staan als `bestand` → `functie()`, zonder
  regelnummers, zodat ze niet verouderen.
- Paden zonder map ervoor (`backend/main.py`, `ai/features.py`) zijn relatief tegenover
  `real_data_prototype/GramIQ_RealData/`.
- Verandert er iets in de code, pas dan het document van dat onderdeel aan in dezelfde pull request.
