from django.urls import path

from . import views

urlpatterns = [
    path("run/", views.RunView.as_view(), name="sandbox-run"),
    path("config/", views.ConfigView.as_view(), name="sandbox-config"),
]
