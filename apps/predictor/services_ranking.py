"""Lectura y agregacion del ranking de priorizacion de IES (data/predicciones_ies.csv).

Toda la logica es server-side: la vista solo recibe datos ya calculados/filtrados.
El CSV lo produce el comando `generar_ranking`.
"""
from pathlib import Path

import pandas as pd
from django.conf import settings

NIVELES = ["Alto", "Medio", "Bajo"]
# Colores por nivel (coherentes con la app: alto=rojo, medio=naranja, bajo=verde).
COLOR_NIVEL = {"Alto": "#dc3545", "Medio": "#fd7e14", "Bajo": "#198754"}
# Clase de badge Bootstrap por nivel.
BADGE_NIVEL = {"Alto": "danger", "Medio": "warning", "Bajo": "success"}


class RankingService:
    """Lee el CSV del ranking y expone filtros, KPIs y agregados."""

    def __init__(self, csv_path=None, nombres_path=None):
        base = Path(settings.BASE_DIR)
        if csv_path is None:
            csv_path = base / "data" / "predicciones_ies.csv"
        if nombres_path is None:
            nombres_path = base / "data" / "ies_nombres.csv"
        self.df = pd.read_csv(csv_path)
        self.df["IES"] = self.df["IES"].astype(str).str.strip()
        # Cruce con el catalogo del MEN: nombre legible de cada IES.
        # Si un codigo no esta en el catalogo, se usa el propio codigo como fallback.
        mapa = self._cargar_nombres(nombres_path)
        self.df["nombre_ies"] = self.df["IES"].map(mapa).fillna(self.df["IES"])

    @staticmethod
    def _cargar_nombres(path):
        path = Path(path)
        if not path.exists():
            return {}
        n = pd.read_csv(path, dtype=str)
        return dict(zip(n["codigo"].str.strip(), n["nombre"].str.strip()))

    def filtrar(self, departamento="", caracter="", nivel=""):
        df = self.df
        if departamento:
            df = df[df["DEPARTAMENTO"] == departamento]
        if caracter:
            df = df[df["CARACTER"] == caracter]
        if nivel:
            df = df[df["nivel_riesgo"] == nivel]
        return df.sort_values("pred_t1", ascending=False).reset_index(drop=True)

    def kpis(self, df=None):
        if df is None:
            df = self.df
        n = len(df)
        return {
            "total_ies": int(n),
            "riesgo_alto": int((df["nivel_riesgo"] == "Alto").sum()) if n else 0,
            "en_aumento": int(df["en_aumento"].sum()) if n else 0,
            "tasa_promedio": round(float(df["pred_t1"].mean()), 1) if n else 0.0,
            "estudiantes_retenibles": int(df["aporte_retenibles"].sum()) if n else 0,
        }

    def top(self, n=20, df=None):
        if df is None:
            df = self.df
        return df.sort_values("pred_t1", ascending=False).head(n)

    def agregar_por_departamento(self, df=None):
        if df is None:
            df = self.df
        cols = ["DEPARTAMENTO", "tasa_promedio", "n_ies", "n_alto"]
        if not len(df):
            return pd.DataFrame(columns=cols)
        agg = (df.groupby("DEPARTAMENTO")
               .agg(tasa_promedio=("pred_t1", "mean"),
                    n_ies=("IES", "count"),
                    n_alto=("nivel_riesgo", lambda s: (s == "Alto").sum()))
               .reset_index()
               .sort_values("tasa_promedio", ascending=False))
        agg["tasa_promedio"] = agg["tasa_promedio"].round(1)
        return agg

    def opciones(self):
        return {
            "departamentos": sorted(self.df["DEPARTAMENTO"].dropna().unique().tolist()),
            "caracteres": sorted(self.df["CARACTER"].dropna().unique().tolist()),
            "niveles": NIVELES,
        }
