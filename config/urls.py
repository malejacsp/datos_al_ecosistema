from django.contrib import admin
from django.urls import include, path
from django.views.generic import RedirectView

urlpatterns = [
    path('admin/', admin.site.urls),
    path('predictor/', include('apps.predictor.urls', namespace='predictor')),
    path('', RedirectView.as_view(url='/predictor/', permanent=False)),
]
