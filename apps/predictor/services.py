import numpy as np
import pandas as pd

from .dto import PredictionInputDTO, PredictionOutputDTO
from .models import Prediccion
from .providers import ModelProvider
from .signals import prediccion_creada

_COLS_CAT = ['CARACTER', 'ORIGEN', 'DEPARTAMENTO', 'MUNICIPIO']


class PredictorService:
    def predecir(self, dto: PredictionInputDTO) -> PredictionOutputDTO:
        model = ModelProvider.get_model()
        cat_categories = ModelProvider.get_categories()

        df = pd.DataFrame([{
            'lag4': dto.lag4,
            'lag3': dto.lag3,
            'lag2': dto.lag2,
            'lag1': dto.lag1,
            'semestre': dto.semestre,
            'CARACTER': dto.caracter,
            'ORIGEN': dto.origen,
            'DEPARTAMENTO': dto.departamento,
            'MUNICIPIO': dto.municipio,
        }])

        for col in _COLS_CAT:
            df[col] = pd.Categorical(df[col], categories=cat_categories[col])

        tasa = round(float(np.clip(model.predict(df)[0], 0, 100)), 2)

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
            tasa_predicha=tasa,
        )

        prediccion_creada.send(sender=self.__class__, prediccion=prediccion)

        return PredictionOutputDTO(
            tasa_predicha=tasa,
            prediccion_id=prediccion.pk,
            interpretacion=prediccion.riesgo,
        )
