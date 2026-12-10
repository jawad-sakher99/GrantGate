from django.urls import path

from . import views

urlpatterns = [
    path("calls", views.calls),
    path("calls/<int:pk>", views.call_detail),
]
