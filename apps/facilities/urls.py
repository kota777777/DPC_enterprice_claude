from django.urls import path
from . import views

app_name = 'facilities'

urlpatterns = [
    path('', views.HospitalListView.as_view(), name='list'),
    path('search/', views.HospitalSearchView.as_view(), name='hospital_search'),
    path('compare/', views.HospitalCompareView.as_view(), name='hospital_compare'),
    path('compare/data/', views.HospitalCompareDataView.as_view(), name='hospital_compare_data'),
    path('export/', views.HospitalExportView.as_view(), name='export'),
    path('<int:pk>/', views.HospitalDetailView.as_view(), name='detail'),
]
