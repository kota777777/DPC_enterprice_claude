"""
施設別MDC比率.xlsx importer.

Single-year, 23 columns:
  Col 0: 告示番号
  Col 1: 通番
  Col 2: 施設名
  Col 3-20: MDC01-MDC18 比率
  Col 21: 全体件数
  Col 22: 全体

Header: 2 rows, row 2 has MDC codes. Data from row 3.
"""
import openpyxl
import logging
from django.db import transaction
from apps.facilities.models import Hospital, HospitalMDCRatio, FiscalYear
from apps.import_data.importers.base import safe_str, safe_float

logger = logging.getLogger(__name__)

FILENAME = '施設別MDC比率.xlsx'
MDC_CODES = [f'MDC{str(i).zfill(2)}' for i in range(1, 19)]  # MDC01-MDC18
MDC_COL_START = 3  # 0-based column index for MDC01


def run(storage_backend, year: int, stdout=None) -> dict:
    def log(msg):
        logger.info(msg)
        if stdout:
            stdout.write(msg)

    if not storage_backend.file_exists(FILENAME, year):
        raise FileNotFoundError(f"{FILENAME} not found for year {year}")

    fiscal_year = FiscalYear.objects.get(year=year)
    hospitals = {h.notice_number: h for h in Hospital.objects.filter(fiscal_year=fiscal_year)}

    file_obj = storage_backend.open_file(FILENAME, year)
    wb = openpyxl.load_workbook(file_obj, read_only=True, data_only=True)
    ws = wb.active

    imported = skipped = errors = 0
    batch = []

    with transaction.atomic():
        HospitalMDCRatio.objects.filter(hospital__fiscal_year=fiscal_year).delete()

        for row_idx, row in enumerate(ws.iter_rows(min_row=3, values_only=True), start=3):
            if not row or not safe_str(row[0]):
                continue
            notice = safe_str(row[0])
            hospital = hospitals.get(notice)
            if not hospital:
                skipped += 1
                continue
            try:
                for i, mdc_code in enumerate(MDC_CODES):
                    col_idx = MDC_COL_START + i
                    if col_idx < len(row):
                        ratio = safe_float(row[col_idx])
                        if ratio is not None:
                            batch.append(HospitalMDCRatio(
                                hospital=hospital,
                                mdc_code=mdc_code,
                                ratio=ratio,
                            ))
                imported += 1

                if len(batch) >= 2000:
                    HospitalMDCRatio.objects.bulk_create(batch, ignore_conflicts=True)
                    batch.clear()

            except Exception as e:
                logger.error(f"Row {row_idx}: {e}")
                errors += 1

        if batch:
            HospitalMDCRatio.objects.bulk_create(batch, ignore_conflicts=True)

    wb.close()
    log(f"MDCRatio: imported={imported} facilities, skipped={skipped}, errors={errors}")
    return {'imported': imported, 'skipped': skipped, 'errors': errors}
