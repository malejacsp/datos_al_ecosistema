import os
import tempfile

import pandas as pd
from django.core.management import call_command
from django.test import SimpleTestCase


def _fixture_csv(path):
    """2 IES con 5 periodos cada una (>=4 lags) y categorias validas del modelo."""
    rows = []
    for ies, base in [("1001", 3.0), ("1002", 18.0)]:
        for i, per in enumerate(["2022-1", "2022-2", "2023-1", "2023-2", "2024-1"]):
            rows.append({
                "IES": ies, "DEPARTAMENTO": "bogota d c", "MUNICIPIO": "bogota dc",
                "CARACTER": "Universidad", "ORIGEN": "Oficial", "periodo": per,
                "DESERTORES": 10 + i, "MATRICULADOS": 1000, "tasa": base + i,
            })
    pd.DataFrame(rows).to_csv(path, index=False)


class GenerarRankingTest(SimpleTestCase):
    def test_genera_ranking_con_columnas_t2_y_orden(self):
        with tempfile.TemporaryDirectory() as d:
            inp = os.path.join(d, "raw.csv")
            out = os.path.join(d, "rank.csv")
            _fixture_csv(inp)

            call_command("generar_ranking", input=inp, output=out)

            df = pd.read_csv(out)
            for col in ["IES", "pred_t1", "pred_t2", "tendencia",
                        "nivel_riesgo", "en_aumento", "aporte_retenibles"]:
                assert col in df.columns, f"falta columna {col}"
            assert len(df) == 2
            # t+2 recursivo siempre presente (no nulo)
            assert df["pred_t2"].notna().all()
            # niveles de riesgo validos
            assert df["nivel_riesgo"].isin(["Bajo", "Medio", "Alto"]).all()
            # ordenado por pred_t1 descendente
            assert df["pred_t1"].is_monotonic_decreasing
