from django.db import models

from .constants import RIESGO_UMBRAL_ALTO, RIESGO_UMBRAL_MEDIO


class Prediccion(models.Model):
    universidad_nombre = models.CharField(max_length=255, verbose_name='Universidad')
    caracter = models.CharField(max_length=100, verbose_name='Carácter')
    origen = models.CharField(max_length=50, verbose_name='Origen')
    departamento = models.CharField(max_length=100, verbose_name='Departamento')
    municipio = models.CharField(max_length=100, verbose_name='Municipio')
    lag4 = models.FloatField(verbose_name='Tasa sem. -4 (%)')
    lag3 = models.FloatField(verbose_name='Tasa sem. -3 (%)')
    lag2 = models.FloatField(verbose_name='Tasa sem. -2 (%)')
    lag1 = models.FloatField(verbose_name='Tasa sem. -1 (%)')
    semestre = models.PositiveSmallIntegerField(verbose_name='Semestre predicho')
    tasa_predicha = models.FloatField(verbose_name='Tasa predicha t+1 (%)')
    tasa_predicha_t2 = models.FloatField(null=True, blank=True, verbose_name='Tasa predicha t+2 (%)')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Fecha')

    class Meta:
        verbose_name = 'Predicción'
        verbose_name_plural = 'Predicciones'
        ordering = ['-created_at']

    @property
    def riesgo(self):
        if self.tasa_predicha < RIESGO_UMBRAL_MEDIO:
            return 'bajo'
        if self.tasa_predicha < RIESGO_UMBRAL_ALTO:
            return 'medio'
        return 'alto'

    @property
    def color_bootstrap(self):
        return {'bajo': 'success', 'medio': 'warning', 'alto': 'danger'}[self.riesgo]

    @property
    def icono_riesgo(self):
        return {'bajo': '✅', 'medio': '⚠️', 'alto': '🔴'}[self.riesgo]

    def __str__(self):
        return f"{self.universidad_nombre} | {self.tasa_predicha}% | {self.created_at:%Y-%m-%d}"
