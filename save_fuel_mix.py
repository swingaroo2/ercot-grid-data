from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from gridstatus import Ercot

today = datetime.now(ZoneInfo("America/Chicago")).date()
yesterday = (today - timedelta(days=1)).isoformat()

fuel_mix = Ercot().get_fuel_mix(yesterday)

out_dir = Path("data")
out_dir.mkdir(exist_ok=True)
out_file = out_dir / f"fuel_mix_{yesterday}.csv"
fuel_mix.to_csv(out_file, index=False)

print(f"Saved {len(fuel_mix)} rows to {out_file}")
