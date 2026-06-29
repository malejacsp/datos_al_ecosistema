from django.test import SimpleTestCase, override_settings
from django.urls import reverse


@override_settings(SECURE_SSL_REDIRECT=False)
class MetodologiaViewTest(SimpleTestCase):
    def test_get_200_con_metricas_honestas(self):
        r = self.client.get(reverse("predictor:metodologia"))
        assert r.status_code == 200
        html = r.content.decode("utf-8", "ignore")
        # strings (no dependen de la localizacion de decimales: es-CO usa coma)
        assert "Metodología" in html
        assert "DQ-TARGET" in html        # limitacion declarada
        assert "Spearman" in html         # priorizacion
        assert "honestidad" in html.lower()
        assert "equidad" in html.lower()  # error por segmento
        # valores via contexto (robusto a coma/punto decimal)
        m = r.context["m"]
        assert m["test_agregado"]["rmse"] == 10.14
        assert m["ranking"]["spearman"] == 0.872
        assert m["error_por_segmento"]["tecnica_profesional_mae"] == 21.58
