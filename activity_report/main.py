from __future__ import annotations

from activity_report.config import load_postgres_config
from activity_report.db import get_connection
from activity_report.excel_builder import write_workbook
from activity_report.models import ReportRequest
from activity_report.report_data import build_summary
from activity_report.repository import fetch_filtered_data


def build_activity_report(
    table_name: str,
    filters: ReportFilters,
    save_to_path: None | Path = None,
) -> bytes:
    pg_config = load_postgres_config()
    with get_connection(pg_config) as connection:
        df = fetch_filtered_data(connection, table_name, filters)

    summary = build_summary(
        df=df,
        start_date=filters.created_from,
        end_date=filters.updated_to,
    )
    return write_workbook(save_to_path=save_to_path, source_df=df, summary=summary)

