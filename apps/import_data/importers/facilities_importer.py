"""
施設概要表.xlsx importer.

Column layout (0-based, confirmed from actual file):
  0: 告示番号
  1: 通番
  2: 施設番号（都道府県コード+施設連番）
  3: 都道府県
  4: 施設名
  5: 医療機関類型
  6: DPC算定病床数
  7: DPC算定病床の入院基本料
  8: DPC算定病床割合
  9: リハビリテーション病棟病床数
 10: 在宅医療病棟病床数
 11: 精神病棟病床数
 12: その他病棟病床数
 13: 特別療養環境病棟病床数
 14: 病床数合計
 15: 令和5年度調査対象数（注9）  ← R5 only, None for earlier years
"""
import openpyxl
import logging
from django.db import transaction
from apps.facilities.models import FiscalYear, Hospital
from apps.import_data.importers.base import safe_str, safe_int, safe_float
from apps.common.constants import YEAR_LABEL_MAP

logger = logging.getLogger(__name__)

FILENAME = '施設概要表.xlsx'


def run(storage_backend, year: int, stdout=None) -> dict:
    """
    Import hospitals from 施設概要表.xlsx for the given year.
    Returns {'imported': N, 'skipped': M, 'errors': K}
    """
    def log(msg):
        logger.info(msg)
        if stdout:
            stdout.write(msg)

    if not storage_backend.file_exists(FILENAME, year):
        raise FileNotFoundError(f"{FILENAME} not found for year {year}")

    file_obj = storage_backend.open_file(FILENAME, year)
    wb = openpyxl.load_workbook(file_obj, read_only=True, data_only=True)
    ws = wb.active

    fiscal_year, _ = FiscalYear.objects.get_or_create(
        year=year,
        defaults={'label': YEAR_LABEL_MAP[year]}
    )

    imported = 0
    skipped = 0
    errors = 0
    batch = []

    with transaction.atomic():
        # Delete existing records for this year before re-import
        Hospital.objects.filter(fiscal_year=fiscal_year).delete()
        log(f"Deleted existing records for {fiscal_year.label}")

        for row_idx, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
            if not row or not safe_str(row[0]):
                continue

            notice_number = safe_str(row[0])
            if not notice_number:
                skipped += 1
                continue

            try:
                hospital = Hospital(
                    notice_number=notice_number,
                    serial_number=safe_str(row[1]),
                    fiscal_year=fiscal_year,
                    prefecture=safe_str(row[3]) if len(row) > 3 else '',
                    name=safe_str(row[4]) if len(row) > 4 else '',
                    hospital_type=safe_str(row[5]) if len(row) > 5 else '',
                    dpc_beds=safe_int(row[6]) if len(row) > 6 else None,
                    dpc_ward_basic_fee=safe_str(row[7]) if len(row) > 7 else '',
                    dpc_bed_ratio=safe_float(row[8]) if len(row) > 8 else None,
                    rehab_beds=safe_int(row[9]) if len(row) > 9 else None,
                    home_care_beds=safe_int(row[10]) if len(row) > 10 else None,
                    mental_beds=safe_int(row[11]) if len(row) > 11 else None,
                    other_beds=safe_int(row[12]) if len(row) > 12 else None,
                    special_care_beds=safe_int(row[13]) if len(row) > 13 else None,
                    total_beds=safe_int(row[14]) if len(row) > 14 else None,
                    survey_target_count=safe_int(row[15]) if len(row) > 15 else None,
                )
                batch.append(hospital)
                imported += 1

                if len(batch) >= 500:
                    Hospital.objects.bulk_create(batch, ignore_conflicts=True)
                    log(f"  Inserted batch of {len(batch)} (total so far: {imported})")
                    batch.clear()

            except Exception as e:
                logger.error(f"Error at row {row_idx}: {e}")
                errors += 1

        if batch:
            Hospital.objects.bulk_create(batch, ignore_conflicts=True)
            log(f"  Inserted final batch of {len(batch)}")

    wb.close()
    log(f"Done: imported={imported}, skipped={skipped}, errors={errors}")
    return {'imported': imported, 'skipped': skipped, 'errors': errors}
