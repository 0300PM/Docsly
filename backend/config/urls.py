from django.urls import include, path
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from config.health import health

urlpatterns = [
    path("api/health/", health, name="health"),
    path("api/auth/token/", TokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("api/auth/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("api/", include("apps.workspace.urls")),
    path("api/chat/", include("apps.chat.urls")),
    path("api/sandbox/", include("apps.sandbox.urls")),
]
