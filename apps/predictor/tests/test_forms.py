from django.test import SimpleTestCase

from apps.predictor.forms import PredictionForm


def _valid_data(**over):
    data = {
        "universidad_nombre": "U Test",
        "caracter": "Universidad",
        "origen": "Oficial",
        "departamento": "bogota d c",
        "municipio": "bogota dc",
        "lag4": 5.0, "lag3": 4.5, "lag2": 4.0, "lag1": 3.5,
        "semestre": 1,
    }
    data.update(over)
    return data


class PredictionFormTest(SimpleTestCase):
    def test_form_valido(self):
        assert PredictionForm(data=_valid_data()).is_valid()

    def test_lag_mayor_a_100_invalido(self):
        form = PredictionForm(data=_valid_data(lag1=150))
        assert not form.is_valid()
        assert "lag1" in form.errors

    def test_lag_negativo_invalido(self):
        form = PredictionForm(data=_valid_data(lag2=-1))
        assert not form.is_valid()
        assert "lag2" in form.errors

    def test_caracter_fuera_de_choices_invalido(self):
        form = PredictionForm(data=_valid_data(caracter="Inexistente"))
        assert not form.is_valid()
        assert "caracter" in form.errors

    def test_campos_requeridos(self):
        form = PredictionForm(data={})
        assert not form.is_valid()
        assert "universidad_nombre" in form.errors
        assert "lag1" in form.errors
