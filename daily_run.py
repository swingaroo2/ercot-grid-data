import logging
import os
import subprocess
import sys
import time
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import requests
from gridstatus import Ercot

PROJECT_DIR = Path(__file__).resolve().parent
DATA_DIR = PROJECT_DIR / "data"
TMP_DIR = DATA_DIR / "tmp"
FAILED_DIR = DATA_DIR / "failed"
TESTS_DIR = PROJECT_DIR / "tests"
LOGS_DIR = PROJECT_DIR / "logs"
GAPS_FILE = DATA_DIR / "gaps.txt"
START_DATE = "2026-12-18"  # first day the daily run saved a file

LOGS_DIR.mkdir(exist_ok=True)
logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)
formatter = logging.Formatter("%(asctime)s %(levelname)s %(message)s")
for handler in [
    logging.FileHandler(LOGS_DIR / "daily_run.log"),
    logging.StreamHandler(sys.stdout),
]:
    handler.setFormatter(formatter)
    logger.addHandler(handler)

try:
    leftovers = sorted(p for p in TMP_DIR.glob("*") if p.is_file())
    if leftovers:
        FAILED_DIR.mkdir(parents=True, exist_ok=True)
    for leftover in leftovers:
        os.replace(leftover, FAILED_DIR / leftover.name)
        logger.warning(
            f"Leftover from an interrupted run: moved data/tmp/{leftover.name} "
            "to data/failed/"
        )

    today = datetime.now(ZoneInfo("America/Chicago")).date()
    yesterday = (today - timedelta(days=1)).isoformat()
    file_name = f"fuel_mix_{yesterday}.csv"

    gaps_text = GAPS_FILE.read_text() if GAPS_FILE.exists() else ""
    known_gaps = set(gaps_text.split())
    new_gaps = []
    day = date.fromisoformat(START_DATE)
    while day <= today - timedelta(days=2):
        if (
            not (DATA_DIR / f"fuel_mix_{day}.csv").exists()
            and day.isoformat() not in known_gaps
        ):
            new_gaps.append(day.isoformat())
        day += timedelta(days=1)
    if new_gaps:
        logger.critical(f"Gaps (can no longer be downloaded): {', '.join(new_gaps)}")
        with GAPS_FILE.open("a") as f:
            if gaps_text and not gaps_text.endswith("\n"):
                f.write("\n")
            f.write("".join(f"{gap}\n" for gap in new_gaps))

    final_file = DATA_DIR / file_name
    if final_file.exists():
        logger.info(f"{yesterday} is already done: {final_file} exists")
        sys.exit(0)

    for attempt, wait in enumerate([30, 60, None], start=1):
        try:
            fuel_mix = Ercot().get_fuel_mix(yesterday)
            break
        except requests.RequestException as e:
            if wait is None:
                logger.error(f"{yesterday}: download failed after {attempt} tries: {e}")
                continue
            logger.warning(
                f"{yesterday}: download try {attempt} failed: {e}; retrying in {wait} s"
            )
            time.sleep(wait)
    else:
        sys.exit(1)

    TMP_DIR.mkdir(parents=True, exist_ok=True)
    tmp_file = TMP_DIR / file_name
    fuel_mix.to_csv(tmp_file, index=False)

    result = subprocess.run(
        [
            sys.executable, "-m", "pytest", str(TESTS_DIR), f"--data-file={tmp_file}",
            "-q", "--tb=no", "-rfE",
        ],
        cwd=PROJECT_DIR,
        env={**os.environ, "COLUMNS": "500"},
        capture_output=True,
        text=True,
        check=False,
    )
    exit_code = result.returncode

    if exit_code == 0:
        os.replace(tmp_file, final_file)
        logger.info(f"Checks passed (pytest exit code {exit_code}): moved to {final_file}")
    else:
        FAILED_DIR.mkdir(parents=True, exist_ok=True)
        failed_file = FAILED_DIR / file_name
        os.replace(tmp_file, failed_file)
        output = result.stdout + result.stderr
        output_lines = [line for line in output.splitlines() if line.strip()]
        last_line = output_lines[-1] if output_lines else "no pytest output"
        details = []
        for line in output_lines:
            if line.startswith(("FAILED ", "ERROR ")):
                node_id, _, message = line.split(" ", 1)[1].partition(" - ")
                test_name = node_id.split("::", 1)[-1]
                message = message.removeprefix("AssertionError: ")
                details.append(f"{test_name}: {message}" if message else test_name)
        if not details:
            details.append(last_line)
        logger.error(
            f"{yesterday}: checks failed ({last_line}; pytest exit code {exit_code}), "
            "moved to data/failed/"
            + "".join(f"\n    {detail}" for detail in details)
        )
except Exception as e:
    logger.critical(f"Unexpected error: {e!r}", exc_info=True)
    sys.exit(1)
