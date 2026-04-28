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
    # Подготовка параметров project и owner
    # Если None - значит выбрать все, иначе фильтр по значениям
    if filters.project is None:
        projects_clause = sql.Literal("TRUE")  # Выбираем все проекты
        projects_param = None
    else:
        projects_clause = sql.SQL("project = %(project)s")
        projects_param = [filters.project]  # Оборачиваем в список для передачи как ARRAY[TEXT]

    if filters.owner is None or filters.owner == "Все":
        owners_clause = sql.Literal("TRUE")  # Выбираем всех owner
        owners_param = None
    else:
        owners_clause = sql.SQL("owner = %(owner)s")
        owners_param = [filters.owner]  # Оборачиваем в список для передачи как ARRAY[TEXT]

    query_parts = [
        "SELECT {fields}",
        "FROM {table_name}",
        "WHERE 1=1",  # Начинать с условием всегда истины
    ]

    conditions = []
    if filters.project is not None:
        conditions.append(projects_clause)
    if filters.owner is not None:
        conditions.append(owners_clause)
    conditions.append("activity_type = %(activity_type)s")
    conditions.append("created_on::date >= %(created_from)s")
    conditions.append("updated_on::date <= %(updated_to)s")

    query = sql.SQL(" \n ".join(query_parts) + " \n AND ".join(conditions))

    params = {
        "projects": projects_param,
        "owners": owners_param,
        "activity_type": filters.activity_type,
        "created_from": filters.created_from,
        "updated_to": filters.updated_to,
    }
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

