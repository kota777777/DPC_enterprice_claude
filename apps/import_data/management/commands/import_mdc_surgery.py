"""
Management command to import 疾患別手術別集計 / 処置1 / 処置2 data.

Usage:
  python manage.py import_mdc_surgery --year 2023
  python manage.py import_mdc_surgery --year 2023 --mdc 01
  python manage.py import_mdc_surgery --year 2023 --type surgery
  python manage.py import_mdc_surgery --year 2023 --type procedure1
  python manage.py import_mdc_surgery --year 2023 --type procedure2
  python manage.py import_mdc_surgery --all-years
"""
from django.core.management.base import BaseCommand
from apps.common.constants import YEAR_DIR_MAP
from apps.common.storage import get_storage_backend
from apps.import_data.importers import mdc_surgery_importer


class Command(BaseCommand):
    help = '疾患別手術別集計・処置1・処置2をインポートします'

    def add_arguments(self, parser):
        group = parser.add_mutually_exclusive_group(required=True)
        group.add_argument('--year', type=int, choices=list(YEAR_DIR_MAP.keys()),
                           help='対象年度 (例: 2023)')
        group.add_argument('--all-years', action='store_true',
                           help='全年度インポート')
        parser.add_argument('--mdc', type=str, default=None,
                            help='特定MDCのみ (例: 01, 02)')
        parser.add_argument('--type', dest='import_type', default=None,
                            choices=['surgery', 'procedure1', 'procedure2'],
                            help='インポート種別 (デフォルト: 全て)')

    def handle(self, *args, **options):
        storage = get_storage_backend()

        years = list(YEAR_DIR_MAP.keys()) if options['all_years'] else [options['year']]

        mdc_list = None
        if options['mdc']:
            mdc_code = options['mdc'].zfill(2)
            mdc_list = [mdc_code]

        import_types = None
        if options['import_type']:
            import_types = [options['import_type']]

        for year in years:
            self.stdout.write(self.style.MIGRATE_HEADING(
                f'\n=== Year {year} ==='
            ))
            try:
                result = mdc_surgery_importer.run(
                    storage_backend=storage,
                    year=year,
                    mdc_list=mdc_list,
                    import_types=import_types,
                    stdout=self.stdout,
                )
                self.stdout.write(self.style.SUCCESS(
                    f'Year {year} 完了: imported={result["imported"]}, '
                    f'skipped={result["skipped"]}, errors={result["errors"]}'
                ))
            except Exception as e:
                self.stderr.write(self.style.ERROR(f'Year {year} エラー: {e}'))
                raise
