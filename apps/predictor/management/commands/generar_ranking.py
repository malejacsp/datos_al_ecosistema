"""Puntua todas las IES y genera el ranking de priorizacion de desercion.

Para cada IES toma sus ultimos 4 lags reales y predice el semestre siguiente (t+1)
y el subsiguiente (t+2, recursivo) reusando PredictorService.predecir_horizonte
(misma logica honesta sin leakage que la app). Escribe data/predicciones_ies.csv.
"""
import logging
from pathlib import Path

import pandas as pd
from django.conf import settings
from django.core.management.base import BaseCommand

from apps.predictor.constants import RIESGO_UMBRAL_ALTO, RIESGO_UMBRAL_MEDIO
from apps.predictor.dto import PredictionInputDTO
from apps.predictor.services import PredictorService

logger = logging.getLogger("apps.predictor")


def nivel_riesgo(tasa: float) -> str:
    if tasa < RIESGO_UMBRAL_MEDIO:
        return "Bajo"
    if tasa < RIESGO_UMBRAL_ALTO:
        return "Medio"
    return "Alto"


class Command(BaseCommand):
    help = "Genera el ranking de priorizacion de IES (forecast recursivo t+1/t+2)."

    def add_arguments(self, parser):
        base = Path(settings.BASE_DIR)
        parser.add_argument("--input", default=str(base / "data" / "df_forecast_raw.csv"))
        parser.add_argument("--output", default=str(base / "data" / "predicciones_ies.csv"))

    def handle(self, *args, **opts):
        df = pd.read_csv(opts["input"])
        df["IES"] = df["IES"].astype(str)
        df = df.sort_values(["IES", "periodo"])

        service = PredictorService()
        filas = []
        for ies, g in df.groupby("IES"):
            g = g.sort_values("periodo")
            tasas = g["tasa"].clip(0, 100).tolist()
            if len(tasas) < 4:
                continue  # sin ventana suficiente de lags
            lag4, lag3, lag2, lag1 = tasas[-4], tasas[-3], tasas[-2], tasas[-1]
            ultimo = g.iloc[-1]
            ultimo_sem = int(str(ultimo["periodo"]).split("-")[1])
            siguiente_sem = 1 if ultimo_sem == 2 else 2

            dto = PredictionInputDTO(
                universidad_nombre=str(ies),
                caracter=ultimo["CARACTER"], origen=ultimo["ORIGEN"],
                departamento=ultimo["DEPARTAMENTO"], municipio=ultimo["MUNICIPIO"],
                lag4=lag4, lag3=lag3, lag2=lag2, lag1=lag1, semestre=siguiente_sem,
            )
            pred_t1, pred_t2 = service.predecir_horizonte(dto)
            tendencia = round(pred_t1 - lag1, 2)
            matriculados = float(ultimo.get("MATRICULADOS", 0) or 0)
            filas.append({
                "IES": ies,
                "DEPARTAMENTO": ultimo["DEPARTAMENTO"],
                "MUNICIPIO": ultimo["MUNICIPIO"],
                "CARACTER": ultimo["CARACTER"],
                "ORIGEN": ultimo["ORIGEN"],
                "tasa_ultima": round(lag1, 2),
                "pred_t1": pred_t1,
                "pred_t2": pred_t2,
                "tendencia": tendencia,
                "nivel_riesgo": nivel_riesgo(pred_t1),
                "en_aumento": tendencia > 0,
                "matriculados_ultimo": matriculados,
            })

        out = (pd.DataFrame(filas)
               .sort_values("pred_t1", ascending=False)
               .reset_index(drop=True))

        # Estudiantes retenibles (estimacion de impacto): para las IES de riesgo ALTO,
        # cuantos estudiantes se evitaria que deserten si se llevara su tasa predicha
        # al umbral medio (objetivo de intervencion). SUPUESTO declarado y conservador:
        # asume matricula estable y exito total al alcanzar el objetivo; es una cota
        # superior para priorizar, no una promesa de retencion.
        objetivo = RIESGO_UMBRAL_MEDIO

        def _retenibles(row):
            if row["nivel_riesgo"] != "Alto":
                return 0.0
            return round(max(0.0, (row["pred_t1"] - objetivo) / 100.0 * row["matriculados_ultimo"]), 0)

        out["aporte_retenibles"] = out.apply(_retenibles, axis=1)
        total_retenibles = int(out["aporte_retenibles"].sum())
        n_alto = int((out["nivel_riesgo"] == "Alto").sum())

        Path(opts["output"]).parent.mkdir(parents=True, exist_ok=True)
        out.to_csv(opts["output"], index=False, encoding="utf-8")

        logger.info(
            "Ranking generado: %d IES | riesgo alto: %d | estudiantes retenibles (estimado): %d",
            len(out), n_alto, total_retenibles,
        )
        self.stdout.write(self.style.SUCCESS(
            f"OK -> {opts['output']} | IES: {len(out)} | alto riesgo: {n_alto} "
            f"| estudiantes retenibles (estimado): {total_retenibles}"
        ))
