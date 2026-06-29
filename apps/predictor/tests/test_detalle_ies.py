from django.test import SimpleTestCase, override_settings
from django.urls import reverse


@override_settings(SECURE_SSL_REDIRECT=False)
class DetalleIESViewTest(SimpleTestCase):
    def test_detalle_ies_existente_200_con_nombre_y_serie(self):
        r = self.client.get(reverse("predictor:detalle_ies", args=["1101"]))
        assert r.status_code == 200
        html = r.content.decode("utf-8", "ignore")
        assert "UNIVERSIDAD" in html.upper()  # nombre legible, no solo el codigo
        d = r.context["d"]
        assert len(d["periodos"]) > 10           # hay serie historica
        assert d["pred_t1"] is not None and d["pred_t2"] is not None

    def test_detalle_ies_inexistente_404(self):
        r = self.client.get(reverse("predictor:detalle_ies", args=["0000"]))
        assert r.status_code == 404

    def test_chart_conecta_historico_con_pronostico(self):
        r = self.client.get(reverse("predictor:detalle_ies", args=["1101"]))
        d = r.context["d"]
        chart = r.context["chart"]
        n = len(d["periodos"])
        # labels = historico + 2 periodos de pronostico
        assert len(chart["labels"]) == n + 2
        # el pronostico arranca en el ultimo valor historico (conecta la linea)
        assert chart["pred"][n - 1] == d["tasas"][-1]
