import joblib
from pathlib import Path

from django.conf import settings


class ModelProvider:
    """Singleton que carga el artefacto XGBoost una sola vez y lo mantiene en memoria."""

    _artifact = None

    @classmethod
    def _load(cls):
        if cls._artifact is None:
            path = Path(settings.BASE_DIR) / 'ml_models' / 'modelo_xgb.pkl'
            if not path.exists():
                raise FileNotFoundError(
                    f"Modelo no encontrado en {path}. "
                    "Ejecuta: make train-model"
                )
            cls._artifact = joblib.load(path)
        return cls._artifact

    @classmethod
    def get_model(cls):
        return cls._load()['model']

    @classmethod
    def get_categories(cls):
        """Devuelve el dict col → lista de categorías usadas en entrenamiento."""
        return cls._load()['cat_categories']

    @classmethod
    def reset(cls):
        """Fuerza recarga del modelo (útil tras reentrenar sin reiniciar el servidor)."""
        cls._artifact = None
