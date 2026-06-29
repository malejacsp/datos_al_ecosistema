from django.test import SimpleTestCase, override_settings
from django.urls import reverse

from apps.predictor.services_explicacion import explicar_ies


class ExplicacionShapTest(SimpleTestCase):
    def test_explicar_ies_devuelve_factores(self):
        e = explicar_ies("9904")
        assert e is not None
        assert "base" in e and len(e["factores"]) >= 3
        f = e["factores"][0]
        assert {"feature", "valor", "contrib", "sube", "pct"} <= set(f.keys())
        # el factor dominante en este modelo es una tasa reciente (lag)
        assert "Tasa" in e["factores"][0]["feature"]

    def test_explicar_ies_inexistente(self):
        assert explicar_ies("0000") is None


@override_settings(SECURE_SSL_REDIRECT=False)
class DetalleConShapTest(SimpleTestCase):
    def test_detalle_muestra_seccion_de_factores(self):
        r = self.client.get(reverse("predictor:detalle_ies", args=["9904"]))
        assert r.status_code == 200
        assert "Por qué este pronóstico" in r.content.decode("utf-8", "ignore")
        assert r.context["explicacion"] is not None
