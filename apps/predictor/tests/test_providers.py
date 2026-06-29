from django.test import SimpleTestCase

from apps.predictor.providers import ModelProvider

# Contrato fijo de las 9 features (orden estricto que el modelo aprendio).
FEATURES = ["lag4", "lag3", "lag2", "lag1", "semestre",
            "CARACTER", "ORIGEN", "DEPARTAMENTO", "MUNICIPIO"]


class ModelProviderTest(SimpleTestCase):
    def setUp(self):
        ModelProvider.reset()

    def test_carga_modelo_nativo_y_categorias(self):
        model = ModelProvider.get_model()
        cats = ModelProvider.get_categories()
        # 9 features en el orden contrato
        assert list(model.get_booster().feature_names) == FEATURES
        assert len(cats["CARACTER"]) == 4 and len(cats["ORIGEN"]) == 2
        assert len(cats["DEPARTAMENTO"]) == 28 and len(cats["MUNICIPIO"]) == 67

    def test_singleton_reusa_la_misma_instancia(self):
        a = ModelProvider.get_model()
        b = ModelProvider.get_model()
        assert a is b
