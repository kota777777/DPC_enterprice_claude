"""
在院日数の状況.xlsx importer.

File structure (43 columns total):
  Col 0: 告示番号
  Col 1: 通番
  Col 2: 施設名
  Then 5 year blocks × 8 columns = 40 columns:
    offset+0: 件数 (count)
    offset+1: 平均値 (mean)
    offset+2: 変動係数 (cv)
    offset+3: 最小値 (min)
    offset+4: P25
    offset+5: P50
    offset+6: P75
    offset+7: 最大値 (max)

Header rows: 3 rows (year labels / sub-headers / percentile labels)
Data starts at row 4 (1-based)
"""
import openpyxl
import logging
from django.db import transaction
from apps.facilities.models import Hospital, HospitalLOS
from apps.import_data.importers.base import safe_str, safe_int, safe_float
from apps.common.constants import LOS_YEAR_OFFSETS

logger = logging.getLogger(__name__)

FILENAME = '在院日数の状況.xlsx'


def run(storage_backend, year: int, stdout=None) -> dict:
    """Import LOS data for one year from the cross-year file."""
    def log(msg):
        logger.info(msg)
        if stdout:
            stdout.write(msg)

    if not storage_backend.file_exists(FILENAME, year):
        raise FileNotFoundError(f"{FILENAME} not found for year {year}")

    # The file contains all 5 years — we still load from the year's folder
    # but the file has cross-year data. We import only the requested year's columns.
    offset = LOS_YEAR_OFFSETS.get(year)
    if offset is None:
        raise ValueError(f"No LOS offset defined for year {year}")

    file_obj = storage_backend.open_file(FILENAME, year)
    wb = openpyxl.load_workbook(file_obj, read_only=True, data_only=True)
    ws = wb.active

    # Build notice_number -> Hospital lookup for this year
    from apps.facilities.models import FiscalYear
    try:
        fiscal_year = FiscalYear.objects.get(year=year)
    except FiscalYear.DoesNotExist:
        raise ValueError(f"FiscalYear {year} not found. Run import_facilities first.")

    hospitals = {
        h.notice_number: h
        for h in Hospital.objects.filter(fiscal_year=fiscal_year)
    }
    log(f"Loaded {len(hospitals)} hospitals for {year}")

    imported = 0
    skipped = 0
    errors = 0
    batch = []

    with transaction.atomic():
        HospitalLOS.objects.filter(hospital__fiscal_year=fiscal_year).delete()

        for row_idx, row in enumerate(ws.iter_rows(min_row=4, values_only=True), start=4):
            if not row or not safe_str(row[0]):
                continue

            notice_number = safe_str(row[0])
            hospital = hospitals.get(notice_number)
            if not hospital:
                skipped += 1
                continue

            try:
                los = HospitalLOS(
                    hospital=hospital,
                    count=safe_int(row[offset]),
                    mean=safe_float(row[offset + 1]),
                    cv=safe_float(row[offset + 2]),
                    min_val=safe_int(row[offset + 3]),
                    p25=safe_int(row[offset + 4]),
                    p50=safe_int(row[offset + 5]),
                    p75=safe_int(row[offset + 6]),
                    max_val=safe_int(row[offset + 7]),
                )
                batch.append(los)
                imported += 1

                if len(batch) >= 1000:
                    HospitalLOS.objects.bulk_create(batch, ignore_conflicts=True)
                    log(f"  Inserted batch, total so far: {imported}")
                    batch.clear()

            except Exception as e:
                logger.error(f"Error at row {row_idx}: {e}")
                errors += 1

        if batch:
            HospitalLOS.objects.bulk_create(batch, ignore_conflicts=True)

    wb.close()
    log(f"Done: imported={imported}, skipped={skipped}, errors={errors}")
    return {'imported': imported, 'skipped': skipped, 'errors': errors}
