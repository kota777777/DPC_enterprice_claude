from django.contrib import admin
from .models import (
    FiscalYear, Hospital, HospitalLOS, HospitalEmergency,
    HospitalReferral, HospitalMDCRatio, HospitalReadmission,
    HospitalGenericDrug, HospitalSOFA, HospitalSeverity,
    HospitalFIM, HospitalCareLevel, HospitalMDCCount
)


@admin.register(FiscalYear)
class FiscalYearAdmin(admin.ModelAdmin):
    list_display = ['year', 'label']


@admin.register(Hospital)
class HospitalAdmin(admin.ModelAdmin):
    list_display = ['notice_number', 'name', 'prefecture', 'hospital_type', 'dpc_beds', 'total_beds', 'fiscal_year']
    list_filter = ['fiscal_year', 'prefecture', 'hospital_type']
    search_fields = ['name', 'notice_number', 'prefecture']
    raw_id_fields = ['next_year_hospital']


@admin.register(HospitalLOS)
class HospitalLOSAdmin(admin.ModelAdmin):
    list_display = ['hospital', 'count', 'mean', 'p50']
    raw_id_fields = ['hospital']


@admin.register(HospitalGenericDrug)
class HospitalGenericDrugAdmin(admin.ModelAdmin):
    list_display = ['hospital', 'generic_ratio']
    raw_id_fields = ['hospital']
