from django.apps import AppConfig


class PredictorConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.predictor'
    verbose_name = 'Predictor de Deserción'

    def ready(self):
        from .signals import prediccion_creada, on_prediccion_creada
        prediccion_creada.connect(on_prediccion_creada)
