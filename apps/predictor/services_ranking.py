"""Lectura y agregacion del ranking de priorizacion de IES (data/predicciones_ies.csv).

Toda la logica es server-side: la vista solo recibe datos ya calculados/filtrados.
El CSV lo produce el comando `generar_ranking`.
"""
from pathlib import Path

import numpy as np
import pandas as pd
from django.conf import settings

from .constants import MIN_MATRICULADOS_CONFIABLE, VALOR_ESTUDIANTE_COP

NIVELES = ["Alto", "Medio", "Bajo"]


def formato_cop(n):
    """Formatea un valor en COP legible (mil millones / millones)."""
    n = float(n)
    if n >= 1_000_000_000:
        return f"${n / 1_000_000_000:.1f} mil millones".replace(".", ",")
    if n >= 1_000_000:
        return f"${n / 1_000_000:,.0f} millones"
    return f"${n:,.0f}"
# Colores por nivel (coherentes con la app: alto=rojo, medio=naranja, bajo=verde).
COLOR_NIVEL = {"Alto": "#dc3545", "Medio": "#fd7e14", "Bajo": "#198754"}
# Clase de badge Bootstrap por nivel.
BADGE_NIVEL = {"Alto": "danger", "Medio": "warning", "Bajo": "success"}


def siguiente_periodo(periodo):
    """'2024-1' -> '2024-2' ; '2024-2' -> '2025-1' (semestres alternan)."""
    anio, sem = str(periodo).split("-")
    anio, sem = int(anio), int(sem)
    return f"{anio}-2" if sem == 1 else f"{anio + 1}-1"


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

        # Calidad del dato: confiabilidad de la tasa segun el tamano de muestra (matricula).
        # se_tasa = error estandar de la proporcion, en puntos porcentuales.
        n = pd.to_numeric(self.df["matriculados_ultimo"], errors="coerce").fillna(0)
        self.df["confiable"] = n >= MIN_MATRICULADOS_CONFIABLE
        p = self.df["tasa_ultima"].clip(0, 100) / 100.0
        self.df["se_tasa"] = (np.sqrt(p * (1 - p) / n.clip(lower=1)) * 100).round(1)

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
        # Confiables primero (por riesgo); las de muestra pequena quedan al final.
        return df.sort_values(["confiable", "pred_t1"], ascending=[False, False]).reset_index(drop=True)

    def kpis(self, df=None):
        if df is None:
            df = self.df
        n = len(df)
        retenibles = int(df["aporte_retenibles"].sum()) if n else 0
        recursos = retenibles * VALOR_ESTUDIANTE_COP
        return {
            "total_ies": int(n),
            "riesgo_alto": int((df["nivel_riesgo"] == "Alto").sum()) if n else 0,
            "en_aumento": int(df["en_aumento"].sum()) if n else 0,
            "tasa_promedio": round(float(df["pred_t1"].mean()), 1) if n else 0.0,
            "estudiantes_retenibles": retenibles,
            "recursos_riesgo_cop": recursos,
            "recursos_riesgo_texto": formato_cop(recursos),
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

    def datos_mapa(self, df=None):
        """Dict {departamento -> {tasa, n_ies, n_alto}} para colorear el mapa.

        La clave (departamento) coincide con 'dpto_key' del GeoJSON de departamentos.
        """
        agg = self.agregar_por_departamento(df)
        return {
            r["DEPARTAMENTO"]: {
                "tasa": round(float(r["tasa_promedio"]), 1),
                "n_ies": int(r["n_ies"]),
                "n_alto": int(r["n_alto"]),
            }
            for _, r in agg.iterrows()
        }

    def serie_historica(self, codigo, raw_path=None):
        """Serie histórica real de una IES + su pronóstico t+1/t+2.

        Devuelve un dict (o None si la IES no está). Las tasas se acotan a [0, 100].
        """
        codigo = str(codigo)
        fila = self.df[self.df["IES"] == codigo]
        if fila.empty:
            return None
        f = fila.iloc[0]

        if raw_path is None:
            raw_path = Path(settings.BASE_DIR) / "data" / "df_forecast_raw.csv"
        raw = pd.read_csv(raw_path, dtype={"IES": str})
        g = raw[raw["IES"] == codigo].sort_values("periodo")
        if g.empty:
            return None
        periodos = g["periodo"].astype(str).tolist()
        tasas = [round(float(min(max(t, 0), 100)), 2) for t in g["tasa"].tolist()]

        return {
            "codigo": codigo,
            "nombre": f["nombre_ies"],
            "departamento": f["DEPARTAMENTO"],
            "municipio": f["MUNICIPIO"],
            "caracter": f["CARACTER"],
            "nivel": f["nivel_riesgo"],
            "tasa_ultima": float(f["tasa_ultima"]),
            "pred_t1": float(f["pred_t1"]),
            "pred_t2": float(f["pred_t2"]),
            "tendencia": float(f["tendencia"]),
            "periodos": periodos,
            "tasas": tasas,
            "periodo_t1": siguiente_periodo(periodos[-1]),
            "periodo_t2": siguiente_periodo(siguiente_periodo(periodos[-1])),
        }
