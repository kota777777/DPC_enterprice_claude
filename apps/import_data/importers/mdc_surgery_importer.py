"""
疾患別手術別集計 / 処置1有無別集計 / 処置2有無別集計 インポーター.

File naming (per year directory):
  疾患別手術別集計_MDC{nn}.xlsx         (nn=01–18, 143 cols, 4 header rows)
  疾患別手術有無別処置1有無別集計_MDC{nn}.xlsx  (275 cols, 5 header rows)
  疾患別手術有無別処置2有無別集計_MDC{nn}.xlsx  (291 cols, 5 header rows)

Surgery file header rows (1-indexed):
  Row 1: disease code (carry-forward for merged cells)
  Row 2: disease name (carry-forward)
  Row 3: '件数' or '在院日数' (carry-forward)
  Row 4: surgery code ('99', '97', '03', etc.)
  Data from row 5.

Procedure file header rows (1-indexed):
  Row 1: disease code (carry-forward)
  Row 2: disease name (carry-forward)
  Row 3: '件数' or '在院日数' (carry-forward)
  Row 4: surgery_flag '手術あり' / '手術なし' (carry-forward)
  Row 5: procedure flag '処置1あり'/'処置1なし' or '処置2あり'/'処置2なし'
  Data from row 6.
"""
import openpyxl
import logging
from django.db import transaction
from apps.facilities.models import (
    Hospital, FiscalYear,
    HospitalMDCSurgery, HospitalMDCProcedure1, HospitalMDCProcedure2,
)
from apps.import_data.importers.base import safe_str, safe_int, safe_float

logger = logging.getLogger(__name__)

MDC_CODES = [f'{i:02d}' for i in range(1, 19)]  # '01'–'18'
SURGERY_FILE_PREFIX = '疾患別手術別集計_MDC'
PROC1_FILE_PREFIX = '疾患別手術有無別処置1有無別集計_MDC'
PROC2_FILE_PREFIX = '疾患別手術有無別処置2有無別集計_MDC'
BATCH_SIZE = 2000


def _carry_forward(row, start_col=3):
    """Build carry-forward list from a header row (handles merged cells → None)."""
    result = list(row)
    cur = None
    for i in range(start_col, len(result)):
        if result[i] is not None:
            cur = result[i]
        result[i] = cur
    return result


def _build_surgery_col_map(ws):
    """
    Returns col_map: {col_idx: {'disease_code': str, 'surgery_code': str, 'data_type': str}}
    for surgery files (4 header rows, data from row 5).
    """
    rows = []
    for row in ws.iter_rows(min_row=1, max_row=4, values_only=True):
        rows.append(list(row))
    r1, r2, r3, r4 = rows

    # Carry-forward disease code (row 1) and data_type (row 3)
    cf_disease = _carry_forward(r1, 3)
    cf_dtype = _carry_forward(r3, 3)

    col_map = {}
    for i in range(3, len(r4)):
        surgery = safe_str(r4[i]) if i < len(r4) else ''
        disease = safe_str(cf_disease[i]) if i < len(cf_disease) else ''
        dtype = safe_str(cf_dtype[i]) if i < len(cf_dtype) else ''
        if disease and surgery and dtype in ('件数', '在院日数'):
            col_map[i] = {
                'disease_code': disease,
                'surgery_code': surgery,
                'data_type': dtype,
            }
    return col_map


def _build_procedure_col_map(ws, procedure_field):
    """
    Returns col_map for procedure files (5 header rows, data from row 6).
    procedure_field: 'procedure1_flag' or 'procedure2_flag'
    """
    rows = []
    for row in ws.iter_rows(min_row=1, max_row=5, values_only=True):
        rows.append(list(row))
    r1, r2, r3, r4, r5 = rows

    cf_disease = _carry_forward(r1, 3)
    cf_dtype = _carry_forward(r3, 3)
    cf_surgery = _carry_forward(r4, 3)

    col_map = {}
    for i in range(3, len(r5)):
        disease = safe_str(cf_disease[i]) if i < len(cf_disease) else ''
        dtype = safe_str(cf_dtype[i]) if i < len(cf_dtype) else ''
        surgery = safe_str(cf_surgery[i]) if i < len(cf_surgery) else ''
        proc = safe_str(r5[i]) if i < len(r5) and r5[i] is not None else ''
        if disease and surgery and proc and dtype in ('件数', '在院日数'):
            col_map[i] = {
                'disease_code': disease,
                'surgery_flag': surgery,
                procedure_field: proc,
                'data_type': dtype,
            }
    return col_map


def _import_surgery(storage_backend, year: int, mdc: str, hospitals: dict, stdout=None):
    """Import 疾患別手術別集計_MDC{nn}.xlsx for one MDC."""
    def log(msg):
        logger.info(msg)
        if stdout:
            stdout.write(msg + '\n')

    filename = f'{SURGERY_FILE_PREFIX}{mdc}.xlsx'
    if not storage_backend.file_exists(filename, year):
        log(f'  SKIP (not found): {filename}')
        return {'imported': 0, 'skipped': 0, 'errors': 0}

    file_obj = storage_backend.open_file(filename, year)
    wb = openpyxl.load_workbook(file_obj, read_only=True, data_only=True)
    ws = wb.active

    col_map = _build_surgery_col_map(ws)

    imported = skipped = errors = 0
    batch = []

    with transaction.atomic():
        # Delete existing records for this year+mdc
        HospitalMDCSurgery.objects.filter(
            hospital__fiscal_year__year=year, mdc_code=mdc
        ).delete()

        for row in ws.iter_rows(min_row=5, values_only=True):
            if not row or not safe_str(row[0]):
                continue
            notice = safe_str(row[0])
            hospital = hospitals.get(notice)
            if not hospital:
                skipped += 1
                continue

            try:
                # Group columns by (disease_code, surgery_code)
                grouped = {}
                for col_i, meta in col_map.items():
                    if col_i >= len(row):
                        continue
                    key = (meta['disease_code'], meta['surgery_code'])
                    if key not in grouped:
                        grouped[key] = {'count': None, 'mean_los': None}
                    val = row[col_i]
                    if meta['data_type'] == '件数':
                        grouped[key]['count'] = safe_int(val)
                    else:
                        grouped[key]['mean_los'] = safe_float(val)

                for (disease_code, surgery_code), vals in grouped.items():
                    batch.append(HospitalMDCSurgery(
                        hospital=hospital,
                        mdc_code=mdc,
                        disease_code=disease_code,
                        surgery_code=surgery_code,
                        count=vals['count'],
                        mean_los=vals['mean_los'],
                    ))

                imported += 1
                if len(batch) >= BATCH_SIZE:
                    HospitalMDCSurgery.objects.bulk_create(batch, ignore_conflicts=True)
                    batch.clear()

            except Exception as e:
                logger.error(f'Surgery MDC{mdc} notice={notice}: {e}')
                errors += 1

        if batch:
            HospitalMDCSurgery.objects.bulk_create(batch, ignore_conflicts=True)

    wb.close()
    log(f'  Surgery MDC{mdc}: imported={imported}, skipped={skipped}, errors={errors}')
    return {'imported': imported, 'skipped': skipped, 'errors': errors}


def _import_procedure(storage_backend, year: int, mdc: str, hospitals: dict,
                      file_prefix: str, model_class, procedure_field: str, stdout=None):
    """Import procedure 1 or 2 file for one MDC."""
    def log(msg):
        logger.info(msg)
        if stdout:
            stdout.write(msg + '\n')

    filename = f'{file_prefix}{mdc}.xlsx'
    if not storage_backend.file_exists(filename, year):
        log(f'  SKIP (not found): {filename}')
        return {'imported': 0, 'skipped': 0, 'errors': 0}

    file_obj = storage_backend.open_file(filename, year)
    wb = openpyxl.load_workbook(file_obj, read_only=True, data_only=True)
    ws = wb.active

    col_map = _build_procedure_col_map(ws, procedure_field)

    imported = skipped = errors = 0
    batch = []

    with transaction.atomic():
        model_class.objects.filter(
            hospital__fiscal_year__year=year, mdc_code=mdc
        ).delete()

        for row in ws.iter_rows(min_row=6, values_only=True):
            if not row or not safe_str(row[0]):
                continue
            notice = safe_str(row[0])
            hospital = hospitals.get(notice)
            if not hospital:
                skipped += 1
                continue

            try:
                # Group by (disease_code, surgery_flag, procedure_flag)
                grouped = {}
                for col_i, meta in col_map.items():
                    if col_i >= len(row):
                        continue
                    key = (meta['disease_code'], meta['surgery_flag'], meta[procedure_field])
                    if key not in grouped:
                        grouped[key] = {'count': None, 'mean_los': None}
                    val = row[col_i]
                    if meta['data_type'] == '件数':
                        grouped[key]['count'] = safe_int(val)
                    else:
                        grouped[key]['mean_los'] = safe_float(val)

                for (disease_code, surgery_flag, proc_flag), vals in grouped.items():
                    kwargs = {
                        'hospital': hospital,
                        'mdc_code': mdc,
                        'disease_code': disease_code,
                        'surgery_flag': surgery_flag,
                        procedure_field: proc_flag,
                        'count': vals['count'],
                        'mean_los': vals['mean_los'],
                    }
                    batch.append(model_class(**kwargs))

                imported += 1
                if len(batch) >= BATCH_SIZE:
                    model_class.objects.bulk_create(batch, ignore_conflicts=True)
                    batch.clear()

            except Exception as e:
                logger.error(f'{file_prefix}MDC{mdc} notice={notice}: {e}')
                errors += 1

        if batch:
            model_class.objects.bulk_create(batch, ignore_conflicts=True)

    wb.close()
    log(f'  {file_prefix}MDC{mdc}: imported={imported}, skipped={skipped}, errors={errors}')
    return {'imported': imported, 'skipped': skipped, 'errors': errors}


def run(storage_backend, year: int, mdc_list: list = None,
        import_types: list = None, stdout=None) -> dict:
    """
    Main entry point.
    mdc_list: list of 2-digit strings e.g. ['01','02'] (default: all 01-18)
    import_types: list of 'surgery', 'procedure1', 'procedure2' (default: all)
    """
    def log(msg):
        logger.info(msg)
        if stdout:
            stdout.write(msg + '\n')

    if mdc_list is None:
        mdc_list = MDC_CODES
    if import_types is None:
        import_types = ['surgery', 'procedure1', 'procedure2']

    fiscal_year = FiscalYear.objects.get(year=year)
    hospitals = {
        h.notice_number: h
        for h in Hospital.objects.filter(fiscal_year=fiscal_year)
    }
    log(f'Loaded {len(hospitals)} hospitals for year {year}')

    totals = {'imported': 0, 'skipped': 0, 'errors': 0}

    for mdc in mdc_list:
        log(f'Processing MDC{mdc}...')
        if 'surgery' in import_types:
            r = _import_surgery(storage_backend, year, mdc, hospitals, stdout)
            for k in totals:
                totals[k] += r[k]

        if 'procedure1' in import_types:
            r = _import_procedure(
                storage_backend, year, mdc, hospitals,
                PROC1_FILE_PREFIX, HospitalMDCProcedure1, 'procedure1_flag', stdout
            )
            for k in totals:
                totals[k] += r[k]

        if 'procedure2' in import_types:
            r = _import_procedure(
                storage_backend, year, mdc, hospitals,
                PROC2_FILE_PREFIX, HospitalMDCProcedure2, 'procedure2_flag', stdout
            )
            for k in totals:
                totals[k] += r[k]

    log(f'Total: imported={totals["imported"]}, skipped={totals["skipped"]}, errors={totals["errors"]}')
    return totals
