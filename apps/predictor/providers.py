import json
from pathlib import Path

from django.conf import settings
from xgboost import XGBRegressor


class ModelProvider:
    """Singleton que carga el modelo XGBoost nativo (JSON) una sola vez.

    Usa el formato nativo de XGBoost (save_model/load_model) en vez de
    pickle/joblib: no ejecuta codigo al deserializar (elimina el riesgo de RCE)
    y es portable entre versiones. El modelo servido es el corregido sin leakage
    (hiperparametros de Optuna), no el .pkl de hiperparametros fijos.
    """

    _model = None
    _categories = None

    @classmethod
    def _load(cls):
        if cls._model is None:
            base = Path(settings.BASE_DIR) / "ml_models"
            model_path = base / "model_xgb.json"
            cats_path = base / "cat_categories.json"
            if not model_path.exists():
                raise FileNotFoundError(
                    f"Modelo no encontrado en {model_path}. Ejecuta: make export-model"
                )
            model = XGBRegressor(enable_categorical=True)
            model.load_model(model_path)
            with open(cats_path, encoding="utf-8") as f:
                cls._categories = json.load(f)
            cls._model = model
        return cls._model

    @classmethod
    def get_model(cls):
        cls._load()
        return cls._model

    @classmethod
    def get_categories(cls):
        """Devuelve el dict col -> lista de categorias usadas en entrenamiento."""
        cls._load()
        return cls._categories

    @classmethod
    def reset(cls):
        """Fuerza recarga del modelo (util tras reentrenar sin reiniciar el servidor)."""
        cls._model = None
        cls._categories = None
