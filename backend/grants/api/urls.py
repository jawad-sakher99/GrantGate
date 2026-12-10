from django.urls import path

from . import views

urlpatterns = [
    path("calls", views.calls),
    path("calls/<int:pk>", views.call_detail),
    path("calls/<int:pk>/proposals", views.call_proposals),
    path("proposals", views.proposals),
    path("proposals/<int:pk>", views.proposal_detail),
    path("researchers", views.researchers),
]
