# backend/urls.py
from django.contrib import admin
from django.urls import path, include
from django.views.generic.base import RedirectView

urlpatterns = [
    # Redirect root (/) to the frontend dev server
    path('', RedirectView.as_view(url='http://localhost:8001/', permanent=False)),

    # Admin and API
    path('admin/', admin.site.urls),
    path('api/tasks/', include('tasks.urls')),
]
