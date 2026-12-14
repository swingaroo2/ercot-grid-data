from pathlib import Path

import pandas as pd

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


def test_column_names_match_spec_unordered():
    data_frame = pd.read_csv(TEST_DATA_PATH)
    actual_columns = data_frame.columns.tolist()
    assert set(actual_columns) == set(EXPECTED_COLUMNS)


def test_all_cells_have_a_value():
    pass


# Checks
# - all times are unique
# * the first row is 00:00 and the last row is 23:55
# - all times increase in 5 minute intervals (use UTC to not get got by DST)
# - all times are in Central Time
# - the filename and date in each row must match each other
# - all column titles match the spec (spec: Time,Coal and Lignite,Hydro,Nuclear,Power Storage,Solar,Wind,Natural Gas,Other)
# - all cells have a value
# - all cells not under power storage have nonnegative values
# * all power columns hold numbers
