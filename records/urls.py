from django.urls import path
from . import views

urlpatterns = [
    path('sync/', views.sync_data, name='sync_data'),
    path('patient/add/', views.add_patient, name='add_patient'),
    path('patient/list/', views.patient_list, name='patient_list'),
    path('patient/<str:patient_id>/', views.patient_detail, name='patient_detail'),
    path('patient/<str:patient_id>/edit/', views.patient_edit, name='patient_edit'),
    path('appointment/add/', views.add_appointment, name='add_appointment'),
    path('appointment/list/', views.appointment_list, name='appointment_list'),
    path('medical-record/add/', views.add_medical_record, name='add_medical_record'),
    path('medical-record/list/', views.medical_record_list, name='medical_record_list'),
    path('prescription/add/', views.add_prescription, name='add_prescription'),
    path('prescription/list/', views.prescription_list, name='prescription_list'),
    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('search/', views.search_results, name='search_results'),
    path('reports/', views.reports_dashboard, name='reports_dashboard'),
    path('reports/patient-census/', views.patient_census_report, name='patient_census_report'),
    path('reports/appointments/', views.appointment_report, name='appointment_report'),
    path('reports/doctor-productivity/', views.doctor_productivity_report, name='doctor_productivity_report'),
    path('reports/registration-trends/', views.registration_trend_report, name='registration_trend_report'),
]