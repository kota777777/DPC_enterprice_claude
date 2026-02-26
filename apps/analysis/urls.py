from django.urls import path
from . import views

app_name = 'analysis'

urlpatterns = [
    path('los/', views.LOSAnalysisView.as_view(), name='los'),
    path('los/data/', views.LOSChartDataView.as_view(), name='los-data'),
    path('los/export/', views.LOSExportView.as_view(), name='los-export'),
    path('emergency/', views.EmergencyAnalysisView.as_view(), name='emergency'),
    path('emergency/data/', views.EmergencyChartDataView.as_view(), name='emergency-data'),
    path('mdc/', views.MDCAnalysisView.as_view(), name='mdc'),
    path('mdc/data/', views.MDCChartDataView.as_view(), name='mdc-data'),
    path('mdc-detail/', views.MDCDetailAnalysisView.as_view(), name='mdc-detail'),
    path('drugs/', views.DrugsAnalysisView.as_view(), name='drugs'),
    path('drugs/data/', views.DrugsChartDataView.as_view(), name='drugs-data'),
    path('sofa/', views.SOFAAnalysisView.as_view(), name='sofa'),
    path('sofa/data/', views.SOFAChartDataView.as_view(), name='sofa-data'),
    path('diagnosis-group/', views.DiagnosisGroupAnalysisView.as_view(), name='diagnosis-group'),
    path('medical-area/', views.MedicalAreaAnalysisView.as_view(), name='medical-area'),
]
