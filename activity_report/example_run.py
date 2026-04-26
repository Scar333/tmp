from __future__ import annotations

from datetime import date
from pathlib import Path

from activity_report.main import build_activity_report
from activity_report.models import ReportFilters, ReportRequest


def main() -> None:
    request = ReportRequest(
        table_name="court_actions",
        filters=ReportFilters(
            project="Лайм",
            activity_type="Обычная подача",
            owner="Иванов_Иван",
            created_from=date(2026, 3, 1),
            updated_to=date(2026, 3, 31),
        ),
        output_path=Path("activity_report/output/activity_report_march_2026.xlsx"),
    )
    build_activity_report(request)


if __name__ == "__main__":
    main()

