import json
from django.views.generic import TemplateView, View
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import JsonResponse, HttpResponse
from django.db.models import Avg, Count, Q
import csv

from apps.facilities.models import (
    Hospital, FiscalYear, HospitalLOS, HospitalEmergency,
    HospitalReferral, HospitalMDCRatio, HospitalGenericDrug,
    HospitalSOFA, HospitalMDCCount
)
from apps.common.constants import YEAR_DIR_MAP


class LOSAnalysisView(LoginRequiredMixin, TemplateView):
    template_name = 'analysis/los.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['years'] = list(YEAR_DIR_MAP.keys())
        ctx['prefectures'] = (
            Hospital.objects.values_list('prefecture', flat=True)
            .distinct().order_by('prefecture')
        )
        ctx['hospital_types'] = (
            Hospital.objects.values_list('hospital_type', flat=True)
            .distinct().order_by('hospital_type')
        )
        return ctx


class LOSChartDataView(LoginRequiredMixin, View):
    """JSON API for LOS chart data."""

    def get(self, request):
        year = request.GET.get('year')
        prefecture = request.GET.get('prefecture')
        hospital_type = request.GET.get('hospital_type')

        qs = HospitalLOS.objects.select_related('hospital', 'hospital__fiscal_year')

        if year:
            qs = qs.filter(hospital__fiscal_year__year=int(year))
        if prefecture:
            qs = qs.filter(hospital__prefecture=prefecture)
        if hospital_type:
            qs = qs.filter(hospital__hospital_type=hospital_type)

        qs = qs.filter(count__isnull=False)

        # Boxplot by year
        data_by_year = {}
        for item in qs.values('hospital__fiscal_year__year', 'mean', 'p25', 'p50', 'p75', 'min_val', 'max_val'):
            y = item['hospital__fiscal_year__year']
            if y not in data_by_year:
                data_by_year[y] = []
            if item['mean'] is not None:
                data_by_year[y].append(item['mean'])

        traces = []
        for y in sorted(data_by_year.keys()):
            traces.append({
                'type': 'box',
                'name': f'{y}年度',
                'y': data_by_year[y],
                'boxpoints': 'outliers',
            })

        return JsonResponse({'traces': traces})


class LOSExportView(LoginRequiredMixin, View):
    """CSV export for LOS data."""

    def get(self, request):
        year = request.GET.get('year', '')
        prefecture = request.GET.get('prefecture', '')

        qs = HospitalLOS.objects.select_related('hospital', 'hospital__fiscal_year')
        if year:
            qs = qs.filter(hospital__fiscal_year__year=int(year))
        if prefecture:
            qs = qs.filter(hospital__prefecture=prefecture)

        response = HttpResponse(content_type='text/csv; charset=utf-8-sig')
        response['Content-Disposition'] = 'attachment; filename="los_data.csv"'

        writer = csv.writer(response)
        writer.writerow(['年度', '告示番号', '施設名', '都道府県', '件数', '平均値', 'P25', 'P50', 'P75'])
        for item in qs:
            writer.writerow([
                item.hospital.fiscal_year.year,
                item.hospital.notice_number,
                item.hospital.name,
                item.hospital.prefecture,
                item.count, item.mean, item.p25, item.p50, item.p75,
            ])
        return response


class EmergencyAnalysisView(LoginRequiredMixin, TemplateView):
    template_name = 'analysis/emergency.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['years'] = list(YEAR_DIR_MAP.keys())
        return ctx


class EmergencyChartDataView(LoginRequiredMixin, View):
    def get(self, request):
        year = request.GET.get('year')
        prefecture = request.GET.get('prefecture')

        qs = HospitalEmergency.objects.select_related('hospital', 'hospital__fiscal_year')
        if year:
            qs = qs.filter(hospital__fiscal_year__year=int(year))
        if prefecture:
            qs = qs.filter(hospital__prefecture=prefecture)

        data_by_year = {}
        for item in qs.values('hospital__fiscal_year__year', 'emergency_ratio', 'ambulance_ratio'):
            y = item['hospital__fiscal_year__year']
            if y not in data_by_year:
                data_by_year[y] = {'emergency': [], 'ambulance': []}
            if item['emergency_ratio'] is not None:
                data_by_year[y]['emergency'].append(item['emergency_ratio'] * 100)
            if item['ambulance_ratio'] is not None:
                data_by_year[y]['ambulance'].append(item['ambulance_ratio'] * 100)

        avg_data = {
            y: {
                'emergency_avg': sum(v['emergency']) / len(v['emergency']) if v['emergency'] else None,
                'ambulance_avg': sum(v['ambulance']) / len(v['ambulance']) if v['ambulance'] else None,
            }
            for y, v in data_by_year.items()
        }

        traces = [
            {
                'type': 'scatter',
                'mode': 'lines+markers',
                'name': '救急医療入院割合 (%)',
                'x': sorted(avg_data.keys()),
                'y': [avg_data[y]['emergency_avg'] for y in sorted(avg_data.keys())],
            },
            {
                'type': 'scatter',
                'mode': 'lines+markers',
                'name': '救急車搬送割合 (%)',
                'x': sorted(avg_data.keys()),
                'y': [avg_data[y]['ambulance_avg'] for y in sorted(avg_data.keys())],
            },
        ]
        return JsonResponse({'traces': traces})


class MDCAnalysisView(LoginRequiredMixin, TemplateView):
    template_name = 'analysis/mdc.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['years'] = list(YEAR_DIR_MAP.keys())
        ctx['mdc_codes'] = [f'MDC{str(i).zfill(2)}' for i in range(1, 19)]
        return ctx


class MDCChartDataView(LoginRequiredMixin, View):
    def get(self, request):
        year = request.GET.get('year', 2023)
        qs = HospitalMDCRatio.objects.filter(
            hospital__fiscal_year__year=int(year)
        ).values('mdc_code').annotate(avg_ratio=Avg('ratio')).order_by('mdc_code')

        data = list(qs)
        traces = [{
            'type': 'bar',
            'x': [d['mdc_code'] for d in data],
            'y': [round(d['avg_ratio'] * 100, 2) if d['avg_ratio'] else 0 for d in data],
            'name': f'{year}年度 MDC平均比率 (%)',
        }]
        return JsonResponse({'traces': traces})


class MDCDetailAnalysisView(LoginRequiredMixin, TemplateView):
    template_name = 'analysis/mdc_detail.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['years'] = list(YEAR_DIR_MAP.keys())
        ctx['mdc_codes'] = [f'MDC{str(i).zfill(2)}' for i in range(1, 19)]
        return ctx


class DrugsAnalysisView(LoginRequiredMixin, TemplateView):
    template_name = 'analysis/drugs.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['years'] = list(YEAR_DIR_MAP.keys())
        return ctx


class DrugsChartDataView(LoginRequiredMixin, View):
    def get(self, request):
        prefecture = request.GET.get('prefecture', '')

        qs = HospitalGenericDrug.objects.select_related('hospital', 'hospital__fiscal_year')
        if prefecture:
            qs = qs.filter(hospital__prefecture=prefecture)

        data_by_year = {}
        for item in qs.values('hospital__fiscal_year__year', 'generic_ratio'):
            y = item['hospital__fiscal_year__year']
            if y not in data_by_year:
                data_by_year[y] = []
            if item['generic_ratio'] is not None:
                data_by_year[y].append(item['generic_ratio'] * 100)

        avg_by_year = {
            y: sum(v) / len(v) if v else None
            for y, v in data_by_year.items()
        }
        years_sorted = sorted(avg_by_year.keys())

        traces = [{
            'type': 'scatter',
            'mode': 'lines+markers',
            'name': '後発医薬品使用割合平均 (%)',
            'x': years_sorted,
            'y': [avg_by_year[y] for y in years_sorted],
        }]
        return JsonResponse({'traces': traces})


class SOFAAnalysisView(LoginRequiredMixin, TemplateView):
    template_name = 'analysis/sofa.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['years'] = [2022, 2023]
        return ctx


class SOFAChartDataView(LoginRequiredMixin, View):
    def get(self, request):
        qs = HospitalSOFA.objects.select_related('hospital', 'hospital__fiscal_year').filter(
            hospital__fiscal_year__year__gte=2022
        )
        data_by_year = {}
        for item in qs.values('hospital__fiscal_year__year', 'sofa_input_ratio'):
            y = item['hospital__fiscal_year__year']
            if y not in data_by_year:
                data_by_year[y] = []
            if item['sofa_input_ratio'] is not None:
                data_by_year[y].append(item['sofa_input_ratio'] * 100)

        traces = [{
            'type': 'box',
            'name': f'{y}年度',
            'y': vals,
        } for y, vals in sorted(data_by_year.items())]
        return JsonResponse({'traces': traces})


class DiagnosisGroupAnalysisView(LoginRequiredMixin, TemplateView):
    template_name = 'analysis/diagnosis_group.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['years'] = list(YEAR_DIR_MAP.keys())
        return ctx


class MedicalAreaAnalysisView(LoginRequiredMixin, TemplateView):
    template_name = 'analysis/medical_area.html'

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['years'] = list(YEAR_DIR_MAP.keys())
        return ctx
