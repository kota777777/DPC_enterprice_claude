from django.views.generic import ListView, DetailView, TemplateView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Q, Count, IntegerField
from django.db.models.functions import Cast
from django.http import HttpResponse, JsonResponse
from django.views import View
import csv
import json

from apps.facilities.models import (
    Hospital, FiscalYear, HospitalLOS, HospitalMDCRatio,
    HospitalMDCSurgery, HospitalMDCProcedure1, HospitalMDCProcedure2,
)
from apps.common.constants import YEAR_DIR_MAP


# Mapping from DB prefecture (short name) → GeoJSON nam_ja (full name)
_PREF_TO_GEOJSON = {
    '北海道': '北海道', '東京': '東京都',
    '大阪': '大阪府', '京都': '京都府',
    '三重': '三重県', '佐賀': '佐賀県', '兵庫': '兵庫県',
    '千葉': '千葉県', '和歌山': '和歌山県', '埼玉': '埼玉県',
    '大分': '大分県', '奈良': '奈良県', '宮城': '宮城県',
    '宮崎': '宮崎県', '富山': '富山県', '山口': '山口県',
    '山形': '山形県', '山梨': '山梨県', '岐阜': '岐阜県',
    '岡山': '岡山県', '岩手': '岩手県', '島根': '島根県',
    '広島': '広島県', '徳島': '徳島県', '愛媛': '愛媛県',
    '愛知': '愛知県', '新潟': '新潟県', '栃木': '栃木県',
    '沖縄': '沖縄県', '滋賀': '滋賀県', '熊本': '熊本県',
    '石川': '石川県', '神奈川': '神奈川県', '福井': '福井県',
    '福岡': '福岡県', '福島': '福島県', '秋田': '秋田県',
    '群馬': '群馬県', '茨城': '茨城県', '長崎': '長崎県',
    '長野': '長野県', '青森': '青森県', '静岡': '静岡県',
    '香川': '香川県', '高知': '高知県', '鳥取': '鳥取県',
    '鹿児島': '鹿児島県',
}


class DashboardView(LoginRequiredMixin, TemplateView):
    template_name = 'dashboard.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)

        latest_year = max(YEAR_DIR_MAP.keys())
        try:
            latest_fy = FiscalYear.objects.get(year=latest_year)
            ctx['total_hospitals'] = Hospital.objects.filter(fiscal_year=latest_fy).count()
            ctx['latest_year'] = latest_year
            ctx['year_counts'] = list(
                Hospital.objects.values('fiscal_year__year', 'fiscal_year__label')
                .annotate(count=Count('id'))
                .order_by('fiscal_year__year')
            )
            ctx['prefecture_counts'] = list(
                Hospital.objects.filter(fiscal_year=latest_fy)
                .values('prefecture')
                .annotate(count=Count('id'))
                .order_by('-count')[:10]
            )
            # Build prefecture data for choropleth map
            pref_qs = (
                Hospital.objects.filter(fiscal_year=latest_fy)
                .exclude(prefecture='')
                .values('prefecture')
                .annotate(count=Count('id'))
                .order_by('prefecture')
            )
            ctx['prefecture_json'] = json.dumps([
                {'prefecture': _PREF_TO_GEOJSON.get(r['prefecture'], r['prefecture']),
                 'count': r['count']}
                for r in pref_qs
                if r['prefecture'] in _PREF_TO_GEOJSON
            ])
        except FiscalYear.DoesNotExist:
            ctx['total_hospitals'] = 0
            ctx['latest_year'] = latest_year
            ctx['year_counts'] = []
            ctx['prefecture_counts'] = []
            ctx['prefecture_json'] = '[]'

        return ctx


class HospitalListView(LoginRequiredMixin, ListView):
    model = Hospital
    template_name = 'facilities/list.html'
    context_object_name = 'hospitals'
    paginate_by = 50

    def get_queryset(self):
        qs = (
            Hospital.objects.select_related('fiscal_year')
            .annotate(notice_num_int=Cast('notice_number', output_field=IntegerField()))
            .order_by('notice_num_int')
        )

        year = self.request.GET.get('year')
        if year:
            qs = qs.filter(fiscal_year__year=int(year))
        else:
            latest_year = max(YEAR_DIR_MAP.keys())
            qs = qs.filter(fiscal_year__year=latest_year)

        prefecture = self.request.GET.get('prefecture')
        if prefecture:
            qs = qs.filter(prefecture=prefecture)

        hospital_type = self.request.GET.get('hospital_type')
        if hospital_type:
            qs = qs.filter(hospital_type=hospital_type)

        name = self.request.GET.get('name')
        if name:
            qs = qs.filter(name__icontains=name)

        dpc_beds_min = self.request.GET.get('dpc_beds_min')
        dpc_beds_max = self.request.GET.get('dpc_beds_max')
        if dpc_beds_min:
            qs = qs.filter(dpc_beds__gte=int(dpc_beds_min))
        if dpc_beds_max:
            qs = qs.filter(dpc_beds__lte=int(dpc_beds_max))

        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['years'] = list(YEAR_DIR_MAP.keys())
        ctx['current_year'] = int(self.request.GET.get('year', max(YEAR_DIR_MAP.keys())))
        ctx['prefectures'] = (
            Hospital.objects.values_list('prefecture', flat=True)
            .distinct().order_by('prefecture')
        )
        ctx['hospital_types'] = (
            Hospital.objects.values_list('hospital_type', flat=True)
            .distinct().order_by('hospital_type')
        )
        ctx['params'] = self.request.GET.dict()
        ctx['total_count'] = self.get_queryset().count()
        return ctx


class HospitalDetailView(LoginRequiredMixin, DetailView):
    model = Hospital
    template_name = 'facilities/detail.html'
    context_object_name = 'hospital'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        hospital = self.object

        # Timeline: all records for this notice_number across years
        all_for_notice = Hospital.objects.filter(
            notice_number=hospital.notice_number
        ).select_related('fiscal_year').order_by('fiscal_year__year')

        ctx['timeline'] = list(all_for_notice)
        ctx['los_data'] = list(
            HospitalLOS.objects.filter(
                hospital__notice_number=hospital.notice_number
            ).select_related('hospital__fiscal_year').order_by('hospital__fiscal_year__year')
        )

        # MDC ratio across years (for MDC trend chart)
        hospital_ids = list(all_for_notice.values_list('id', flat=True))
        mdc_ratios = list(
            HospitalMDCRatio.objects
            .filter(hospital__in=hospital_ids)
            .select_related('hospital__fiscal_year')
            .order_by('hospital__fiscal_year__year', 'mdc_code')
            .values('hospital__fiscal_year__year', 'hospital__fiscal_year__label',
                    'mdc_code', 'ratio', 'count')
        )
        ctx['mdc_ratios_json'] = json.dumps(mdc_ratios)

        # MDC surgery / procedure data for selected MDC
        mdc_code = self.request.GET.get('mdc', '01')
        ctx['mdc_codes'] = [f'{i:02d}' for i in range(1, 19)]
        ctx['selected_mdc'] = mdc_code

        ctx['surgeries'] = list(
            HospitalMDCSurgery.objects
            .filter(hospital=hospital, mdc_code=mdc_code)
            .order_by('disease_code', 'surgery_code')
            .values('disease_code', 'surgery_code', 'count', 'mean_los')
        )
        ctx['procedures1'] = list(
            HospitalMDCProcedure1.objects
            .filter(hospital=hospital, mdc_code=mdc_code)
            .order_by('disease_code', 'surgery_flag', 'procedure1_flag')
            .values('disease_code', 'surgery_flag', 'procedure1_flag', 'count', 'mean_los')
        )
        ctx['procedures2'] = list(
            HospitalMDCProcedure2.objects
            .filter(hospital=hospital, mdc_code=mdc_code)
            .order_by('disease_code', 'surgery_flag', 'procedure2_flag')
            .values('disease_code', 'surgery_flag', 'procedure2_flag', 'count', 'mean_los')
        )

        ctx['surgeries_json'] = json.dumps(ctx['surgeries'])
        ctx['procedures1_json'] = json.dumps(ctx['procedures1'])
        ctx['procedures2_json'] = json.dumps(ctx['procedures2'])

        return ctx


class HospitalSearchView(LoginRequiredMixin, View):
    """JSON search API for hospital autocomplete (used by compare page)."""

    def get(self, request):
        q = request.GET.get('q', '').strip()
        year = int(request.GET.get('year', max(YEAR_DIR_MAP.keys())))
        if len(q) < 1:
            return JsonResponse({'results': []})
        qs = (
            Hospital.objects
            .filter(fiscal_year__year=year, name__icontains=q)
            .values('id', 'notice_number', 'name', 'prefecture')[:20]
        )
        return JsonResponse({'results': list(qs)})


class HospitalCompareView(LoginRequiredMixin, TemplateView):
    """Multi-hospital comparison page (up to 5 facilities)."""
    template_name = 'facilities/compare.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['years'] = list(YEAR_DIR_MAP.keys())
        ctx['mdc_codes'] = [f'{i:02d}' for i in range(1, 19)]
        ctx['latest_year'] = max(YEAR_DIR_MAP.keys())
        return ctx


class HospitalCompareDataView(LoginRequiredMixin, View):
    """
    GET /facilities/compare/data/?ids=1,2,3&metric=los&year=2023&mdc=01
    Returns JSON for Plotly chart rendering.
    Supported metrics: 'los', 'mdc', 'emergency', 'generic_drug'
    """

    def get(self, request):
        raw_ids = request.GET.get('ids', '')
        try:
            ids = [int(x) for x in raw_ids.split(',') if x.strip()][:5]
        except ValueError:
            return JsonResponse({'error': 'invalid ids'}, status=400)

        metric = request.GET.get('metric', 'los')
        year = int(request.GET.get('year', max(YEAR_DIR_MAP.keys())))
        mdc = request.GET.get('mdc', '01')

        if not ids:
            return JsonResponse({'traces': [], 'layout': {}})

        hospitals = {
            h.id: h for h in
            Hospital.objects.filter(id__in=ids).select_related('fiscal_year')
        }
        # Preserve order requested
        ordered = [hospitals[i] for i in ids if i in hospitals]

        if metric == 'los':
            return self._los_data(ordered)
        elif metric == 'mdc':
            return self._mdc_data(ordered, mdc)
        elif metric == 'emergency':
            return self._emergency_data(ordered)
        elif metric == 'generic_drug':
            return self._generic_drug_data(ordered)
        else:
            return JsonResponse({'error': 'unknown metric'}, status=400)

    def _los_data(self, hospitals):
        """在院日数の経年推移（折れ線グラフ）"""
        traces = []
        for h in hospitals:
            los_qs = (
                HospitalLOS.objects
                .filter(hospital__notice_number=h.notice_number)
                .select_related('hospital__fiscal_year')
                .order_by('hospital__fiscal_year__year')
            )
            years = [lo.hospital.fiscal_year.label for lo in los_qs]
            means = [lo.mean for lo in los_qs]
            traces.append({
                'type': 'scatter', 'mode': 'lines+markers',
                'name': h.name,
                'x': years, 'y': means,
            })
        layout = {
            'yaxis': {'title': '平均在院日数（日）'},
            'xaxis': {'title': '年度'},
            'legend': {'orientation': 'h'},
            'margin': {'t': 20},
        }
        return JsonResponse({'traces': traces, 'layout': layout})

    def _mdc_data(self, hospitals, mdc_code):
        """MDC比率の横棒グラフ（最新年度の指定MDC）"""
        names = []
        ratios = []
        for h in hospitals:
            ratio_obj = (
                HospitalMDCRatio.objects
                .filter(hospital=h, mdc_code=f'MDC{mdc_code}')
                .values_list('ratio', flat=True)
                .first()
            )
            names.append(h.name)
            ratios.append(ratio_obj or 0)

        traces = [{
            'type': 'bar',
            'orientation': 'h',
            'x': ratios,
            'y': names,
            'name': f'MDC{mdc_code}比率',
        }]
        layout = {
            'xaxis': {'title': 'MDC比率', 'tickformat': '.1%'},
            'yaxis': {'automargin': True},
            'margin': {'t': 20, 'l': 200},
        }
        return JsonResponse({'traces': traces, 'layout': layout})

    def _emergency_data(self, hospitals):
        """救急入院割合の比較（棒グラフ）"""
        names = [h.name for h in hospitals]
        emerg_ratios = []
        ambu_ratios = []
        for h in hospitals:
            try:
                e = h.emergency
                emerg_ratios.append(e.emergency_ratio or 0)
                ambu_ratios.append(e.ambulance_ratio or 0)
            except Exception:
                emerg_ratios.append(0)
                ambu_ratios.append(0)

        traces = [
            {'type': 'bar', 'name': '救急医療入院割合', 'x': names, 'y': emerg_ratios},
            {'type': 'bar', 'name': '救急車搬送割合', 'x': names, 'y': ambu_ratios},
        ]
        layout = {
            'barmode': 'group',
            'yaxis': {'title': '割合', 'tickformat': '.1%'},
            'xaxis': {'automargin': True},
            'margin': {'t': 20},
        }
        return JsonResponse({'traces': traces, 'layout': layout})

    def _generic_drug_data(self, hospitals):
        """後発医薬品使用割合の比較"""
        names = [h.name for h in hospitals]
        ratios = []
        for h in hospitals:
            try:
                ratios.append(h.generic_drug.generic_ratio or 0)
            except Exception:
                ratios.append(0)

        traces = [{'type': 'bar', 'name': '後発医薬品使用割合', 'x': names, 'y': ratios}]
        layout = {
            'yaxis': {'title': '使用割合', 'tickformat': '.1%'},
            'margin': {'t': 20},
        }
        return JsonResponse({'traces': traces, 'layout': layout})


class HospitalExportView(LoginRequiredMixin, ListView):
    """CSV export of facility list."""

    def get(self, request, *args, **kwargs):
        year = request.GET.get('year', max(YEAR_DIR_MAP.keys()))
        qs = Hospital.objects.filter(fiscal_year__year=int(year)).select_related('fiscal_year')

        response = HttpResponse(content_type='text/csv; charset=utf-8-sig')
        response['Content-Disposition'] = f'attachment; filename="hospitals_{year}.csv"'

        writer = csv.writer(response)
        writer.writerow(['告示番号', '通番', '都道府県', '施設名', '医療機関類型',
                         'DPC算定病床数', '入院基本料', '総病床数'])
        for h in qs:
            writer.writerow([
                h.notice_number, h.serial_number, h.prefecture, h.name,
                h.hospital_type, h.dpc_beds, h.dpc_ward_basic_fee, h.total_beds
            ])
        return response
