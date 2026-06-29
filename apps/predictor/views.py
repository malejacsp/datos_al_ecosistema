import json

from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views import View

from .dto import PredictionInputDTO
from .forms import PredictionForm
from .models import Prediccion
from .services import PredictorService

_RISK_HEX = {'bajo': '#198754', 'medio': '#fd7e14', 'alto': '#dc3545'}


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

        chart_data = json.dumps({'labels': labels, 'values': values, 'colors': colors})

        return render(request, self.template_name, {
            'prediccion': prediccion,
            'chart_data': chart_data,
        })


class HistorialView(View):
    template_name = 'predictor/historial.html'

    def get(self, request):
        predicciones = Prediccion.objects.all()[:20]
        return render(request, self.template_name, {'predicciones': predicciones})
