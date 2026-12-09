import math
from typing import Any

import pandas as pd

from app.utils.errors import ValidationError

TIME_ALIASES = {"time_position", "timeposition", "time", "day", "days", "x", "date_value", "position"}
LEVEL_ALIASES = {"level", "groundwater_level", "groundwaterlevel", "water_level", "waterlevel", "y", "measurement", "value"}
DATE_ALIASES = {"date", "date_time", "datetime", "timestamp", "time_date"}
UNIT_ALIASES = {"unit", "units", "measurement_unit"}
LOCATION_ALIASES = {"location", "well", "well_name", "wellname", "site"}


def _normalize(name: str) -> str:
    return str(name).strip().lower().replace(" ", "").replace("-", "_")


def _find_column(columns: list[str], aliases: set[str]) -> str | None:
    normalized = {_normalize(column): column for column in columns}
    for alias in aliases:
        if alias in normalized:
            return normalized[alias]
    return None


def _optional_string(value: Any) -> str | None:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return None
    text = str(value).strip()
    return text if text and text.lower() != "nan" else None


def parse_dataframe(df: pd.DataFrame, filename: str) -> tuple[list[dict], list[str]]:
    if df.empty:
        raise ValidationError(f"The uploaded file '{filename}' contains no data rows.")
    columns = [str(column) for column in df.columns]
    time_column = _find_column(columns, TIME_ALIASES)
    level_column = _find_column(columns, LEVEL_ALIASES)
    date_column = _find_column(columns, DATE_ALIASES)
    unit_column = _find_column(columns, UNIT_ALIASES)
    location_column = _find_column(columns, LOCATION_ALIASES)

    if level_column is None:
        raise ValidationError(
            f"Could not identify a groundwater level column in '{filename}'. "
            "Expected a column such as 'level', 'groundwater_level', or 'value'."
        )

    warnings: list[str] = []
    records: list[dict] = []

    if time_column is None and date_column is not None:
        try:
            parsed_dates = pd.to_datetime(df[date_column], errors="coerce")
            if parsed_dates.notna().all():
                origin = parsed_dates.iloc[0]
                generated = (parsed_dates - origin).dt.total_seconds() / 86400.0
                records_holder: list[float] = [float(value) for value in generated]
                warnings.append("Time position in days was derived from the date column relative to the first row.")
            else:
                records_holder = []
        except Exception:
            records_holder = []
        if not records_holder:
            raise ValidationError(
                f"Could not identify a numeric time-position column in '{filename}'. "
                "Expected a column such as 'time_position', 'day', or 'time'."
            )
    elif time_column is None:
        raise ValidationError(
            f"Could not identify a numeric time-position column in '{filename}'. "
            "Expected a column such as 'time_position', 'day', or 'time'."
        )
    else:
        records_holder = []

    for row_number, (_, row) in enumerate(df.iterrows()):
        if time_column is not None:
            raw_time = row[time_column]
        else:
            raw_time = records_holder[row_number]
        try:
            time_value = float(raw_time)
        except (TypeError, ValueError) as exc:
            raise ValidationError(
                f"Row {row_number + 2}: time position '{raw_time}' is not a valid number."
            ) from exc
        if not math.isfinite(time_value):
            raise ValidationError(f"Row {row_number + 2}: time position must be finite.")

        raw_level = row[level_column]
        try:
            level_value = float(raw_level)
        except (TypeError, ValueError) as exc:
            raise ValidationError(f"Row {row_number + 2}: groundwater level '{raw_level}' is not a valid number.") from exc
        if not math.isfinite(level_value):
            raise ValidationError(f"Row {row_number + 2}: groundwater level must be finite.")

        records.append(
            {
                "time_position": time_value,
                "level": level_value,
                "date_time": _optional_string(row[date_column]) if date_column else None,
                "unit": _optional_string(row[unit_column]) if unit_column else None,
                "location": _optional_string(row[location_column]) if location_column else None,
            }
        )

    if len(records) > 5000:
        raise ValidationError("Uploaded datasets are limited to 5000 measurements.")
    inferred_unit = next((record["unit"] for record in records if record["unit"]), None)
    if inferred_unit:
        warnings.append(f"Measurement unit was read from the file: {inferred_unit}.")
    return records, warnings
