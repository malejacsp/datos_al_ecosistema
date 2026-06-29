from django.test import SimpleTestCase, override_settings
from django.urls import reverse

# La vista no toca la BD (lee data/predicciones_ies.csv); SimpleTestCase basta.
# SECURE_SSL_REDIRECT off para que el cliente HTTP no reciba 301 si DEBUG=False.
@override_settings(SECURE_SSL_REDIRECT=False)
class RankingViewTest(SimpleTestCase):
    def test_get_200_con_kpis_y_tabla(self):
        r = self.client.get(reverse("predictor:ranking"))
        assert r.status_code == 200
        html = r.content.decode("utf-8", "ignore")
        # KPIs presentes
        assert "IES analizadas" in html
        assert "En riesgo alto" in html
        assert "Estudiantes retenibles" in html
        # tabla presente
        assert "Ranking de IES priorizadas" in html

    def test_universo_de_277_ies(self):
        # 277 IES aptas es el universo del proyecto (estable salvo regeneracion).
        r = self.client.get(reverse("predictor:ranking"))
        assert r.context["kpis"]["total_ies"] == 277

    def test_filtro_nivel_alto_consistente_con_kpi(self):
        full = self.client.get(reverse("predictor:ranking"))
        alto = self.client.get(reverse("predictor:ranking"), {"nivel": "Alto"})
        assert alto.status_code == 200
        tabla = alto.context["tabla"]
        # el filtro deja solo IES de riesgo alto y coincide con el KPI global
        assert len(tabla) == full.context["kpis"]["riesgo_alto"]
        assert tabla and all(f["nivel"] == "Alto" for f in tabla)

    def test_filtro_por_departamento(self):
        r = self.client.get(reverse("predictor:ranking"), {"departamento": "bogota d c"})
        assert r.status_code == 200
        tabla = r.context["tabla"]
        assert tabla and all(f["departamento"] == "bogota d c" for f in tabla)

    def test_filtro_sin_resultados_no_rompe(self):
        r = self.client.get(reverse("predictor:ranking"),
                             {"departamento": "bogota d c", "nivel": "Bajo",
                              "caracter": "Institución técnica profesional"})
        assert r.status_code == 200  # combinacion posiblemente vacia, pero no falla

    def test_muestra_nombres_de_instituciones(self):
        # La tabla/Top-20 deben mostrar nombres legibles, no solo codigos numericos.
        r = self.client.get(reverse("predictor:ranking"))
        html = r.content.decode("utf-8", "ignore")
        assert "UNIVERSIDAD" in html.upper()  # al menos un nombre real aparece
        tabla = r.context["tabla"]
        # en al menos una fila el nombre legible difiere del codigo (hubo mapeo real)
        assert any(f["nombre"] != f["ies"] for f in tabla)
