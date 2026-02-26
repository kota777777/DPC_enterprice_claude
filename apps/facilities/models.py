from django.db import models


class FiscalYear(models.Model):
    year = models.IntegerField(unique=True)     # 2019-2023
    label = models.CharField(max_length=20)     # '令和元年度'

    class Meta:
        ordering = ['year']

    def __str__(self):
        return self.label


class Hospital(models.Model):
    notice_number = models.CharField(max_length=20, db_index=True)   # 告示番号 (str型必須)
    serial_number = models.CharField(max_length=20)                   # 通番
    fiscal_year = models.ForeignKey(FiscalYear, on_delete=models.CASCADE, related_name='hospitals')
    prefecture = models.CharField(max_length=10)
    name = models.CharField(max_length=200)
    hospital_type = models.CharField(max_length=100, blank=True)
    dpc_beds = models.IntegerField(null=True, blank=True)
    dpc_ward_basic_fee = models.CharField(max_length=50, blank=True)
    dpc_bed_ratio = models.FloatField(null=True, blank=True)          # DPC算定病床割合
    rehab_beds = models.IntegerField(null=True, blank=True)           # リハビリテーション病棟
    home_care_beds = models.IntegerField(null=True, blank=True)       # 在宅医療病棟
    mental_beds = models.IntegerField(null=True, blank=True)          # 精神病棟
    other_beds = models.IntegerField(null=True, blank=True)           # その他病棟
    special_care_beds = models.IntegerField(null=True, blank=True)    # 特別療養環境病棟
    total_beds = models.IntegerField(null=True, blank=True)           # 病床数合計
    survey_target_count = models.IntegerField(null=True, blank=True)  # 令和5年度調査対象数

    # 経年リンク: notice_number が同じなら翌年度施設へ
    next_year_hospital = models.ForeignKey(
        'self', null=True, blank=True,
        on_delete=models.SET_NULL,
        related_name='prev_year_hospital_set'
    )

    class Meta:
        unique_together = [('notice_number', 'fiscal_year')]
        ordering = ['notice_number']
        indexes = [
            models.Index(fields=['prefecture', 'fiscal_year']),
            models.Index(fields=['hospital_type', 'fiscal_year']),
        ]

    def __str__(self):
        return f"{self.name} ({self.fiscal_year.label})"


class HospitalLOS(models.Model):
    """在院日数の状況 — per hospital per year (already embedded in Hospital FK)."""
    hospital = models.OneToOneField(Hospital, on_delete=models.CASCADE, related_name='los')
    # All beds combined (一般病棟のみのデータ)
    count = models.IntegerField(null=True, blank=True)
    mean = models.FloatField(null=True, blank=True)
    cv = models.FloatField(null=True, blank=True)
    min_val = models.IntegerField(null=True, blank=True)
    p25 = models.IntegerField(null=True, blank=True)
    p50 = models.IntegerField(null=True, blank=True)
    p75 = models.IntegerField(null=True, blank=True)
    max_val = models.IntegerField(null=True, blank=True)

    class Meta:
        verbose_name = '在院日数'


class HospitalEmergency(models.Model):
    """救急医療入院."""
    hospital = models.OneToOneField(Hospital, on_delete=models.CASCADE, related_name='emergency')
    emergency_count = models.IntegerField(null=True, blank=True)        # 救急医療入院件数
    emergency_ratio = models.FloatField(null=True, blank=True)          # 救急医療入院割合
    emergency_ambulance = models.IntegerField(null=True, blank=True)    # 救急車搬送件数
    ambulance_ratio = models.FloatField(null=True, blank=True)          # 救急車搬送割合
    total_count = models.IntegerField(null=True, blank=True)            # 総入院件数

    class Meta:
        verbose_name = '救急医療入院'


class HospitalReferral(models.Model):
    """他院よりの紹介の有無."""
    hospital = models.OneToOneField(Hospital, on_delete=models.CASCADE, related_name='referral')
    referral_count = models.IntegerField(null=True, blank=True)
    referral_ratio = models.FloatField(null=True, blank=True)
    total_count = models.IntegerField(null=True, blank=True)

    class Meta:
        verbose_name = '紹介'


class HospitalMDCRatio(models.Model):
    """施設別MDC比率."""
    hospital = models.ForeignKey(Hospital, on_delete=models.CASCADE, related_name='mdc_ratios')
    mdc_code = models.CharField(max_length=5)   # 'MDC01' etc.
    ratio = models.FloatField(null=True, blank=True)
    count = models.IntegerField(null=True, blank=True)

    class Meta:
        unique_together = [('hospital', 'mdc_code')]
        verbose_name = 'MDC比率'


class HospitalReadmission(models.Model):
    """再入院の状況."""
    hospital = models.OneToOneField(Hospital, on_delete=models.CASCADE, related_name='readmission')
    readmission_count = models.IntegerField(null=True, blank=True)
    readmission_ratio = models.FloatField(null=True, blank=True)
    total_count = models.IntegerField(null=True, blank=True)

    class Meta:
        verbose_name = '再入院'


class HospitalGenericDrug(models.Model):
    """後発医薬品の使用状況."""
    hospital = models.OneToOneField(Hospital, on_delete=models.CASCADE, related_name='generic_drug')
    generic_ratio = models.FloatField(null=True, blank=True)            # 後発医薬品使用割合
    antibiotic_count = models.IntegerField(null=True, blank=True)       # 特定抗菌薬件数
    antibiotic_ratio = models.FloatField(null=True, blank=True)         # 特定抗菌薬割合

    class Meta:
        verbose_name = '後発医薬品'


class HospitalSOFA(models.Model):
    """SOFAスコアの入力状況 (R4以降)."""
    hospital = models.OneToOneField(Hospital, on_delete=models.CASCADE, related_name='sofa')
    sofa_input_count = models.IntegerField(null=True, blank=True)
    sofa_input_ratio = models.FloatField(null=True, blank=True)
    sofa_target_count = models.IntegerField(null=True, blank=True)

    class Meta:
        verbose_name = 'SOFA'


class HospitalSeverity(models.Model):
    """重症度等の入力状況 (R4以降)."""
    hospital = models.OneToOneField(Hospital, on_delete=models.CASCADE, related_name='severity')
    severity_a_count = models.IntegerField(null=True, blank=True)
    severity_b_count = models.IntegerField(null=True, blank=True)
    severity_input_ratio = models.FloatField(null=True, blank=True)

    class Meta:
        verbose_name = '重症度'


class HospitalFIM(models.Model):
    """FIMの入力状況."""
    hospital = models.OneToOneField(Hospital, on_delete=models.CASCADE, related_name='fim')
    fim_input_count = models.IntegerField(null=True, blank=True)
    fim_input_ratio = models.FloatField(null=True, blank=True)
    fim_target_count = models.IntegerField(null=True, blank=True)

    class Meta:
        verbose_name = 'FIM'


class HospitalCareLevel(models.Model):
    """要介護度の入力状況."""
    hospital = models.OneToOneField(Hospital, on_delete=models.CASCADE, related_name='care_level')
    care_input_count = models.IntegerField(null=True, blank=True)
    care_input_ratio = models.FloatField(null=True, blank=True)
    care_target_count = models.IntegerField(null=True, blank=True)

    class Meta:
        verbose_name = '要介護度'


class HospitalMDCCount(models.Model):
    """MDC別医療機関別件数（割合）."""
    hospital = models.ForeignKey(Hospital, on_delete=models.CASCADE, related_name='mdc_counts')
    mdc_code = models.CharField(max_length=5)
    count = models.IntegerField(null=True, blank=True)
    ratio = models.FloatField(null=True, blank=True)

    class Meta:
        unique_together = [('hospital', 'mdc_code')]
        verbose_name = 'MDC件数'


class HospitalMDCSurgery(models.Model):
    """疾患別手術別集計（施設別）."""
    hospital = models.ForeignKey(Hospital, on_delete=models.CASCADE,
                                 related_name='mdc_surgeries')
    mdc_code = models.CharField(max_length=2)       # '01'–'18'
    disease_code = models.CharField(max_length=20)  # 診断群分類コード
    surgery_code = models.CharField(max_length=30)  # 手術コード
    count = models.IntegerField(null=True)
    mean_los = models.FloatField(null=True)

    class Meta:
        unique_together = [('hospital', 'mdc_code', 'disease_code', 'surgery_code')]
        indexes = [models.Index(fields=['hospital', 'mdc_code'])]
        verbose_name = '疾患別手術別集計'


class HospitalMDCProcedure1(models.Model):
    """疾患別手術有無別処置1有無別集計（施設別）."""
    hospital = models.ForeignKey(Hospital, on_delete=models.CASCADE,
                                 related_name='mdc_procedures1')
    mdc_code = models.CharField(max_length=2)
    disease_code = models.CharField(max_length=20)
    surgery_flag = models.CharField(max_length=10)    # '手術あり' / '手術なし'
    procedure1_flag = models.CharField(max_length=10) # '処置1あり' / '処置1なし'
    count = models.IntegerField(null=True)
    mean_los = models.FloatField(null=True)

    class Meta:
        unique_together = [('hospital', 'mdc_code', 'disease_code',
                            'surgery_flag', 'procedure1_flag')]
        indexes = [models.Index(fields=['hospital', 'mdc_code'])]
        verbose_name = '疾患別処置1集計'


class HospitalMDCProcedure2(models.Model):
    """疾患別手術有無別処置2有無別集計（施設別）."""
    hospital = models.ForeignKey(Hospital, on_delete=models.CASCADE,
                                 related_name='mdc_procedures2')
    mdc_code = models.CharField(max_length=2)
    disease_code = models.CharField(max_length=20)
    surgery_flag = models.CharField(max_length=10)
    procedure2_flag = models.CharField(max_length=10) # '処置2あり' / '処置2なし'
    count = models.IntegerField(null=True)
    mean_los = models.FloatField(null=True)

    class Meta:
        unique_together = [('hospital', 'mdc_code', 'disease_code',
                            'surgery_flag', 'procedure2_flag')]
        indexes = [models.Index(fields=['hospital', 'mdc_code'])]
        verbose_name = '疾患別処置2集計'
