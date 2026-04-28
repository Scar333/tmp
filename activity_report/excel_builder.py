from __future__ import annotations

from datetime import date
from pathlib import Path
import json

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from activity_report.report_data import ReportSummary, WEEKDAYS_RU

WEEKEND_FILL = PatternFill("solid", fgColor="FFC7CE")
HEADER_FILL = PatternFill("solid", fgColor="D9E1F2")


def _fit_columns(ws, max_width: int = 60) -> None:
    widths: dict[int, int] = {}
    for row in ws.iter_rows():
        for cell in row:
            if cell.value is None:
                continue
            value_len = len(str(cell.value))
            widths[cell.column] = max(widths.get(cell.column, 0), min(value_len + 2, max_width))
    for col_idx, width in widths.items():
        ws.column_dimensions[get_column_letter(col_idx)].width = width


def _write_dataframe(ws, frame: pd.DataFrame) -> None:
    ws.append(list(frame.columns))
    for value_cell in ws[1]:
        value_cell.font = Font(bold=True)
        value_cell.fill = HEADER_FILL
    for row in frame.itertuples(index=False, name=None):
        ws.append([_excel_safe_value(value) for value in row])
    _fit_columns(ws)
    ws.freeze_panes = "A2"


def _series_total(series: pd.Series) -> float:
    if pd.api.types.is_integer_dtype(series):
        return int(series.sum())
    return round(float(series.sum()), 2)


def _excel_safe_value(value):
    if isinstance(value, (dict, list, tuple, set)):
        return json.dumps(value, ensure_ascii=False)
    return value


def _write_report_sheet(ws, summary: ReportSummary) -> None:
    ws.title = "Отчет"
    ws.cell(row=2, column=2, value="День недели")
    ws.cell(row=3, column=2, value="Время (часы)")

    for hour in range(24):
        ws.cell(row=4 + hour, column=2, value=hour)

    date_col_start = 3
    for i, day in enumerate(summary.days):
        col = date_col_start + i
        weekday_name = WEEKDAYS_RU[day.weekday()]
        ws.cell(row=2, column=col, value=weekday_name)
        ws.cell(row=3, column=col, value=day.strftime("%d.%m.%Y"))
        if day.weekday() >= 5:
            ws.cell(row=2, column=col).fill = WEEKEND_FILL
            ws.cell(row=3, column=col).fill = WEEKEND_FILL

    total_col = date_col_start + len(summary.days)
    ws.cell(row=3, column=total_col, value="Итого")

    for hour in range(24):
        row = 4 + hour
        for i, day in enumerate(summary.days):
            col = date_col_start + i
            day_ts = pd.Timestamp(day)
            ws.cell(row=row, column=col, value=int(summary.hours_matrix.loc[hour, day_ts]))
        ws.cell(row=row, column=total_col, value=int(summary.hours_matrix.loc[hour].sum()))

    metrics = [
        ("Итого отправок", summary.daily_total_shipments),
        ("Итого УЗ (owner)", summary.daily_unique_owners),
        ("Итого отправок с 1 УЗ в день", summary.daily_shipments_per_owner),
        ("Ср.время на отправку 1 заявления", summary.daily_avg_minutes_per_shipment),
        ("Ср. кол-во отправок в час с 1 УЗ", summary.daily_avg_shipments_per_hour_per_owner),
        ("Ср. отправок в час", summary.daily_avg_shipments_per_hour),
    ]

    metric_start_row = 29
    for offset, (label, series) in enumerate(metrics):
        row = metric_start_row + offset
        ws.cell(row=row, column=1, value=label)
        for i, day in enumerate(summary.days):
            col = date_col_start + i
            day_ts = pd.Timestamp(day)
            value = series.loc[day_ts]
            if isinstance(value, float):
                value = round(value, 2)
            ws.cell(row=row, column=col, value=value)
        ws.cell(row=row, column=total_col, value=_series_total(series))

    for row in ws.iter_rows(min_row=2, max_row=34, min_col=1, max_col=total_col):
        for cell in row:
            cell.alignment = Alignment(horizontal="center", vertical="center")
    for row in range(29, 35):
        ws.cell(row=row, column=1).font = Font(bold=True)
    ws.freeze_panes = "C4"
    _fit_columns(ws)


def _prepare_error_sheet_data(df: pd.DataFrame) -> pd.DataFrame:
    errors = df[df["status"].isin(["Ошибка", "Ошибка в РМЦ"])].copy()
    columns = {
        "project": "Компания",
        "created_on": "Дата загрузки на отправку",
        "updated_on": "Дата не отправки в суд",
        "rmc_register_num": "Номер реестра",
        "lawsuit_id": "ID клиента",
        "owner": "От кого отправлялось",
        "error_msg": "Причина не отправки",
        "replace_data": "Отсутствующие данные/заполненные нолями",
    }
    return errors[list(columns.keys())].rename(columns=columns)


def _prepare_success_sheet_data(df: pd.DataFrame) -> pd.DataFrame:
    success = df[df["status"] == "Завершено"].copy()
    columns = {
        "project": "Компания",
        "created_on": "Дата загрузки на отправку",
        "updated_on": "Отправлено в суд",
        "rmc_register_num": "Номер реестра",
        "lawsuit_id": "ID клиента",
        "owner": "От кого отправлялось",
    }
    return success[list(columns.keys())].rename(columns=columns)


def write_workbook(
    save_to_path: None | Path = None,
    source_df: pd.DataFrame | None = None,
    summary: ReportSummary | None = None,
) -> bytes:
    wb = Workbook()
    ws_report = wb.active
    _write_report_sheet(ws_report, summary)

    ws_errors = wb.create_sheet("Ошибки")
    _write_dataframe(ws_errors, _prepare_error_sheet_data(source_df))

    ws_success = wb.create_sheet("Успешные")
    _write_dataframe(ws_success, _prepare_success_sheet_data(source_df))

    ws_raw = wb.create_sheet("Вся выгрузка")
    _write_dataframe(ws_raw, source_df)

    if save_to_path is not None:
        from datetime import datetime
        filename = f"report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        if save_to_path.suffix != ".xlsx":
            save_to_path = Path(save_to_path.parent / filename)
        else:
            save_to_path.name = filename
        save_to_path.parent.mkdir(parents=True, exist_ok=True)
        wb.save(save_to_path)
        excel_bytes = open(save_to_path, "rb").read()
    else:
        from io import BytesIO
        output_buffer = BytesIO()
        wb.save(output_buffer)
        output_buffer.seek(0)
        excel_bytes = output_buffer.getvalue()
    return excel_bytes

