from django.db import models


class ImportLog(models.Model):
    """Log of each import operation."""
    STATUS_CHOICES = [
        ('started', '開始'),
        ('success', '成功'),
        ('failed', '失敗'),
        ('partial', '部分成功'),
    ]

    filename = models.CharField(max_length=200)
    fiscal_year = models.IntegerField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='started')
    records_imported = models.IntegerField(default=0)
    records_skipped = models.IntegerField(default=0)
    error_message = models.TextField(blank=True)
    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-started_at']
        verbose_name = 'インポートログ'

    def __str__(self):
        return f"{self.filename} ({self.fiscal_year}) - {self.status}"
