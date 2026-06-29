"""Interpretabilidad: por que el modelo predice cierto riesgo para una IES.

Usa TreeSHAP nativo de XGBoost (Booster.predict con pred_contribs=True), exacto para
arboles, sin dependencias externas. Respeta best_iteration para que las contribuciones
sumen a la prediccion real del modelo.
"""
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb
from django.conf import settings

from .providers import ModelProvider

_COLS_CAT = ["CARACTER", "ORIGEN", "DEPARTAMENTO", "MUNICIPIO"]
_FEAT = ["lag4", "lag3", "lag2", "lag1", "semestre"] + _COLS_CAT

# Etiquetas legibles para el jurado (en vez de lag1, CARACTER...).
_ETIQUETA = {
    "lag1": "Tasa del semestre anterior",
    "lag2": "Tasa de hace 2 semestres",
    "lag3": "Tasa de hace 3 semestres",
    "lag4": "Tasa de hace 4 semestres",
    "semestre": "Semestre del año",
    "CARACTER": "Carácter institucional",
    "ORIGEN": "Origen (oficial / privado)",
    "DEPARTAMENTO": "Departamento",
    "MUNICIPIO": "Municipio",
}


def explicar_ies(codigo, raw_path=None, top=5):
    """Devuelve los factores que más influyen en el pronóstico t+1 de una IES.

    Cada factor: etiqueta, valor, contribución SHAP (pp) y si sube o baja el riesgo.
    Devuelve None si la IES no tiene historial suficiente.
    """
    codigo = str(codigo)
    if raw_path is None:
        raw_path = Path(settings.BASE_DIR) / "data" / "df_forecast_raw.csv"
    raw = pd.read_csv(raw_path, dtype={"IES": str})
    g = raw[raw["IES"] == codigo].sort_values("periodo")
    if len(g) < 4:
        return None

    tasas = g["tasa"].clip(0, 100).tolist()
    ult = g.iloc[-1]
    sem = 1 if int(str(ult["periodo"]).split("-")[1]) == 2 else 2
    row = {"lag4": tasas[-4], "lag3": tasas[-3], "lag2": tasas[-2], "lag1": tasas[-1],
           "semestre": sem, "CARACTER": ult["CARACTER"], "ORIGEN": ult["ORIGEN"],
           "DEPARTAMENTO": ult["DEPARTAMENTO"], "MUNICIPIO": ult["MUNICIPIO"]}

    model = ModelProvider.get_model()
    cats = ModelProvider.get_categories()
    df = pd.DataFrame([row])[_FEAT]
    for c in _COLS_CAT:
        df[c] = pd.Categorical(df[c], categories=cats[c])

    # Respetar best_iteration (early stopping) para que SHAP cuadre con la prediccion.
    bi = getattr(model, "best_iteration", None)
    rng = (0, bi + 1) if bi is not None else None
    dm = xgb.DMatrix(df, enable_categorical=True)
    contribs = model.get_booster().predict(dm, pred_contribs=True, iteration_range=rng)[0]

    base = float(contribs[-1])
    factores = []
    for f, c in zip(_FEAT, contribs[:-1]):
        valor = row[f]
        if isinstance(valor, float):
            valor = round(valor, 1)
        factores.append({
            "feature": _ETIQUETA.get(f, f),
            "valor": valor,
            "contrib": round(float(c), 2),
            "abs": round(abs(float(c)), 2),
            "sube": bool(c > 0),
        })
    factores.sort(key=lambda x: -x["abs"])
    max_abs = factores[0]["abs"] if factores and factores[0]["abs"] else 1.0
    for f in factores:
        f["pct"] = round(f["abs"] / max_abs * 100, 1)
    return {"base": round(base, 2), "factores": factores[:top]}
