from django.db import models
from apps.facilities.models import FiscalYear


class DiagnosisGroupLOS(models.Model):
    """診断群分類別在院日数 (非施設別)."""
    fiscal_year = models.ForeignKey(FiscalYear, on_delete=models.CASCADE, related_name='diagnosis_group_los')
    diagnosis_code = models.CharField(max_length=20, db_index=True)   # 診断群コード
    hospital_category = models.CharField(max_length=50, blank=True)   # 施設類型
    count = models.IntegerField(null=True, blank=True)
    mean = models.FloatField(null=True, blank=True)
    cv = models.FloatField(null=True, blank=True)
    min_val = models.IntegerField(null=True, blank=True)
    p25 = models.IntegerField(null=True, blank=True)
    p50 = models.IntegerField(null=True, blank=True)
    p75 = models.IntegerField(null=True, blank=True)
    max_val = models.IntegerField(null=True, blank=True)
    # Theoretical LOS from the table
    theoretical_los = models.FloatField(null=True, blank=True)

    class Meta:
        unique_together = [('fiscal_year', 'diagnosis_code', 'hospital_category')]
        verbose_name = '診断群分類別在院日数'


class MedicalAreaMDCPatients(models.Model):
    """医療圏別MDC患者数."""
    fiscal_year = models.ForeignKey(FiscalYear, on_delete=models.CASCADE, related_name='medical_area_mdc')
    area_type = models.CharField(max_length=10)      # '二次' or '三次'
    area_code = models.CharField(max_length=10, db_index=True)
    area_name = models.CharField(max_length=100)
    mdc_code = models.CharField(max_length=5)
    count = models.IntegerField(null=True, blank=True)
    ratio = models.FloatField(null=True, blank=True)

    class Meta:
        unique_together = [('fiscal_year', 'area_code', 'mdc_code', 'area_type')]
        verbose_name = '医療圏別MDC患者数'


class DiagnosisGroupSummary(models.Model):
    """診断群分類毎の集計."""
    fiscal_year = models.ForeignKey(FiscalYear, on_delete=models.CASCADE, related_name='diagnosis_summaries')
    sheet_name = models.CharField(max_length=100)     # シート名
    diagnosis_code = models.CharField(max_length=20, db_index=True)
    diagnosis_name = models.CharField(max_length=200, blank=True)
    count = models.IntegerField(null=True, blank=True)
    mean_los = models.FloatField(null=True, blank=True)
    discharge_home_ratio = models.FloatField(null=True, blank=True)  # 自宅退院割合

    class Meta:
        unique_together = [('fiscal_year', 'sheet_name', 'diagnosis_code')]
        verbose_name = '診断群分類集計'


class MDCSurgerySummary(models.Model):
    """疾患別手術別集計 (MDC01-18)."""
    fiscal_year = models.ForeignKey(FiscalYear, on_delete=models.CASCADE, related_name='mdc_surgery_summaries')
    mdc_code = models.CharField(max_length=5, db_index=True)          # 'MDC01' etc.
    disease_code = models.CharField(max_length=20, db_index=True)     # 疾患コード
    disease_name = models.CharField(max_length=200, blank=True)
    surgery_code = models.CharField(max_length=20)                    # 手術コード
    surgery_name = models.CharField(max_length=200, blank=True)
    count = models.IntegerField(null=True, blank=True)
    mean_los = models.FloatField(null=True, blank=True)

    class Meta:
        unique_together = [('fiscal_year', 'mdc_code', 'disease_code', 'surgery_code')]
        indexes = [
            models.Index(fields=['mdc_code', 'fiscal_year']),
        ]
        verbose_name = 'MDC手術別集計'


class MDCProcedure1Summary(models.Model):
    """疾患別手術有無別処置1有無別集計."""
    fiscal_year = models.ForeignKey(FiscalYear, on_delete=models.CASCADE, related_name='mdc_procedure1_summaries')
    mdc_code = models.CharField(max_length=5, db_index=True)
    disease_code = models.CharField(max_length=20, db_index=True)
    disease_name = models.CharField(max_length=200, blank=True)
    has_surgery = models.BooleanField()
    has_procedure = models.BooleanField()
    count = models.IntegerField(null=True, blank=True)
    mean_los = models.FloatField(null=True, blank=True)

    class Meta:
        unique_together = [('fiscal_year', 'mdc_code', 'disease_code', 'has_surgery', 'has_procedure')]
        verbose_name = 'MDC処置1集計'


class MDCProcedure2Summary(models.Model):
    """疾患別手術有無別処置2有無別集計."""
    fiscal_year = models.ForeignKey(FiscalYear, on_delete=models.CASCADE, related_name='mdc_procedure2_summaries')
    mdc_code = models.CharField(max_length=5, db_index=True)
    disease_code = models.CharField(max_length=20, db_index=True)
    disease_name = models.CharField(max_length=200, blank=True)
    has_surgery = models.BooleanField()
    has_procedure = models.BooleanField()
    count = models.IntegerField(null=True, blank=True)
    mean_los = models.FloatField(null=True, blank=True)

    class Meta:
        unique_together = [('fiscal_year', 'mdc_code', 'disease_code', 'has_surgery', 'has_procedure')]
        verbose_name = 'MDC処置2集計'
