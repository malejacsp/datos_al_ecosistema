from django.test import TestCase, override_settings
from django.urls import reverse

from apps.predictor.models import Prediccion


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


# SECURE_SSL_REDIRECT desactivado en tests para que el cliente HTTP no reciba 301
# (en produccion DEBUG=False sigue forzando HTTPS).
@override_settings(SECURE_SSL_REDIRECT=False)
class ViewsTest(TestCase):
    def test_index_get_200(self):
        r = self.client.get(reverse("predictor:index"))
        assert r.status_code == 200

    def test_post_valido_redirige_y_persiste_t2(self):
        r = self.client.post(reverse("predictor:index"), _valid_data())
        assert r.status_code == 302
        assert Prediccion.objects.count() == 1
        pred = Prediccion.objects.first()
        assert pred.tasa_predicha is not None
        assert pred.tasa_predicha_t2 is not None  # el t+2 recursivo se persiste

    def test_post_invalido_rerenderiza_sin_crear(self):
        r = self.client.post(reverse("predictor:index"), {"universidad_nombre": ""})
        assert r.status_code == 200
        assert Prediccion.objects.count() == 0

    def test_resultado_muestra_dos_horizontes(self):
        self.client.post(reverse("predictor:index"), _valid_data())
        pk = Prediccion.objects.first().pk
        r = self.client.get(reverse("predictor:resultado", args=[pk]))
        assert r.status_code == 200
        assert "Pred t+2" in r.content.decode("utf-8", "ignore")

    def test_historial_get_200(self):
        r = self.client.get(reverse("predictor:historial"))
        assert r.status_code == 200
