from django.urls import path

from . import views

urlpatterns = [
    path("calls", views.calls),
    path("calls/<int:pk>", views.call_detail),
    path("calls/<int:pk>/proposals", views.call_proposals),
    path("calls/<int:pk>/decision", views.decide),
    path("calls/<int:pk>/report", views.call_report),
    path("proposals", views.proposals),
    path("proposals/<int:pk>", views.proposal_detail),
    path("proposals/<int:pk>/attachment", views.attachment),
    path("proposals/<int:pk>/accept", views.accept),
    path("proposals/<int:pk>/return", views.send_back),
    path("proposals/<int:pk>/resubmit", views.resubmit),
    path("proposals/<int:pk>/candidates", views.candidates),
    path("proposals/<int:pk>/assignments", views.assignments),
    path("assignments", views.my_assignments),
    path("assignments/<int:pk>/review", views.review),
    path("assignments/<int:pk>/cancel", views.cancel_assignment),
    path("proposals/<int:pk>/reviews", views.proposal_reviews),
    path("admin/departments/import", views.import_departments),
    path("researchers", views.researchers),
]
