from __future__ import annotations

from dataclasses import asdict

import pandas as pd
from psycopg import sql

from activity_report.models import ReportFilters

DB_COLUMNS = [
    "id",
    "court_action_id",
    "lawsuit_id",
    "status",
    "rmc_register_num",
    "rmc_register_vars",
    "owner",
    "project",
    "activity_type",
    "package_of_docs_checked",
    "missing_docs_added",
    "date_uploaded_docs_on_gas",
    "result_number",
    "error_msg",
    "created_on",
    "updated_on",
    "replace_data",
]


def fetch_filtered_data(connection, table_name: str, filters: ReportFilters) -> pd.DataFrame:
    query = sql.SQL(
        """
        SELECT {fields}
        FROM {table_name}
        WHERE project = %(project)s
          AND activity_type = %(activity_type)s
          AND owner = %(owner)s
          AND created_on::date >= %(created_from)s
          AND updated_on::date <= %(updated_to)s
        ORDER BY created_on, id
        """
    ).format(
        fields=sql.SQL(", ").join(map(sql.Identifier, DB_COLUMNS)),
        table_name=sql.Identifier(table_name),
    )

    params = asdict(filters)
    with connection.cursor() as cursor:
        cursor.execute(query, params)
        rows = cursor.fetchall()
        columns = [d.name for d in cursor.description]

    df = pd.DataFrame(rows, columns=columns)
    if df.empty:
        return df

    for column in ("date_uploaded_docs_on_gas", "created_on", "updated_on"):
        df[column] = pd.to_datetime(df[column], errors="coerce")

    return df

