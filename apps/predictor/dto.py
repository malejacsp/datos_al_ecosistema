from dataclasses import dataclass


@dataclass
class PredictionInputDTO:
    universidad_nombre: str
    caracter: str
    origen: str
    departamento: str
    municipio: str
    lag4: float
    lag3: float
    lag2: float
    lag1: float
    semestre: int


@dataclass
class PredictionOutputDTO:
    tasa_predicha: float       # t+1 (directo)
    tasa_t2: float             # t+2 (recursivo)
    prediccion_id: int
    interpretacion: str  # 'bajo' | 'medio' | 'alto'
