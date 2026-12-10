from django.urls import path

from . import consumers

websocket_urlpatterns = [
    path("ws/presence/", consumers.PresenceConsumer.as_asgi()),
    path("ws/threads/<uuid:thread_id>/", consumers.ThreadConsumer.as_asgi()),
]
