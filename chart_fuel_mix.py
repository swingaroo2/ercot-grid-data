from pathlib import Path

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd

DATE = "2026-12-12"
EXPECTED_DATETIME_FORMAT = "%Y-%m-%d %H:%M:%S%z"
CENTRAL = "US/Central"
MW_STEP = 5000

# Stacked bottom to top in this order.
SOURCE_COLORS = {
    "Nuclear": "#6a4ce2",
    "Coal and Lignite": "#f47230",
    "Natural Gas": "#00b870",
    "Wind": "#5ab4f0",
    "Solar": "#f2a600",
    "Hydro": "#1746a0",
    "Other": "#ee7fac",
}

fuel_mix = pd.read_csv(f"tests/data_files/fuel_mix_{DATE}.csv")
times = pd.to_datetime(
    fuel_mix["Time"], format=EXPECTED_DATETIME_FORMAT, utc=True
).dt.tz_convert(CENTRAL)
sources = fuel_mix[list(SOURCE_COLORS)]
storage = fuel_mix["Power Storage"]

# Round each chart's limits out to the next 5,000 MW.
top_max = np.ceil(sources.sum(axis=1).max() / MW_STEP) * MW_STEP
bottom_min = np.floor(storage.min() / MW_STEP) * MW_STEP
bottom_max = np.ceil(storage.max() / MW_STEP) * MW_STEP

# Heights proportional to the MW each chart covers give both the same scale.
fig, (top, bottom) = plt.subplots(
    2,
    sharex=True,
    figsize=(12, 9),
    height_ratios=[top_max, bottom_max - bottom_min],
    layout="constrained",
)

top.stackplot(times, sources.T, labels=sources.columns, colors=SOURCE_COLORS.values())
top.set_ylim(0, top_max)
top.set_title(f"ERCOT fuel mix, {DATE}")
top.legend(loc="upper left", bbox_to_anchor=(1, 1), reverse=True, frameon=False)

bottom.axhline(0, color="gray", linewidth=1)
bottom.plot(times, storage, color="black")
bottom.set_ylim(bottom_min, bottom_max)
bottom.set_title(f"Power Storage, {DATE} (above zero = discharging, below = charging)")
bottom.set_xlabel("Central Time")
bottom.xaxis.set_major_locator(mdates.HourLocator(interval=3, tz=CENTRAL))
bottom.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M", tz=CENTRAL))

for ax in (top, bottom):
    ax.set_ylabel("MW")
    ax.yaxis.set_major_locator(mticker.MultipleLocator(MW_STEP))
    ax.yaxis.set_major_formatter("{x:,.0f}")
    ax.margins(x=0)

out_file = Path(f"charts/fuel_mix_{DATE}.png")
out_file.parent.mkdir(exist_ok=True)
fig.savefig(out_file, dpi=150)
print(f"Saved {out_file}")
