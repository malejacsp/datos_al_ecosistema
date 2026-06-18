from django.contrib import admin

from .models import Prediccion


@admin.register(Prediccion)
class PrediccionAdmin(admin.ModelAdmin):
    list_display = ['universidad_nombre', 'tasa_predicha', 'riesgo', 'semestre', 'departamento', 'created_at']
    list_filter = ['caracter', 'origen', 'semestre']
    search_fields = ['universidad_nombre', 'departamento', 'municipio']
    ordering = ['-created_at']
    readonly_fields = ['tasa_predicha', 'created_at']
