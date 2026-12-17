import re
from datetime import timedelta
from pathlib import Path

import pandas as pd
import pytest

TEST_DATA = "fuel_mix_2026-12-12.csv"
TEST_DATA_PATH = Path(__file__).parent / "data_files" / TEST_DATA

EXPECTED_COLUMNS = [
    "Time",
    "Coal and Lignite",
    "Hydro",
    "Nuclear",
    "Power Storage",
    "Solar",
    "Wind",
    "Natural Gas",
    "Other",
]

EXPECTED_DATETIME_FORMAT = "%Y-%m-%d %H:%M:%S%z"


@pytest.fixture
def fuel_mix():
    return pd.read_csv(TEST_DATA_PATH)


def test_column_names_match_spec_unordered(fuel_mix):
    actual_columns = fuel_mix.columns.tolist()
    assert set(actual_columns) == set(EXPECTED_COLUMNS)


def test_no_cells_missing_a_value(fuel_mix):
    blank_cell_sums = fuel_mix.isna().sum()
    with_empty_cells = blank_cell_sums[blank_cell_sums > 0]
    columns_with_missing_values = with_empty_cells.to_dict()
    assert columns_with_missing_values == {}


def test_all_power_columns_hold_numbers(fuel_mix):
    power_columns = fuel_mix.drop(columns=["Time"])
    non_numeric_counts = {
        column: int(pd.to_numeric(power_columns[column], errors="coerce").isna().sum())
        for column in power_columns.columns
    }
    non_numeric_counts = {
        column: count for column, count in non_numeric_counts.items() if count > 0
    }
    assert non_numeric_counts == {}


def test_all_cells_outside_power_storage_are_nonnegative(fuel_mix):
    power_columns = fuel_mix.drop(columns=["Power Storage", "Time"])
    negative_counts = {
        column: int((pd.to_numeric(power_columns[column], errors="coerce") < 0).sum())
        for column in power_columns.columns
    }
    negative_counts = {
        column: count for column, count in negative_counts.items() if count > 0
    }
    assert negative_counts == {}


def test_all_times_are_unique(fuel_mix):
    times = pd.to_datetime(
        fuel_mix["Time"], format=EXPECTED_DATETIME_FORMAT, errors="coerce", utc=True
    )
    times = times.dropna().tolist()
    duplicate_count = len(times) - len(set(times))
    assert duplicate_count == 0, f"{duplicate_count} duplicated timestamps"


def test_all_times_increase_in_five_minute_steps(fuel_mix):
    time_values = fuel_mix["Time"]
    times = pd.to_datetime(
        time_values, format=EXPECTED_DATETIME_FORMAT, errors="coerce", utc=True
    )
    bad_steps = (times.diff() != timedelta(minutes=5)).iloc[1:]
    bad_times = time_values.iloc[1:].astype("string").fillna("")[bad_steps]
    assert bad_times.empty, (
        f"{len(bad_times)} non-five-minute steps, first at {bad_times.iloc[0]}"
    )


def test_all_times_are_formatted_to_spec(fuel_mix):
    time_text = fuel_mix["Time"].astype("string")
    matches_shape = time_text.str.fullmatch(
        r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}[+-]\d{2}:\d{2}"
    ).fillna(False)
    parsed_times = pd.to_datetime(
        fuel_mix["Time"], format=EXPECTED_DATETIME_FORMAT, errors="coerce", utc=True
    )
    bad_count = int((~matches_shape | parsed_times.isna()).sum())
    assert bad_count == 0, f"{bad_count} timestamps do not match spec format"


def test_all_times_are_in_central_time(fuel_mix):
    time_values = fuel_mix["Time"]
    written_offsets = (
        time_values.astype("string")
        .str.extract(r"([+-]\d{2}:?\d{2})$", expand=False)
        .str.replace(":", "", regex=False)
    )
    central_times = pd.to_datetime(
        time_values, format=EXPECTED_DATETIME_FORMAT, errors="coerce", utc=True
    ).dt.tz_convert("US/Central")
    central_offsets = central_times.dt.strftime("%z")
    is_bad_time = (
        written_offsets.isna()
        | central_offsets.isna()
        | written_offsets.ne(central_offsets)
    )
    bad_times = time_values.astype("string").fillna("")[is_bad_time]
    assert bad_times.empty, (
        f"{len(bad_times)} times not in Central Time, first at {bad_times.iloc[0]}"
    )


def test_first_and_last_times_are_midnight_and_2355_in_central_time(fuel_mix):
    assert not fuel_mix.empty, "file has no rows"
    times = pd.to_datetime(
        fuel_mix["Time"], format=EXPECTED_DATETIME_FORMAT, errors="coerce", utc=True
    ).dt.tz_convert("US/Central")
    time_text = times.dt.strftime("%H:%M:%S")
    first_value = fuel_mix["Time"].iloc[0]
    last_value = fuel_mix["Time"].iloc[-1]
    first_text = "" if pd.isna(first_value) else str(first_value)
    last_text = "" if pd.isna(last_value) else str(last_value)

    assert time_text.iloc[0] == "00:00:00" and time_text.iloc[-1] == "23:55:00", (
        f"first row is {first_text}, last row is {last_text}"
    )


def test_all_row_dates_match_filename_date(fuel_mix):
    time_values = fuel_mix["Time"]
    filename_match = re.search(r"\d{4}-\d{2}-\d{2}", TEST_DATA)
    filename_date = filename_match.group() if filename_match else ""
    central_times = pd.to_datetime(
        time_values, format=EXPECTED_DATETIME_FORMAT, errors="coerce", utc=True
    ).dt.tz_convert("US/Central")
    row_dates = central_times.dt.strftime("%Y-%m-%d")
    is_bad_date = row_dates.ne(filename_date)
    bad_times = time_values.astype("string").fillna("")[is_bad_date]
    assert bad_times.empty, (
        f"{len(bad_times)} row dates do not match {TEST_DATA}, "
        f"first at {bad_times.iloc[0]}"
    )
