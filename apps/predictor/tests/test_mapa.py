import json

from django.test import SimpleTestCase, override_settings
from django.urls import reverse


@override_settings(SECURE_SSL_REDIRECT=False)
class MapaTest(SimpleTestCase):
    def test_geojson_endpoint_sirve_departamentos(self):
        r = self.client.get(reverse("predictor:geojson_departamentos"))
        assert r.status_code == 200
        geo = json.loads(b"".join(r.streaming_content))
        assert geo["type"] == "FeatureCollection"
        assert len(geo["features"]) >= 30          # 32 deptos + Bogotá
        # cada feature trae la clave canonica para el match con los datos
        assert "dpto_key" in geo["features"][0]["properties"]

    def test_ranking_incluye_mapa_y_datos(self):
        r = self.client.get(reverse("predictor:ranking"))
        html = r.content.decode("utf-8", "ignore")
        assert "mapaDepto" in html          # contenedor del mapa
        assert "leaflet" in html.lower()    # libreria Leaflet cargada
        md = r.context["mapa_data"]
        assert "bogota d c" in md           # clave canonica = dpto_key del GeoJSON
        assert {"tasa", "n_ies", "n_alto"} <= set(md["bogota d c"].keys())
