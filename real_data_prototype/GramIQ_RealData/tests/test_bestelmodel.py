"""
Fase 2: feestdagen en drukke dagen in het bestelmodel, bijvulbeurten tellen en als
bandbreedte voorspellen, en 'volstond de bestelling gisteren?' in het dashboard.
"""
import json
from datetime import datetime

import pandas as pd
import pytest


def test_feestdagen_en_drukke_dagen(main):
    f = main.BESTEL["features"].xs(main.PRODUCTEN["02"]["item_code"])
    nieuwjaar = f.loc[pd.Timestamp("2023-01-20")]       # 2 dagen voor het Lentefeest (22/01)
    assert nieuwjaar.dagen_tot_lentefeest == 2 and nieuwjaar.druk
    gewoon = f.loc[pd.Timestamp("2023-03-15")]           # een woensdag zonder feest in de buurt
    assert not gewoon.druk and gewoon.dagen_tot_feestdag > 3


def test_drukke_dag_krijgt_hoger_kwantiel(main):
    import bestelmodel
    m = main.BESTEL["model"]
    assert m["kwantiel_druk_niveau"] > m["kwantiel_niveau"]
    rij = main.BESTEL["features"].loc[[(main.PRODUCTEN["02"]["item_code"], pd.Timestamp("2023-01-20"))]]
    X = rij.reset_index()[m["features"]]
    _, veilig_druk = bestelmodel.voorspel(m, X, [True])
    _, veilig_gewoon = bestelmodel.voorspel(m, X, [False])
    assert veilig_druk[0] > veilig_gewoon[0]


def test_lentefeest_tekort_veel_kleiner(client, main):
    """Het voorbeeld uit de feedback: vlak voor Chinees Nieuwjaar verkocht lotuswortel 101 kg.
    Het model zonder feestdagen hield 52,5 kg veilig (48 kg tekort); nu moet dat minstens 90% zijn."""
    r = client.get("/api/lab/bestelling", params={"product": main.PRODUCTEN["02"]["item_code"],
                                                  "datum": "2023-01-20"}).json()
    assert r["echt_kg"] > 90
    assert r["veilig_kg"] >= 0.9 * r["echt_kg"]


@pytest.mark.parametrize("verwacht,veilig,cap", [(0, 0, 15), (10, 14, 15), (30, 45, 15), (8, 9, 10)])
def test_bijvulbeurten_bandbreedte(verwacht, veilig, cap):
    import bestelmodel
    lo, hi = bestelmodel.bijvulbeurten(verwacht, veilig, cap)
    assert 0 <= lo <= hi
    assert hi - lo <= 1 + veilig / cap * 2          # een bandbreedte, geen 0-100
    if verwacht:
        assert hi >= verwacht / cap                  # minstens één beurt per volle bak verkoop


def test_bijvulbeurt_met_meerdere_scheppen_telt_een_keer():
    from features import BakHistoriek
    from weegschaal_model import _ts
    h = BakHistoriek("01")                            # capaciteit 15 kg
    t0 = _ts(datetime(2023, 6, 1, 10, 0))
    gewicht = 3000.0
    for s in range(0, 40 * 60, 10):                   # 40 min metingen om de 10 s
        if s in (300, 330, 360, 400):                 # 4 scheppen van 3 kg op ~2 minuten
            gewicht += 3000
        if s == 30 * 60:                              # half uur later: tweede beurt
            gewicht += 6000
        h.voeg_toe(t0 + s, gewicht)
    assert h.bijvullingen_vandaag == 2


def test_dashboard_toont_bijvulwerk_en_gisteren(client, main):
    main.verwerk_bericht("gramiq/weegschaal/01", json.dumps(
        {"bak_id": "01", "gewicht_gram": 12000.0, "timestamp": "2023-06-03 10:00:00"}).encode())
    best = client.get("/api/bestelling").json()
    b = best["bakken"]["01"]
    assert {"bijvulbeurten", "bijvullingen_tot_nu", "gisteren", "drukke_dag"} <= set(b)
    assert b["bijvulbeurten"]["min"] <= b["bijvulbeurten"]["max"]
    assert isinstance(b["drukke_dag"], bool)
    g = b["gisteren"]
    gisteren = (pd.Timestamp(best["datum"]) - pd.Timedelta(days=1)).strftime("%Y-%m-%d")
    assert g["datum"] == gisteren and g["volstond"] == (g["veilig_kg"] >= g["verkocht_kg"])
    assert best["kwantiel_druk"] == 0.9
