from django.urls import path

from . import views

app_name = 'predictor'

urlpatterns = [
    path('', views.IndexView.as_view(), name='index'),
    path('ranking/', views.RankingView.as_view(), name='ranking'),
    path('metodologia/', views.MetodologiaView.as_view(), name='metodologia'),
    path('contexto/', views.ContextoView.as_view(), name='contexto'),
    path('geojson-departamentos/', views.geojson_departamentos, name='geojson_departamentos'),
    path('ies/<str:codigo>/', views.DetalleIESView.as_view(), name='detalle_ies'),
    path('resultado/<int:pk>/', views.ResultadoView.as_view(), name='resultado'),
    path('historial/', views.HistorialView.as_view(), name='historial'),
]
