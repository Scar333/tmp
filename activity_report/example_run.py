from __future__ import annotations

from datetime import date
from pathlib import Path

from activity_report.main import build_activity_report
from activity_report.models import ReportFilters


def main_save() -> None:
    """Создать и сохранить отчёт на диск с текущей датой/временем в имени файла"""
    excel_bytes = build_activity_report(
        table_name="court_actions",
        filters=ReportFilters(
            project="Лайм",
            activity_type="Обычная подача",
            owner="Иванов_Иван",
            created_from=date(2026, 3, 1),
            updated_to=date(2026, 3, 31),
        ),
        save_to_path=Path("activity_report/output/activity_report.xlsx"),
    )
    print(f"Отчёт сохранён: {Path('activity_report/output').glob('*.xlsx')}")


def main_bytes() -> bytes:
    """Создать отчёт и вернуть байты (для отправки пользователю)"""
    return build_activity_report(
        table_name="court_actions",
        filters=ReportFilters(
            project="Лайм",
            activity_type="Обычная подача",
            owner="Иванов_Иван",
            created_from=date(2026, 3, 1),
            updated_to=date(2026, 3, 31),
        ),
    )


if __name__ == "__main__":
    print("=== Пример сохранения на диск ===")
    main_save()
    print("\n=== Пример возврата байтов ===")
    excel_bytes = main_bytes()
    print(f"Размер байтов: {len(excel_bytes)} байт")

