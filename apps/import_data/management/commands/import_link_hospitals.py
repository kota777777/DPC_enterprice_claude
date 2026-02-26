"""Link hospitals across fiscal years via notice_number."""
from django.core.management.base import BaseCommand
from apps.facilities.models import Hospital, FiscalYear


class Command(BaseCommand):
    help = '告示番号で経年リンク(next_year_hospital)を設定します'

    def handle(self, *args, **options):
        years = sorted(FiscalYear.objects.values_list('year', flat=True))
        total_linked = 0

        for i in range(len(years) - 1):
            this_year = years[i]
            next_year = years[i + 1]

            this_fy = FiscalYear.objects.get(year=this_year)
            next_fy = FiscalYear.objects.get(year=next_year)

            # Build lookup: notice_number -> Hospital for next year
            next_hospitals = {
                h.notice_number: h
                for h in Hospital.objects.filter(fiscal_year=next_fy)
            }

            linked = 0
            batch_hospitals = []
            for hospital in Hospital.objects.filter(fiscal_year=this_fy):
                next_h = next_hospitals.get(hospital.notice_number)
                if next_h:
                    hospital.next_year_hospital = next_h
                    batch_hospitals.append(hospital)
                    linked += 1

                if len(batch_hospitals) >= 500:
                    Hospital.objects.bulk_update(batch_hospitals, ['next_year_hospital'])
                    batch_hospitals.clear()

            if batch_hospitals:
                Hospital.objects.bulk_update(batch_hospitals, ['next_year_hospital'])

            self.stdout.write(f"{this_year}→{next_year}: {linked}施設をリンクしました")
            total_linked += linked

        self.stdout.write(self.style.SUCCESS(f"完了: 合計{total_linked}件リンク"))
