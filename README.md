# ERCOT Grid Data

[![ERCOT data tests](https://github.com/swingaroo2/ercot-grid-data/actions/workflows/tests.yml/badge.svg)](https://github.com/swingaroo2/ercot-grid-data/actions/workflows/tests.yml)

A small Python pipeline that saves one day of Texas power grid data every day. It pulls ERCOT's fuel mix (how much power each source was producing, every 5 minutes), runs 10 data checks on each day with pytest, and keeps only the days that pass. It runs unattended on a Raspberry Pi, with Discord alerts and an outside watchdog.

## How it works

Every hour at :30, cron on the Pi starts `daily_run.py`, which:

1. Checks free disk space, and stops with an alert if it's low.
2. Moves any file left in `data/tmp/` by an interrupted run to `data/failed/`.
3. Reports any day since the start date that never made it into `data/` (a gap).
4. Stops if yesterday is already saved. This is what most hourly runs do.
5. Downloads yesterday's fuel mix with [gridstatus](https://github.com/gridstatus/gridstatus), up to 3 tries, 60 seconds each.
6. Saves it to `data/tmp/` and runs the 10 checks on that exact file.
7. Moves it to `data/` if every check passes, or to `data/failed/` if any fails.

Every ending goes to `logs/daily_run.log`. CRITICAL lines (gaps, low disk space, unexpected errors) also go to Discord. Each run pings [Healthchecks.io](https://healthchecks.io) when it starts and when it ends, so a run that never starts, or starts and gets stuck, sends an email.

## The checks

Each saved day must pass all 10 (`tests/test_fuel_mix.py`):

- The column titles match the spec.
- Every cell has a value.
- Every power column holds numbers.
- Every source except Power Storage is zero or more. Batteries go negative while charging.
- Every time is unique, even when written with different offsets.
- Every time matches the exact format, such as `2026-12-12 00:00:00-06:00`.
- Every time is in Central Time, judged by the offset Central had at that moment.
- Times go up in steps of exactly 5 minutes, compared in UTC so daylight saving can't interfere.
- The first row is 00:00 and the last row is 23:55.
- Every row's date matches the date in the filename.

## Run it yourself

Needs Python 3.10 or newer. Tested on Python 3.12 (Linux laptop) and 3.11 (Raspberry Pi 3, Debian 12).

```
git clone https://github.com/swingaroo2/ercot-grid-data.git
cd ercot-grid-data
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

For alerts, create `secrets.ini` in the project folder. Git ignores it, so the URLs stay private.

```
[alerts]
discord_webhook_url = https://discord.com/api/webhooks/...
healthchecks_ping_url = https://hc-ping.com/...
```

To run without alerts, set `REQUIRE_ALERTS = False` in `daily_run.py`.

Run it once by hand:

```
.venv/bin/python daily_run.py
```

To run it every hour, add a cron line like this (`crontab -e`). `flock` skips a run if the last one is still going.

```
30 * * * * flock -n /tmp/ercot-daily-run.lock $HOME/ercot-grid-data/.venv/bin/python $HOME/ercot-grid-data/daily_run.py > /dev/null 2>> $HOME/ercot-grid-data/logs/cron_stderr.log
```

One limit to know: ERCOT's fuel mix only goes back to yesterday, so a day that's missed can't be downloaded later. That's why the script retries every hour and reports gaps.

## Run the tests

```
.venv/bin/python -m pytest tests
```

With no options, the checks read the sample day in `tests/data_files/fuel_mix_2026-12-12.csv`. To check any other file:

```
.venv/bin/python -m pytest tests --data-file=data/fuel_mix_2026-12-18.csv
```

Keep the date in the filename. One check compares it with every row.

## The chart

![ERCOT fuel mix on December 12, 2026](charts/fuel_mix_2026-12-12.png)

`chart_fuel_mix.py` draws the sample day. The top chart stacks seven sources. Batteries get their own chart below, because they go negative while charging and can't be stacked. Both charts use the same MW scale, so the battery line doesn't look bigger than it is.

On December 12, solar peaked around 2:45 PM while wind and natural gas were low and batteries were charging. After about 4 PM, solar dropped off, and wind, natural gas, and battery discharge rose to fill the gap.

## What I learned about the grid

I knew the Texas grid used fossil fuels as part of its fuel mix, but didn't know natural gas was so much bigger a producer than coal. On my sample day, it supplied about 9,000 to 23,000 MW, against roughly 4,000 to 6,000 for coal. It was also fascinating to see hard data showing grid activity revolving around solar, which backed up my general knowledge that Texas is a big solar player. Batteries charge during the midday solar peak and discharge before and after it. Natural gas ramps up to cover the gap as solar fades.

## Design decisions

- **One file per day.** Easy to see each new day arrive, and the checks read one day at a time.
- **Only files that passed reach `data/`.** New files wait in `data/tmp/` and move with `os.replace`, which can't be left half done. Anything that reads `data/` can trust it without checking again.
- **Yesterday, not today.** Today isn't finished. Runs start at :30 to give ERCOT time to post the last readings.
- **The run script hands the tests an exact file.** The tests never work out "yesterday" themselves, so two pieces of code can't land on different days.
- **Retry only network errors.** Other errors won't fix themselves, so they're logged at CRITICAL with a traceback.
- **Report each gap once.** Every run checks every day since the start date, and known gaps go in `data/gaps.txt`, so a Pi that was off for days sends one alert.
- **Start and end pings.** Healthchecks.io can tell "never ran" apart from "ran and got stuck."
- **Secrets stay out of git and out of the logs.** URLs live in a git-ignored file, and network errors are logged by type only, because their messages include the URL.

## How I used AI

- I design each check: what it catches, what its failure message says, and the expected result before any code exists.
- An AI coding assistant in VS Code writes the code from that design, following this repo's rules in `.github/copilot-instructions.md`, such as making the smallest edit and asking about gaps before filling them.
- I review the code against my design, with Claude as a second reviewer, then prove each check fails on planted bad data.

Two examples: the AI's first uniqueness check passed on a file with four duplicates, because a first row in a different date format made pandas silently skip the other times. I fixed it by reading every time with one fixed format. Later, the AI caught that error messages from `requests` include the full URL, which would have written the secret webhook and ping URLs into the log.
