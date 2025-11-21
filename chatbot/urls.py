from django.urls import path
from .views import ChatQueryView, HealthCheckView

urlpatterns = [
    path('query/', ChatQueryView.as_view(), name='chat-query'),
    path('health/', HealthCheckView.as_view(), name='health-check'),
]