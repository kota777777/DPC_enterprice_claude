from django.contrib import admin
from .models import (
    DiagnosisGroupLOS, MedicalAreaMDCPatients,
    DiagnosisGroupSummary, MDCSurgerySummary,
    MDCProcedure1Summary, MDCProcedure2Summary
)


@admin.register(DiagnosisGroupLOS)
class DiagnosisGroupLOSAdmin(admin.ModelAdmin):
    list_display = ['diagnosis_code', 'hospital_category', 'fiscal_year', 'count', 'mean']
    list_filter = ['fiscal_year', 'hospital_category']
    search_fields = ['diagnosis_code']


@admin.register(MDCSurgerySummary)
class MDCSurgerySummaryAdmin(admin.ModelAdmin):
    list_display = ['mdc_code', 'disease_code', 'surgery_code', 'fiscal_year', 'count', 'mean_los']
    list_filter = ['fiscal_year', 'mdc_code']
    search_fields = ['disease_code', 'surgery_code']
