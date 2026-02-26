from django.contrib import admin
from .models import ImportLog


@admin.register(ImportLog)
class ImportLogAdmin(admin.ModelAdmin):
    list_display = ['filename', 'fiscal_year', 'status', 'records_imported', 'records_skipped', 'started_at', 'completed_at']
    list_filter = ['status', 'fiscal_year']
    readonly_fields = ['started_at', 'completed_at']
