"""
救急医療入院.xlsx importer.

Cross-year file (23 columns):
  Col 0: 告示番号
  Col 1: 通番
  Col 2: 施設名
  Col 3-7:  予定外緊急入院割合 (R1-R5)
  Col 8-12: 救急車搬送割合 (R1-R5)
  Col 13+:  その他

Header: 2 rows, data from row 3.
"""
import openpyxl
import logging
from django.db import transaction
from apps.facilities.models import Hospital, HospitalEmergency, FiscalYear
from apps.import_data.importers.base import safe_str, safe_float

logger = logging.getLogger(__name__)

FILENAME = '救急医療入院.xlsx'

EMERGENCY_OFFSETS = {2019: 3, 2020: 4, 2021: 5, 2022: 6, 2023: 7}
AMBULANCE_OFFSETS = {2019: 8, 2020: 9, 2021: 10, 2022: 11, 2023: 12}


def run(storage_backend, year: int, stdout=None) -> dict:
    def log(msg):
        logger.info(msg)
        if stdout:
            stdout.write(msg)

    if not storage_backend.file_exists(FILENAME, year):
        raise FileNotFoundError(f"{FILENAME} not found for year {year}")

    em_offset = EMERGENCY_OFFSETS[year]
    am_offset = AMBULANCE_OFFSETS[year]

    fiscal_year = FiscalYear.objects.get(year=year)
    hospitals = {h.notice_number: h for h in Hospital.objects.filter(fiscal_year=fiscal_year)}

    file_obj = storage_backend.open_file(FILENAME, year)
    wb = openpyxl.load_workbook(file_obj, read_only=True, data_only=True)
    ws = wb.active

    imported = skipped = errors = 0
    batch = []

    with transaction.atomic():
        HospitalEmergency.objects.filter(hospital__fiscal_year=fiscal_year).delete()

        for row_idx, row in enumerate(ws.iter_rows(min_row=3, values_only=True), start=3):
            if not row or not safe_str(row[0]):
                continue
            notice = safe_str(row[0])
            hospital = hospitals.get(notice)
            if not hospital:
                skipped += 1
                continue
            try:
                batch.append(HospitalEmergency(
                    hospital=hospital,
                    emergency_ratio=safe_float(row[em_offset]),
                    ambulance_ratio=safe_float(row[am_offset]),
                ))
                imported += 1
                if len(batch) >= 1000:
                    HospitalEmergency.objects.bulk_create(batch, ignore_conflicts=True)
                    batch.clear()
            except Exception as e:
                logger.error(f"Row {row_idx}: {e}")
                errors += 1

        if batch:
            HospitalEmergency.objects.bulk_create(batch, ignore_conflicts=True)

    wb.close()
    log(f"Emergency: imported={imported}, skipped={skipped}, errors={errors}")
    return {'imported': imported, 'skipped': skipped, 'errors': errors}
