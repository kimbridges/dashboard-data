# dashboard-data

Small data files read by the dashboards on [kimbridges.info](https://kimbridges.info).

A dashboard page is published once. Each time it opens, it reads its data
file from this repo, so the page stays current without being republished.
Nothing private belongs here: this repo is public.

## cherry_japan.json

Read by the Cherry Japan 2027 dashboard.

| Part | What it holds | Who writes it |
|---|---|---|
| `forecast` | Each forecast issue of the opening and full-bloom dates for Tokyo and Kyoto, oldest first, and when the forecast was last checked | The scheduled task, with `tools/update_cherry.py`; also `dashboard_data.R` |
| `actual` | The opening dates once the Japan Meteorological Agency announces them | The scheduled task |
| `history` | Earliest, latest and normal opening dates, 2011 to 2026 | `dashboard_data.R` |
| `places`, `crowding` | Where each kind of cherry is in its window, counted in days from the opening, and how crowded each place gets | `dashboard_data.R`, from the project's own tables |

`dashboard_data.R` lives with the cherry_japan project on Kim's computer.
When it pushes, it keeps any forecast rows and announced dates already here.

## cherry_dts.json

Read by the same dashboard, which uses it to work out its own estimate of the opening dates.

| Part | What it holds |
|---|---|
| `k`, `start`, `slope`, `threshold`, `usual_winter` | The method's fitted settings for each city: the temperature constant, the day the count begins, how far a warm winter moves that day, the sum to reach, and the usual December-January temperature |
| `ranges` | How far off the method was at each point of past seasons (1984 to 2026). This sets the date range the page shows |
| `station` | This season's daily mean temperatures at the city's weather station, so far |
| `members` | Daily temperatures of the last 15 seasons, used in turn for weather not yet known |
| `offset` | What to add to an Open-Meteo temperature to bring it to the station's level, by month |
| `check` | Worked cases, so the page can confirm its arithmetic matches the R code |

Written by `cherry_dts_estimate.R` (cherry_japan project, Kim's computer). The page fills in the days
after the last station reading from Open-Meteo, so it keeps working when this file isn't refreshed.

## Rules for an update

- Forecast rows are added, never removed or changed.
- `tools/update_cherry.py` refuses dates that don't look right. A refusal
  means a person should look; it is not to be worked around.
- If the forecast page can't be read with confidence, record only the check
  (`--checked`) or change nothing.
