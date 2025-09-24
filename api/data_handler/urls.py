from django.urls import path
from .views import (
    DataHandlerView,
    TestObservationReportListCreateView,
    TestObservationReportDetailView
)

urlpatterns = [
    # URLs for the original SynchronizedData model
    path('data/', DataHandlerView.as_view(), name='data-list-create'),
    path('data/<str:source_id>/', DataHandlerView.as_view(), name='data-detail'),

    # URLs for the new TestObservationReport model
    path('reports/', TestObservationReportListCreateView.as_view(), name='report-list-create'),
    path('reports/<int:pk>/', TestObservationReportDetailView.as_view(), name='report-detail'),
]
