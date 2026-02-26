"""
import_all: Import all available data files for a given year.

Usage:
  python manage.py import_all --year 2023
  python manage.py import_all --year 2023 --file 救急医療入院.xlsx
  python manage.py import_all --all-years
"""
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from apps.common.storage import LocalExcelStorage
from apps.common.constants import YEAR_DIR_MAP, R4_ONLY_FILES
from apps.import_data.models import ImportLog
from apps.import_data.importers import (
    facilities_importer,
    los_importer,
    emergency_importer,
    generic_drug_importer,
    mdc_ratio_importer,
    referral_importer,
)


def should_import(filename: str, year: int) -> bool:
    """Check if this file should be imported for the given year."""
    if filename in R4_ONLY_FILES and year < 2022:
        return False
    return True


IMPORTERS = [
    ('施設概要表.xlsx', facilities_importer.run),
    ('在院日数の状況.xlsx', los_importer.run),
    ('救急医療入院.xlsx', emergency_importer.run),
    ('後発医薬品の使用状況.xlsx', generic_drug_importer.run),
    ('施設別MDC比率.xlsx', mdc_ratio_importer.run),
    ('他院よりの紹介の有無.xlsx', referral_importer.run),
]


class Command(BaseCommand):
    help = '全データファイルをインポートします'

    def add_arguments(self, parser):
        parser.add_argument('--year', type=int, help='対象年度')
        parser.add_argument('--all-years', action='store_true', help='全年度')
        parser.add_argument('--file', type=str, help='特定ファイルのみ')

    def handle(self, *args, **options):
        storage = LocalExcelStorage()
        years = list(YEAR_DIR_MAP.keys()) if options['all_years'] else [options['year']]

        if not years[0]:
            raise CommandError("--year または --all-years を指定してください")

        target_file = options.get('file')
        importers_to_run = [
            (fn, fn_import) for fn, fn_import in IMPORTERS
            if not target_file or fn == target_file
        ]

        for year in years:
            self.stdout.write(f"\n{'='*50}")
            self.stdout.write(f"年度: {year}")
            self.stdout.write('='*50)

            for filename, importer_fn in importers_to_run:
                if not should_import(filename, year):
                    self.stdout.write(f"  スキップ: {filename} (年度制限)")
                    continue

                if not storage.file_exists(filename, year):
                    self.stdout.write(f"  ファイル未存在: {filename}")
                    continue

                log = ImportLog.objects.create(filename=filename, fiscal_year=year)
                self.stdout.write(f"  インポート: {filename}")

                try:
                    result = importer_fn(storage, year, stdout=self.stdout)
                    log.status = 'success'
                    log.records_imported = result.get('imported', 0)
                    log.records_skipped = result.get('skipped', 0)
                    log.completed_at = timezone.now()
                    log.save()
                    self.stdout.write(self.style.SUCCESS(
                        f"    → 成功: {result.get('imported', 0)}件"
                    ))
                except Exception as e:
                    log.status = 'failed'
                    log.error_message = str(e)
                    log.completed_at = timezone.now()
                    log.save()
                    self.stdout.write(self.style.ERROR(f"    → エラー: {e}"))

        self.stdout.write(self.style.SUCCESS("\n全インポート完了"))
