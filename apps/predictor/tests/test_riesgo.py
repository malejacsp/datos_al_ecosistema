from django.test import SimpleTestCase

from apps.predictor.models import Prediccion


class RiesgoTest(SimpleTestCase):
    """La clasificacion de riesgo usa los umbrales centralizados de constants.py."""

    def _riesgo(self, tasa):
        return Prediccion(tasa_predicha=tasa).riesgo

    def test_bajo(self):
        assert self._riesgo(9.9) == "bajo"

    def test_medio(self):
        assert self._riesgo(15.0) == "medio"

    def test_alto(self):
        assert self._riesgo(25.0) == "alto"

    def test_frontera_10_es_medio(self):
        assert self._riesgo(10.0) == "medio"

    def test_frontera_20_es_alto(self):
        assert self._riesgo(20.0) == "alto"
