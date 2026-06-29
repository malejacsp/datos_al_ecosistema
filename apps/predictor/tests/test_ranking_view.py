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

    def test_toggle_baja_matricula_cambia_el_computo_del_top(self):
        # Por defecto el TOP/KPIs se computan sobre IES confiables (N>=100): total < 277.
        defecto = self.client.get(reverse("predictor:ranking"))
        assert defecto.context["kpis"]["total_ies"] < 277
        # Con el toggle, las 277 entran al computo y el riesgo alto no baja.
        todas = self.client.get(reverse("predictor:ranking"), {"incluir_baja": "1"})
        assert todas.context["kpis"]["total_ies"] == 277
        assert todas.context["kpis"]["riesgo_alto"] >= defecto.context["kpis"]["riesgo_alto"]

    def test_tabla_siempre_muestra_todas_las_ies_marcadas(self):
        # La tabla NO oculta las IES de baja matricula: las marca, no las borra.
        r = self.client.get(reverse("predictor:ranking"))
        assert len(r.context["tabla"]) == 277
        assert any(not f["confiable"] for f in r.context["tabla"])
        assert "muestra pequeña" in r.content.decode("utf-8", "ignore")

    def test_ies_de_baja_matricula_no_encabeza_el_top(self):
        # IDEAS (cod 2824, 24 matriculados, 100%) no debe estar en el Top-20 por defecto;
        # con el toggle si reaparece en el computo.
        r = self.client.get(reverse("predictor:ranking"))
        assert "2824" not in [it["codigo"] for it in r.context["top_items"]]
        r2 = self.client.get(reverse("predictor:ranking"), {"incluir_baja": "1"})
        assert "2824" in [it["codigo"] for it in r2.context["top_items"]]

    def test_kpi_recursos_publicos_en_riesgo(self):
        # estudiantes retenibles traducidos a pesos (costo de referencia por estudiante).
        r = self.client.get(reverse("predictor:ranking"))
        k = r.context["kpis"]
        assert k["recursos_riesgo_cop"] == k["estudiantes_retenibles"] * 3_000_000
        assert "recursos públicos en riesgo" in r.content.decode("utf-8", "ignore")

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
