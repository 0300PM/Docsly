from django.urls import include, path
from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register("threads", views.ThreadViewSet, basename="thread")
router.register("messages", views.MessageViewSet, basename="message")

urlpatterns = [path("", include(router.urls))]
