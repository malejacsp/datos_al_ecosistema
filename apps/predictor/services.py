import numpy as np
import pandas as pd

from .dto import PredictionInputDTO, PredictionOutputDTO
from .models import Prediccion
from .providers import ModelProvider
from .signals import prediccion_creada

_COLS_CAT = ["CARACTER", "ORIGEN", "DEPARTAMENTO", "MUNICIPIO"]
# Contrato fijo de las 9 features (orden estricto que el modelo aprendio).
_FEAT = ["lag4", "lag3", "lag2", "lag1", "semestre"] + _COLS_CAT


class PredictorService:
    def _predict_row(self, row: dict) -> float:
        """Predice la tasa de un vector de features, alineando categoricas y acotando [0,100]."""
        model = ModelProvider.get_model()
        cats = ModelProvider.get_categories()
        df = pd.DataFrame([row])[_FEAT]
        for col in _COLS_CAT:
            df[col] = pd.Categorical(df[col], categories=cats[col])
        return round(float(np.clip(model.predict(df)[0], 0, 100)), 2)

    def _row_from_dto(self, dto: PredictionInputDTO) -> dict:
        return {"lag4": dto.lag4, "lag3": dto.lag3, "lag2": dto.lag2, "lag1": dto.lag1,
                "semestre": dto.semestre, "CARACTER": dto.caracter, "ORIGEN": dto.origen,
                "DEPARTAMENTO": dto.departamento, "MUNICIPIO": dto.municipio}

    def predecir_horizonte(self, dto: PredictionInputDTO) -> tuple[float, float]:
        """Predice t+1 (directo) y t+2 (RECURSIVO) sin pedir la tasa intermedia.

        Para t+2 se desplaza la ventana de lags y lag1 toma la prediccion de t+1
        (no la tasa real, que aun no se conoce al pronosticar) -> cierra el leakage C2.
        El semestre alterna 1<->2 (en Colombia los periodos se alternan).
        """
        base = self._row_from_dto(dto)
        pred_t1 = self._predict_row(base)
        siguiente = {**base, "lag4": dto.lag3, "lag3": dto.lag2, "lag2": dto.lag1,
                     "lag1": pred_t1, "semestre": 2 if dto.semestre == 1 else 1}
        pred_t2 = self._predict_row(siguiente)
        return pred_t1, pred_t2

    def predecir(self, dto: PredictionInputDTO) -> PredictionOutputDTO:
        pred_t1, pred_t2 = self.predecir_horizonte(dto)

        prediccion = Prediccion.objects.create(
            universidad_nombre=dto.universidad_nombre,
            caracter=dto.caracter,
            origen=dto.origen,
            departamento=dto.departamento,
            municipio=dto.municipio,
            lag4=dto.lag4,
            lag3=dto.lag3,
            lag2=dto.lag2,
            lag1=dto.lag1,
            semestre=dto.semestre,
            tasa_predicha=pred_t1,
            tasa_predicha_t2=pred_t2,
        )

        prediccion_creada.send(sender=self.__class__, prediccion=prediccion)

        return PredictionOutputDTO(
            tasa_predicha=pred_t1,
            tasa_t2=pred_t2,
            prediccion_id=prediccion.pk,
            interpretacion=prediccion.riesgo,
        )
