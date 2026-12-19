import os
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from gridstatus import Ercot

PROJECT_DIR = Path(__file__).resolve().parent
DATA_DIR = PROJECT_DIR / "data"
TMP_DIR = DATA_DIR / "tmp"
FAILED_DIR = DATA_DIR / "failed"
TESTS_DIR = PROJECT_DIR / "tests"

today = datetime.now(ZoneInfo("America/Chicago")).date()
yesterday = (today - timedelta(days=1)).isoformat()
file_name = f"fuel_mix_{yesterday}.csv"

final_file = DATA_DIR / file_name
if final_file.exists():
    print(f"{yesterday} is already done: {final_file} exists")
    sys.exit(0)

fuel_mix = Ercot().get_fuel_mix(yesterday)

TMP_DIR.mkdir(parents=True, exist_ok=True)
tmp_file = TMP_DIR / file_name
fuel_mix.to_csv(tmp_file, index=False)

result = subprocess.run(
    [sys.executable, "-m", "pytest", str(TESTS_DIR), f"--data-file={tmp_file}"],
    cwd=PROJECT_DIR,
    check=False,
)
exit_code = result.returncode

if exit_code == 0:
    os.replace(tmp_file, final_file)
    print(f"Checks passed (pytest exit code {exit_code}): moved to {final_file}")
else:
    FAILED_DIR.mkdir(parents=True, exist_ok=True)
    failed_file = FAILED_DIR / file_name
    os.replace(tmp_file, failed_file)
    print(f"Checks failed (pytest exit code {exit_code}): moved to {failed_file}")
