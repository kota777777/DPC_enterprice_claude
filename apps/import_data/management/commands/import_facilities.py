from django.core.management.base import BaseCommand, CommandError
from apps.common.storage import LocalExcelStorage
from apps.common.constants import YEAR_DIR_MAP
from apps.import_data.importers import facilities_importer


class Command(BaseCommand):
    help = '施設概要表.xlsxをインポートします'

    def add_arguments(self, parser):
        parser.add_argument('--year', type=int, required=True,
                            help='インポート対象年度 (2019-2023)')
        parser.add_argument('--all-years', action='store_true',
                            help='全年度インポート')

    def handle(self, *args, **options):
        storage = LocalExcelStorage()
        years = list(YEAR_DIR_MAP.keys()) if options['all_years'] else [options['year']]

        for year in years:
            if year not in YEAR_DIR_MAP:
                raise CommandError(f"Invalid year: {year}. Valid: {list(YEAR_DIR_MAP.keys())}")

            self.stdout.write(f"\n=== {year}年度 施設概要表インポート開始 ===")
            try:
                result = facilities_importer.run(storage, year, stdout=self.stdout)
                self.stdout.write(self.style.SUCCESS(
                    f"完了: インポート={result['imported']}, スキップ={result['skipped']}, エラー={result['errors']}"
                ))
            except FileNotFoundError as e:
                self.stdout.write(self.style.ERROR(str(e)))
            except Exception as e:
                self.stdout.write(self.style.ERROR(f"エラー: {e}"))
                raise
