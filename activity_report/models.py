from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from pathlib import Path


@dataclass(slots=True)
class ReportFilters:
    project: None | str | list[str]
    activity_type: str
    owner: None | str | list[str]
    created_from: date
    updated_to: date


@dataclass(slots=True)
class ReportRequest:
    table_name: str
    filters: ReportFilters
    output_path: Path

