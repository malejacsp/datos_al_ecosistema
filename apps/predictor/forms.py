from django import forms

from .constants import (
    CARACTER_CHOICES,
    DEPARTAMENTO_CHOICES,
    MUNICIPIO_CHOICES,
    ORIGEN_CHOICES,
    SEMESTRE_CHOICES,
)

_FIELD_ATTRS = {'class': 'form-control'}
_SELECT_ATTRS = {'class': 'form-select'}


class PredictionForm(forms.Form):
    universidad_nombre = forms.CharField(
        label='Nombre de la institución',
        max_length=255,
        widget=forms.TextInput(attrs={**_FIELD_ATTRS, 'placeholder': 'Ej: Universidad Nacional de Colombia'}),
    )
    caracter = forms.ChoiceField(
        label='Carácter institucional',
        choices=CARACTER_CHOICES,
        widget=forms.Select(attrs=_SELECT_ATTRS),
    )
    origen = forms.ChoiceField(
        label='Origen',
        choices=ORIGEN_CHOICES,
        widget=forms.Select(attrs=_SELECT_ATTRS),
    )
    departamento = forms.ChoiceField(
        label='Departamento',
        choices=DEPARTAMENTO_CHOICES,
        widget=forms.Select(attrs=_SELECT_ATTRS),
    )
    municipio = forms.ChoiceField(
        label='Municipio',
        choices=MUNICIPIO_CHOICES,
        widget=forms.Select(attrs=_SELECT_ATTRS),
    )
    lag4 = forms.FloatField(
        label='Tasa de deserción hace 4 semestres (%)',
        min_value=0, max_value=100,
        widget=forms.NumberInput(attrs={**_FIELD_ATTRS, 'step': '0.01', 'placeholder': '0.00'}),
    )
    lag3 = forms.FloatField(
        label='Tasa de deserción hace 3 semestres (%)',
        min_value=0, max_value=100,
        widget=forms.NumberInput(attrs={**_FIELD_ATTRS, 'step': '0.01', 'placeholder': '0.00'}),
    )
    lag2 = forms.FloatField(
        label='Tasa de deserción hace 2 semestres (%)',
        min_value=0, max_value=100,
        widget=forms.NumberInput(attrs={**_FIELD_ATTRS, 'step': '0.01', 'placeholder': '0.00'}),
    )
    lag1 = forms.FloatField(
        label='Tasa de deserción semestre anterior (%)',
        min_value=0, max_value=100,
        widget=forms.NumberInput(attrs={**_FIELD_ATTRS, 'step': '0.01', 'placeholder': '0.00'}),
    )
    semestre = forms.TypedChoiceField(
        label='Semestre a predecir',
        choices=SEMESTRE_CHOICES,
        coerce=int,
        widget=forms.Select(attrs=_SELECT_ATTRS),
    )
