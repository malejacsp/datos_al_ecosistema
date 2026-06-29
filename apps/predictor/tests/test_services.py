from django.test import SimpleTestCase, TestCase

from apps.predictor.dto import PredictionInputDTO
from apps.predictor.models import Prediccion
from apps.predictor.services import PredictorService


def _dto(semestre=1):
    return PredictionInputDTO("U Test", "Universidad", "Oficial",
                              "bogota d c", "bogota dc", 5.0, 4.5, 4.0, 3.5, semestre)


class PredecirHorizonteTest(SimpleTestCase):
    def test_devuelve_dos_horizontes_en_rango(self):
        t1, t2 = PredictorService().predecir_horizonte(_dto())
        assert 0 <= t1 <= 100 and 0 <= t2 <= 100

    def test_t2_es_reproducible_sin_input_intermedio(self):
        # Mismo input -> mismos t1, t2. La recursion NO depende de un lag
        # intermedio externo (no se le pide al usuario la tasa real de t+1).
        a = PredictorService().predecir_horizonte(_dto())
        b = PredictorService().predecir_horizonte(_dto())
        assert a == b

    def test_alternancia_de_semestre_es_valida(self):
        # El horizonte t+2 alterna el semestre (1<->2). Ambos quedan en rango.
        _, t2_a = PredictorService().predecir_horizonte(_dto(semestre=1))
        _, t2_b = PredictorService().predecir_horizonte(_dto(semestre=2))
        assert 0 <= t2_a <= 100 and 0 <= t2_b <= 100


class PredecirPersisteT2Test(TestCase):
    def test_predecir_guarda_tasa_t2(self):
        out = PredictorService().predecir(_dto())
        assert out.tasa_t2 is not None
        fila = Prediccion.objects.get(pk=out.prediccion_id)
        assert fila.tasa_predicha_t2 == out.tasa_t2
