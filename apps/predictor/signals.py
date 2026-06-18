import logging

from django.dispatch import Signal

logger = logging.getLogger(__name__)

prediccion_creada = Signal()


def on_prediccion_creada(sender, prediccion, **kwargs):
    nivel = prediccion.riesgo.upper()
    logger.info(
        "[PREDICCION] %s | Tasa: %.2f%% | Riesgo: %s | Semestre: %d | Depto: %s",
        prediccion.universidad_nombre,
        prediccion.tasa_predicha,
        nivel,
        prediccion.semestre,
        prediccion.departamento,
    )
