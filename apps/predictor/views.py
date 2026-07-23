import json
from pathlib import Path

import numpy as np
import pandas as pd
from django.conf import settings
from django.contrib import messages
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views import View

from .constants import (MIN_MATRICULADOS_CONFIABLE, RIESGO_UMBRAL_ALTO,
                        RIESGO_UMBRAL_MEDIO, VALOR_ESTUDIANTE_COP)
from .dto import PredictionInputDTO
from .forms import PredictionForm
from .models import Prediccion
from .services import PredictorService
from .services_explicacion import explicar_ies
from .services_ranking import BADGE_NIVEL, COLOR_NIVEL, RankingService

_RISK_HEX = {'bajo': '#198754', 'medio': '#fd7e14', 'alto': '#dc3545'}

_CSV_DIR = Path(settings.BASE_DIR) / 'csv'


def _tasa_ponderada(df, group_cols):
    agg = df.groupby(group_cols).agg(
        DESERTORES=('DESERTORES', 'sum'),
        MATRICULADOS=('MATRICULADOS', 'sum'),
    ).reset_index()
    agg['tasa'] = np.where(
        agg['MATRICULADOS'] > 0,
        (agg['DESERTORES'] / agg['MATRICULADOS'] * 100).clip(0, 100).round(2),
        np.nan,
    )
    return agg.dropna(subset=['tasa'])


def _label_acade(raw):
    if '1 a 3' in raw: return '1 a 3'
    if '4 a 6' in raw: return '4 a 6'
    if 'de 7' in raw: return 'Más de 7'
    return raw


def _label_nivel(raw):
    up = raw.upper()
    if 'TECNICA PROFESIONAL' in up or 'TÉCNICA PROFESIONAL' in up:
        return 'Técnica Profesional'
    if 'TECNOLOG' in up:
        return 'Tecnológica'
    if 'UNIVERSIT' in up:
        return 'Universitaria'
    return raw.title()


def _datos_icetex():
    try:
        df = pd.read_csv(_CSV_DIR / 'icetex.csv', sep=';', encoding='utf-8-sig')
    except FileNotFoundError:
        return None
    stay = ['ACADE', 'FINAN', 'CI_RECI', 'TIPO']
    melt_cols = [c for c in df.columns if c not in stay]
    long = df.melt(id_vars=stay, value_vars=melt_cols, var_name='periodo', value_name='valor')
    pivot = long.pivot_table(
        index=['ACADE', 'FINAN', 'CI_RECI', 'periodo'],
        columns='TIPO', values='valor',
        aggfunc=lambda x: x.sum(min_count=1),
    ).reset_index()
    pivot['recibio_credito'] = np.where(
        (pivot['ACADE'] == 'Ninguno') & (pivot['FINAN'] == 'Ninguno'),
        'Sin crédito ICETEX',
        'Con algún crédito ICETEX',
    )
    agg_acade = _tasa_ponderada(pivot, ['ACADE'])
    agg_acade = (
        agg_acade[~agg_acade['ACADE'].str.lower().str.startswith('sin')]
        .sort_values('tasa', ascending=False)
    )
    agg_credito = (
        _tasa_ponderada(pivot, ['recibio_credito'])
        .sort_values('tasa', ascending=False)
    )
    return {
        'acade': {
            'labels': [_label_acade(v) for v in agg_acade['ACADE'].tolist()],
            'values': agg_acade['tasa'].tolist(),
        },
        'credito': {
            'labels': agg_credito['recibio_credito'].tolist(),
            'values': agg_credito['tasa'].tolist(),
        },
    }


class IndexView(View):
    template_name = 'predictor/index.html'

    def get(self, request):
        return render(request, self.template_name, {'form': PredictionForm()})

    def post(self, request):
        form = PredictionForm(request.POST)
        if not form.is_valid():
            return render(request, self.template_name, {'form': form})

        try:
            dto = PredictionInputDTO(**form.cleaned_data)
            output = PredictorService().predecir(dto)
            messages.success(request, 'Predicción generada exitosamente.')
            return redirect('predictor:resultado', pk=output.prediccion_id)
        except FileNotFoundError as exc:
            messages.error(request, str(exc))
            return render(request, self.template_name, {'form': form})


class ResultadoView(View):
    template_name = 'predictor/resultado.html'

    def get(self, request, pk):
        prediccion = get_object_or_404(Prediccion, pk=pk)

        labels = ['Sem -4', 'Sem -3', 'Sem -2', 'Sem -1', 'Pred t+1']
        values = [prediccion.lag4, prediccion.lag3, prediccion.lag2,
                  prediccion.lag1, prediccion.tasa_predicha]
        colors = ['#6c757d', '#6c757d', '#6c757d', '#6c757d',
                  _RISK_HEX[prediccion.riesgo]]
        # t+2 (pronostico recursivo) si esta disponible.
        if prediccion.tasa_predicha_t2 is not None:
            labels.append('Pred t+2')
            values.append(prediccion.tasa_predicha_t2)
            colors.append('#adb5bd')

        # Se pasa el dict tal cual; json_script lo serializa UNA vez en el template
        # (pasar un json.dumps aqui produciria doble serializacion -> grafico vacio).
        chart_data = {'labels': labels, 'values': values, 'colors': colors}

        return render(request, self.template_name, {
            'prediccion': prediccion,
            'chart_data': chart_data,
        })


class HistorialView(View):
    template_name = 'predictor/historial.html'

    def get(self, request):
        predicciones = Prediccion.objects.all()[:20]
        return render(request, self.template_name, {'predicciones': predicciones})


class RankingView(View):
    """Observatorio de priorizacion: ranking de las IES por riesgo de desercion.

    Lee data/predicciones_ies.csv (generado por `generar_ranking`) y muestra KPIs,
    tabla filtrable, Top-20 y agregado por departamento. Todo el calculo es
    server-side; al cliente solo llegan datos via json_script.
    """
    template_name = 'predictor/ranking.html'

    def get(self, request):
        f_dep = request.GET.get('departamento', '').strip()
        f_car = request.GET.get('caracter', '').strip()
        f_niv = request.GET.get('nivel', '').strip()

        try:
            service = RankingService()
        except FileNotFoundError:
            messages.error(
                request,
                'Aun no se ha generado el ranking. Ejecuta: '
                'python manage.py generar_ranking'
            )
            return render(request, self.template_name, {'sin_datos': True})

        incluir_baja = request.GET.get('incluir_baja') == '1'
        df_full = service.filtrar(f_dep, f_car, f_niv)
        # El TOP / KPIs / mapa se calculan sobre IES con muestra confiable (N>=100),
        # salvo que se active el toggle. La TABLA siempre muestra todas (las de muestra
        # pequena, marcadas): se degradan del computo, no se ocultan.
        df_activo = df_full if incluir_baja else df_full[df_full['confiable']]

        kpis = service.kpis(df_activo)
        top = service.top(20, df_activo)

        tabla = [{
            'ies': r['IES'], 'nombre': r['nombre_ies'],
            'departamento': r['DEPARTAMENTO'], 'municipio': r['MUNICIPIO'],
            'caracter': r['CARACTER'], 'tasa_ultima': r['tasa_ultima'],
            'pred_t1': r['pred_t1'], 'pred_t2': r['pred_t2'], 'tendencia': r['tendencia'],
            'nivel': r['nivel_riesgo'], 'badge': BADGE_NIVEL.get(r['nivel_riesgo'], 'secondary'),
            'en_aumento': bool(r['en_aumento']),
            'confiable': bool(r['confiable']),
            'matriculados': int(r['matriculados_ultimo']),
            'se': r['se_tasa'],
        } for _, r in df_full.iterrows()]

        # Top-20 como lista (bar-list HTML): el nombre se trunca con CSS (ellipsis desde
        # el inicio) en vez de recortarse por el centro como hacia el eje de Chart.js.
        max_t = float(top['pred_t1'].max()) if len(top) else 1.0
        top_items = [{
            'pos': i + 1,
            'nombre': r['nombre_ies'],
            'codigo': str(r['IES']),
            'tasa': round(float(r['pred_t1']), 1),
            'pct': round(float(r['pred_t1']) / max_t * 100, 1) if max_t else 0,
            'color': COLOR_NIVEL.get(r['nivel_riesgo'], '#6c757d'),
        } for i, (_, r) in enumerate(top.iterrows())]

        return render(request, self.template_name, {
            'kpis': kpis,
            'tabla': tabla,
            'opciones': service.opciones(),
            'filtros': {'departamento': f_dep, 'caracter': f_car, 'nivel': f_niv},
            'top_items': top_items,
            'mapa_data': service.datos_mapa(df_activo),
            'umbral_medio': RIESGO_UMBRAL_MEDIO,
            'umbral_alto': RIESGO_UMBRAL_ALTO,
            'min_matriculados': MIN_MATRICULADOS_CONFIABLE,
            'incluir_baja': incluir_baja,
            'n_no_confiables': int((~df_full['confiable']).sum()),
            'valor_estudiante': VALOR_ESTUDIANTE_COP,
        })


def geojson_departamentos(request):
    """Sirve el GeoJSON de departamentos de Colombia (asset estático cacheable)."""
    path = Path(settings.BASE_DIR) / 'data' / 'colombia_departamentos.geojson'
    if not path.exists():
        raise Http404('GeoJSON no disponible')
    resp = FileResponse(open(path, 'rb'), content_type='application/geo+json')
    resp['Cache-Control'] = 'public, max-age=86400'
    return resp


class MetodologiaView(View):
    """Métricas honestas y límites del modelo (transparencia para el jurado)."""
    template_name = 'predictor/metodologia.html'

    def get(self, request):
        path = Path(settings.BASE_DIR) / 'data' / 'metrics.json'
        metrics = {}
        if path.exists():
            with open(path, encoding='utf-8') as f:
                metrics = json.load(f)
        return render(request, self.template_name, {'m': metrics})


def _datos_nivel_formacion():
    try:
        df = pd.read_csv(_CSV_DIR / 'sex_programa.csv', sep=';', encoding='utf-8-sig')
    except FileNotFoundError:
        return None
    df = df[~df['SEXO'].str.lower().str.startswith('sin')]
    stay = ['SEXO', 'NUCLEO', 'NIVEL_FORMACION', 'TIPO']
    melt_cols = [c for c in df.columns if c not in stay]
    long = df.melt(id_vars=stay, value_vars=melt_cols, var_name='periodo', value_name='valor')
    pivot = long.pivot_table(
        index=['SEXO', 'NUCLEO', 'NIVEL_FORMACION', 'periodo'],
        columns='TIPO', values='valor',
        aggfunc=lambda x: x.sum(min_count=1),
    ).reset_index()
    agg = _tasa_ponderada(pivot, ['NIVEL_FORMACION', 'SEXO'])
    keep = agg['NIVEL_FORMACION'].str.upper().str.contains(
        r'UNIVERSIT|TECNOLOG|TECNICA PROFESIONAL|T.CNICA PROFESIONAL', regex=True
    )
    agg = agg[keep].copy()
    agg['label'] = agg['NIVEL_FORMACION'].apply(_label_nivel)
    agg = (
        agg.groupby(['label', 'SEXO'], as_index=False)
        .agg(DESERTORES=('DESERTORES', 'sum'), MATRICULADOS=('MATRICULADOS', 'sum'))
    )
    agg['tasa'] = (agg['DESERTORES'] / agg['MATRICULADOS'] * 100).clip(0, 100).round(2)
    orden = ['Técnica Profesional', 'Tecnológica', 'Universitaria']
    h = agg[agg['SEXO'] == 'Hombre'].set_index('label')['tasa']
    m = agg[agg['SEXO'] == 'Mujer'].set_index('label')['tasa']
    return {
        'labels': orden,
        'hombre': [float(h.get(l, 0)) for l in orden],
        'mujer': [float(m.get(l, 0)) for l in orden],
    }


def _datos_estrato_ingreso():
    try:
        df = pd.read_csv(_CSV_DIR / 'sex_ing_nopersonas.csv', sep=';', encoding='utf-8-sig')
    except FileNotFoundError:
        return None
    df = df[~df['SEXO'].str.lower().str.startswith('sin')]
    stay = ['SEXO', 'INGRESO_FAMILIA', 'NUMERO_PERSONAS_FAMILIA', 'ESTRATO', 'TIPO']
    melt_cols = [c for c in df.columns if c not in stay]
    long = df.melt(id_vars=stay, value_vars=melt_cols, var_name='periodo', value_name='valor')
    pivot = long.pivot_table(
        index=['SEXO', 'INGRESO_FAMILIA', 'NUMERO_PERSONAS_FAMILIA', 'ESTRATO', 'periodo'],
        columns='TIPO', values='valor',
        aggfunc=lambda x: x.sum(min_count=1),
    ).reset_index()

    # --- ESTRATO ---
    agg_e = _tasa_ponderada(pivot, ['ESTRATO', 'SEXO'])
    agg_e = agg_e[~agg_e['ESTRATO'].str.lower().str.startswith('sin')].copy()
    agg_e['_n'] = pd.to_numeric(agg_e['ESTRATO'].str.extract(r'(\d+)')[0], errors='coerce')
    agg_e = agg_e.sort_values('_n')
    estratos = agg_e['ESTRATO'].drop_duplicates().tolist()
    h_e = agg_e[agg_e['SEXO'] == 'Hombre'].set_index('ESTRATO')['tasa']
    m_e = agg_e[agg_e['SEXO'] == 'Mujer'].set_index('ESTRATO')['tasa']

    # --- INGRESO ---
    agg_i = _tasa_ponderada(pivot, ['INGRESO_FAMILIA', 'SEXO'])
    agg_i = agg_i[~agg_i['INGRESO_FAMILIA'].str.lower().str.startswith('sin')].copy()
    avg_i = agg_i.groupby('INGRESO_FAMILIA')['tasa'].mean().sort_values(ascending=False)
    ingresos = avg_i.index.tolist()
    h_i = agg_i[agg_i['SEXO'] == 'Hombre'].set_index('INGRESO_FAMILIA')['tasa']
    m_i = agg_i[agg_i['SEXO'] == 'Mujer'].set_index('INGRESO_FAMILIA')['tasa']

    return {
        'estrato': {
            'labels': estratos,
            'hombre': [float(h_e.get(e, 0)) for e in estratos],
            'mujer': [float(m_e.get(e, 0)) for e in estratos],
        },
        'ingreso': {
            'labels': ingresos,
            'hombre': [float(h_i.get(i, 0)) for i in ingresos],
            'mujer': [float(m_i.get(i, 0)) for i in ingresos],
        },
    }


class ContextoView(View):
    """Análisis socioeconómico complementario — datos SNIES/MEN no conectados al modelo."""
    template_name = 'predictor/contexto.html'

    def get(self, request):
        return render(request, self.template_name, {
            'icetex_data': _datos_icetex(),
            'nivel_data': _datos_nivel_formacion(),
            'socioeco_data': _datos_estrato_ingreso(),
        })


class DetalleIESView(View):
    """Detalle de una IES: serie histórica real + pronóstico t+1/t+2."""
    template_name = 'predictor/detalle_ies.html'

    def get(self, request, codigo):
        try:
            service = RankingService()
        except FileNotFoundError:
            raise Http404('Ranking no disponible')
        d = service.serie_historica(codigo)
        if d is None:
            raise Http404('IES no encontrada')

        n = len(d['periodos'])
        labels = d['periodos'] + [d['periodo_t1'], d['periodo_t2']]
        hist = d['tasas'] + [None, None]
        # el pronóstico arranca en el último punto histórico para conectar la línea
        pred = [None] * (n - 1) + [d['tasas'][-1], d['pred_t1'], d['pred_t2']]
        chart = {'labels': labels, 'hist': hist, 'pred': pred,
                 'color': COLOR_NIVEL.get(d['nivel'], '#6c757d')}

        return render(request, self.template_name, {
            'd': d,
            'badge': BADGE_NIVEL.get(d['nivel'], 'secondary'),
            'chart': chart,
            'explicacion': explicar_ies(codigo),
        })
