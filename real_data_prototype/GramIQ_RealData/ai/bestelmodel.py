"""
Bestelvoorspelling (#20): hoeveel kg moet er vandaag besteld worden?

Situatie: de groothandel levert 's ochtends vroeg (de inkoop gebeurt rond 3-4u).
Op dat moment kennen we alle verkopen tot en met gisteren en de inkoopprijs
van vandaag. We voorspellen de verkoop van vandaag (in kg) per product.

Model: Gradient Boosting (HistGradientBoostingRegressor), één model voor alle
57 producten met minstens 300 verkoopdagen (meer data = beter patroon).
  * mediaan       -> verwachte verkoop
  * 80%-kwantiel  -> veilige hoeveelheid: op ~80% van de dagen genoeg
  * 90%-kwantiel  -> idem op drukke dagen (weekend, vlak voor een feestdag)
Bestelling = kwantiel / (1 - verliespercentage)   (bederf/afval, annex4)
Het model kent de feestdagen (afstand tot de vorige/volgende, apart voor het Lentefeest).

Evaluatie op de testperiode (jan-jun 2023, nooit gezien tijdens training),
vergeleken met twee eenvoudige regels:
  * "zelfde weekdag vorige week"
  * "gemiddelde van de laatste 7 dagen"

Gebruik:  python bestelmodel.py
Uitvoer:  ai/model_bestelling.joblib + ai/bestel_rapport.json
"""
from __future__ import annotations

import json
import math
import os
import sys

import numpy as np
import pandas as pd

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HIER)
from echte_data import (TRAIN_TOT, VAL_TOT, dagverkopen, groothandelsprijzen,  # noqa: E402
                        productinfo)
from weegschaal_model import PRODUCTEN  # noqa: E402

MIN_VERKOOPDAGEN = 300
KWANTIEL = 0.8
KWANTIEL_DRUK = 0.9   # drukke dagen: liever wat meer bederf dan lege bakken (feedback fase 2)

# Chinese wettelijke feestdagen: de trainingsdata komt van een Chinese supermarkt.
# shortcut: vaste lijst t/m 2024; bij hertrainen op eigen kassadata vervangen door Belgische
# feestdagen (en eventueel schoolvakanties).
LENTEFEEST = pd.to_datetime(["2020-01-25", "2021-02-12", "2022-02-01", "2023-01-22", "2024-02-10"])
FEESTDAGEN = LENTEFEEST.union(pd.to_datetime([
    *(f"{j}-{md}" for j in range(2020, 2025) for md in ("01-01", "05-01", "10-01")),
    "2020-04-04", "2021-04-04", "2022-04-05", "2023-04-05", "2024-04-04",   # Qingming
    "2020-06-25", "2021-06-14", "2022-06-03", "2023-06-22", "2024-06-10",   # Drakenbootfeest
    "2021-09-21", "2022-09-10", "2023-09-29", "2024-09-17",                 # Midherfstfeest (2020: 1/10)
]))
MAX_DAGEN = 30        # verder dan een maand weg telt niet meer

BESTEL_FEATURES = [
    "categorie_code", "weekdag", "maand", "dag_van_maand",
    "lag1", "lag2", "lag7", "gem7", "gem14", "gem28", "std7", "zelfde_weekdag_gem4",
    "aangeboden_7", "dagen_sinds_verkoop", "korting_gem7", "verkoopprijs_lag1",
    "inkoopprijs", "inkoopprijs_rel28",
    "dagen_tot_feestdag", "dagen_sinds_feestdag", "dagen_tot_lentefeest", "dagen_sinds_lentefeest",
]


def _dagen_tot_en_sinds(datums: pd.Series, feesten: pd.DatetimeIndex) -> tuple[np.ndarray, np.ndarray]:
    verschil = (feesten.values[None, :] - datums.values[:, None]) / np.timedelta64(1, "D")
    tot = np.where(verschil >= 0, verschil, np.inf).min(1)
    sinds = np.where(verschil <= 0, -verschil, np.inf).min(1)
    return np.minimum(tot, MAX_DAGEN), np.minimum(sinds, MAX_DAGEN)


def voeg_feestdagen_toe(df: pd.DataFrame) -> pd.DataFrame:
    """Afstand tot de vorige/volgende feestdag + kolom `druk` (weekend of net voor een feest)."""
    datums = pd.Series(df.datum.unique())
    tot, sinds = _dagen_tot_en_sinds(datums, FEESTDAGEN)
    tot_lf, sinds_lf = _dagen_tot_en_sinds(datums, LENTEFEEST)
    kal = pd.DataFrame({"datum": datums, "dagen_tot_feestdag": tot, "dagen_sinds_feestdag": sinds,
                        "dagen_tot_lentefeest": tot_lf, "dagen_sinds_lentefeest": sinds_lf})
    df = df.merge(kal, on="datum", how="left")
    df["druk"] = ((df.datum.dt.day_of_week >= 5) | (df.dagen_tot_feestdag <= 3)
                  | (df.dagen_tot_lentefeest <= 7))
    return df


def voorspel(pakket: dict, X: pd.DataFrame, druk) -> tuple[np.ndarray, np.ndarray]:
    """(verwachte kg, veilige kg) per rij. Op drukke dagen met het hogere kwantiel, als het
    pakket er een heeft (oudere modellen niet)."""
    med = np.clip(pakket["mediaan"].predict(X), 0, None)
    q = pakket["kwantiel"].predict(X)
    if "kwantiel_druk" in pakket:
        q = np.where(np.asarray(druk, bool), pakket["kwantiel_druk"].predict(X), q)
    return med, np.maximum(np.clip(q, 0, None), med)


def bouw_features() -> pd.DataFrame:
    """Eén rij per product per kalenderdag; features gebruiken enkel info tot gisteren
    (+ de inkoopprijs van vandaag, die 's ochtends gekend is)."""
    dv = dagverkopen()
    info = productinfo()
    n_dagen = dv.groupby("item_code").datum.nunique()
    codes = n_dagen[n_dagen >= MIN_VERKOOPDAGEN].index
    for p in PRODUCTEN.values():          # de bakken altijd meenemen
        codes = codes.union([p["item_code"]])
    dv = dv[dv.item_code.isin(codes)]

    kalender = pd.date_range(dv.datum.min(), dv.datum.max(), freq="D")
    idx = pd.MultiIndex.from_product([codes, kalender], names=["item_code", "datum"])
    df = dv.set_index(["item_code", "datum"]).reindex(idx).reset_index()
    df["aangeboden"] = df.kg.notna() & (df.kg > 0)
    df = df.merge(groothandelsprijzen(), on=["datum", "item_code"], how="left")
    cat = info.set_index("item_code").categorie
    df["categorie_code"] = df.item_code.map(cat).astype("category").cat.codes

    g = df.groupby("item_code", group_keys=False)
    kg_gisteren = g.kg.shift(1)                            # NaN = niet verkocht/niet aangeboden
    df["lag1"] = kg_gisteren
    df["lag2"] = g.kg.shift(2)
    df["lag7"] = g.kg.shift(7)
    gk = kg_gisteren.groupby(df.item_code)
    df["gem7"] = gk.transform(lambda s: s.rolling(7, min_periods=1).mean())
    df["gem14"] = gk.transform(lambda s: s.rolling(14, min_periods=1).mean())
    df["gem28"] = gk.transform(lambda s: s.rolling(28, min_periods=3).mean())
    df["std7"] = gk.transform(lambda s: s.rolling(7, min_periods=2).std())
    df["zelfde_weekdag_gem4"] = (df.groupby(["item_code", df.datum.dt.dayofweek]).kg
                                 .transform(lambda s: s.shift(1).rolling(4, min_periods=1).mean()))
    df["aangeboden_7"] = (df.aangeboden.astype(float).groupby(df.item_code)
                          .transform(lambda s: s.shift(1).rolling(7, min_periods=1).sum()))
    laatst = df.datum.where(df.aangeboden).groupby(df.item_code).transform(lambda s: s.shift(1).ffill())
    df["dagen_sinds_verkoop"] = (df.datum - laatst).dt.days
    df["korting_gem7"] = (df.korting_aandeel.groupby(df.item_code)
                          .transform(lambda s: s.shift(1).rolling(7, min_periods=1).mean()))
    df["verkoopprijs_lag1"] = g.verkoopprijs.shift(1)
    inkoop28 = df.inkoopprijs.groupby(df.item_code).transform(lambda s: s.shift(1).rolling(28, min_periods=3).mean())
    df["inkoopprijs_rel28"] = df.inkoopprijs / inkoop28
    df["weekdag"] = df.datum.dt.dayofweek
    df["maand"] = df.datum.dt.month
    df["dag_van_maand"] = df.datum.dt.day
    df = df.merge(info[["item_code", "verlies_pct"]], on="item_code", how="left")
    df["verlies_pct"] = df.verlies_pct.fillna(df.verlies_pct.median())
    return voeg_feestdagen_toe(df)


def maak_model(loss, **kw):
    # scikit-learn pas hier importeren: de backend gebruikt dit bestand enkel voor bouw_features()
    # en bestel_kg(), en heeft zo geen scikit-learn nodig (zie draagbaar_model.py)
    from sklearn.ensemble import HistGradientBoostingRegressor
    return HistGradientBoostingRegressor(
        loss=loss, max_iter=500, learning_rate=0.04, max_leaf_nodes=31, min_samples_leaf=40,
        l2_regularization=1.0, categorical_features=[BESTEL_FEATURES.index("categorie_code")],
        random_state=0, **kw)


def bestel_kg(q80, verlies_pct):
    return np.asarray(q80) / (1 - np.asarray(verlies_pct) / 100)


# Eén bijvulbeurt ~ 0,59-0,78 x de capaciteit aan verkoop (kwartielen, gemeten met de simulator
# op jul-dec 2022); zo valt het echte aantal op 95% van de testdagen binnen de bandbreedte.
# shortcut: hangt af van hoe het personeel bijvult; herijken met de echte tellingen
# (BakHistoriek.bijvullingen_vandaag) na een paar weken pilot.
BIJVUL_FRACTIE = (0.59, 0.78)


def bijvulbeurten(verwacht_kg: float, veilig_kg: float, capaciteit_kg: float) -> tuple[int, int]:
    """Bandbreedte (minstens, hoogstens) bijvulbeurten voor een dag, geen schijnzeker getal."""
    laag = math.floor(verwacht_kg / (BIJVUL_FRACTIE[1] * capaciteit_kg))
    return laag, max(laag, math.ceil(veilig_kg / (BIJVUL_FRACTIE[0] * capaciteit_kg)))


def maak_pakket(d: pd.DataFrame) -> dict:
    X, y = d[BESTEL_FEATURES], d.kg
    return {
        "features": BESTEL_FEATURES,
        "mediaan": maak_model("absolute_error").fit(X, y),
        "kwantiel": maak_model("quantile", quantile=KWANTIEL).fit(X, y),
        "kwantiel_druk": maak_model("quantile", quantile=KWANTIEL_DRUK).fit(X, y),
        "kwantiel_niveau": KWANTIEL,
        "kwantiel_druk_niveau": KWANTIEL_DRUK,
    }


def evalueer(df, med, q80):
    y = df.kg.values
    zw = df.lag7.fillna(df.gem7).fillna(0).values
    g7 = df.gem7.fillna(0).values
    bestel = bestel_kg(q80, df.verlies_pct.values)
    druk = df.druk.values
    return {
        "dagen_druk": int(druk.sum()),
        "MAE_model_druk_kg": float(np.mean(np.abs(med - y)[druk])) if druk.any() else None,
        "genoeg_op_drukke_dagen": float(np.mean((q80 >= y)[druk])) if druk.any() else None,
        "dagen": int(len(df)),
        "MAE_model_kg": float(np.mean(np.abs(med - y))),
        "MAE_vorige_week_kg": float(np.mean(np.abs(zw - y))),
        "MAE_gem7_kg": float(np.mean(np.abs(g7 - y))),
        "gem_verkoop_kg": float(np.mean(y)),
        # na aftrek van het verlies blijft q80 over: volstaat dat voor de echte verkoop?
        "genoeg_met_bestelling": float(np.mean(q80 >= y)),
        "gem_bestelling_kg": float(np.mean(bestel)),
    }


def main():
    import joblib
    print("Features bouwen ...")
    df = bouw_features()
    # doel: dagen waarop het product verkocht werd en er al wat geschiedenis is
    doel = df[df.aangeboden & df.gem28.notna()].copy()
    train = doel[doel.datum < TRAIN_TOT]
    val = doel[(doel.datum >= TRAIN_TOT) & (doel.datum < VAL_TOT)]
    test = doel[doel.datum >= VAL_TOT]
    print(f"{doel.item_code.nunique()} producten · train {len(train)} · val {len(val)} · test {len(test)} productdagen")

    rapport = {"features": BESTEL_FEATURES, "kwantiel": KWANTIEL, "kwantiel_druk": KWANTIEL_DRUK}
    proef = maak_pakket(train)
    bak_codes = {p["item_code"]: (b, p["naam"]) for b, p in PRODUCTEN.items()}
    for naam, d in (("validatie (jul-dec 2022)", val), ("test (jan-jun 2023)", test)):
        pm, pq = voorspel(proef, d[BESTEL_FEATURES], d.druk)
        r = {"alle_producten": evalueer(d, pm, pq)}
        for code, (bak, pnaam) in bak_codes.items():
            m = (d.item_code == code).values
            r[f"bak {bak} {pnaam}"] = evalueer(d[m], pm[m], pq[m])
        rapport[naam] = r
        print(f"\n== {naam} ==")
        for k, v in r.items():
            print(f"  {k:28s} gem. fout model {v['MAE_model_kg']:5.2f} kg | vorige week {v['MAE_vorige_week_kg']:5.2f}"
                  f" | gem. 7 dagen {v['MAE_gem7_kg']:5.2f} | gem. verkoop {v['gem_verkoop_kg']:5.1f} kg"
                  f" | bestelling volstaat {100*v['genoeg_met_bestelling']:3.0f}%"
                  f" (drukke dagen {100*(v['genoeg_op_drukke_dagen'] or 0):3.0f}%)")

    print("\nFinaal model trainen op train + validatie ...")
    pakket = maak_pakket(doel[doel.datum < VAL_TOT])
    joblib.dump(pakket, os.path.join(HIER, "model_bestelling.joblib"), compress=3)
    with open(os.path.join(HIER, "bestel_rapport.json"), "w") as f:
        json.dump(rapport, f, indent=2, ensure_ascii=False)
    # draagbare kopie: laadt met elke scikit-learn-versie (zie draagbaar_model.py)
    from draagbaar_model import schrijf_json
    schrijf_json(pakket, os.path.join(HIER, "model_bestelling.joblib"))
    print("Opgeslagen: ai/model_bestelling.joblib, ai/model_bestelling.json en ai/bestel_rapport.json")


if __name__ == "__main__":
    main()
