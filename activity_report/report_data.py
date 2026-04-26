from __future__ import annotations

from dataclasses import dataclass
from datetime import date

import pandas as pd

HOURS = list(range(24))
WEEKDAYS_RU = {
    0: "пн",
    1: "вт",
    2: "ср",
    3: "чт",
    4: "пт",
    5: "сб",
    6: "вс",
}


@dataclass(slots=True)
class ReportSummary:
    days: list[date]
    hours_matrix: pd.DataFrame
    daily_total_shipments: pd.Series
    daily_unique_owners: pd.Series
    daily_shipments_per_owner: pd.Series
    daily_avg_minutes_per_shipment: pd.Series
    daily_avg_shipments_per_hour_per_owner: pd.Series
    daily_avg_shipments_per_hour: pd.Series


def _safe_div(left: pd.Series, right: pd.Series) -> pd.Series:
    result = left.div(right.replace({0: pd.NA}))
    return result.fillna(0)


def build_summary(df: pd.DataFrame, start_date: date, end_date: date) -> ReportSummary:
    days_idx = pd.date_range(start=start_date, end=end_date, freq="D")
    if days_idx.empty:
        msg = "Date range for report is empty."
        raise ValueError(msg)

    non_null_uploads = df[df["date_uploaded_docs_on_gas"].notna()].copy() if not df.empty else df

    if non_null_uploads.empty:
        hours_matrix = pd.DataFrame(0, index=HOURS, columns=days_idx)
        daily_total_shipments = pd.Series(0, index=days_idx, dtype="int64")
        daily_unique_owners = pd.Series(0, index=days_idx, dtype="int64")
    else:
        non_null_uploads["upload_day"] = non_null_uploads["date_uploaded_docs_on_gas"].dt.floor("D")
        non_null_uploads["upload_hour"] = non_null_uploads["date_uploaded_docs_on_gas"].dt.hour

        grouped = (
            non_null_uploads.groupby(["upload_hour", "upload_day"])
            .size()
            .unstack(fill_value=0)
            .reindex(index=HOURS, fill_value=0)
            .reindex(columns=days_idx, fill_value=0)
        )
        hours_matrix = grouped.astype(int)

        daily_total_shipments = hours_matrix.sum(axis=0).astype(int)

        daily_unique_owners = (
            non_null_uploads.groupby("upload_day")["owner"]
            .nunique()
            .reindex(days_idx, fill_value=0)
            .astype(int)
        )

    daily_shipments_per_owner = _safe_div(daily_total_shipments, daily_unique_owners).round(2)
    active_hours = (hours_matrix > 0).sum(axis=0).astype(int)

    # Follows provided Excel logic: COUNTIF(hours, ">0") / shipments_per_owner * 60
    daily_avg_minutes_per_shipment = _safe_div(active_hours, daily_shipments_per_owner).mul(60).round(2)
    daily_avg_shipments_per_hour_per_owner = _safe_div(
        daily_shipments_per_owner, active_hours
    ).round(2)
    daily_avg_shipments_per_hour = hours_matrix.mean(axis=0).round(2)

    return ReportSummary(
        days=[d.date() for d in days_idx],
        hours_matrix=hours_matrix,
        daily_total_shipments=daily_total_shipments,
        daily_unique_owners=daily_unique_owners,
        daily_shipments_per_owner=daily_shipments_per_owner,
        daily_avg_minutes_per_shipment=daily_avg_minutes_per_shipment,
        daily_avg_shipments_per_hour_per_owner=daily_avg_shipments_per_hour_per_owner,
        daily_avg_shipments_per_hour=daily_avg_shipments_per_hour,
    )

