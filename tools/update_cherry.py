#!/usr/bin/env python3
"""Update cherry_japan.json, the data file behind the Cherry Japan dashboard.

Used by the scheduled task that checks the bloom forecast. It changes only
the forecast part of the file and the announced opening dates. It never
removes a forecast row, and it refuses dates that don't look right.

  python3 tools/update_cherry.py --checked
      Record that the forecast was looked at and nothing new was found.

  python3 tools/update_cherry.py --forecast ISSUED TOKYO_OPEN TOKYO_FULL KYOTO_OPEN KYOTO_FULL
      Add a forecast issue (dates as YYYY-MM-DD). Source defaults to JMC.

  python3 tools/update_cherry.py --actual Tokyo 2027-03-20
      Record the opening date the Japan Meteorological Agency announced.

Exit code 0: the file was written. 2: refused, with the reason printed.
"""
import argparse
import datetime as dt
import json
import pathlib
import sys

FILE = pathlib.Path(__file__).resolve().parent.parent / "cherry_japan.json"
YEAR = 2027
OPEN_FROM, OPEN_TO = dt.date(YEAR, 3, 5), dt.date(YEAR, 4, 15)   # wider than any year since 1953
GAP_MIN, GAP_MAX = 3, 14                                         # days from opening to full bloom


def refuse(why):
    print("REFUSED: " + why)
    sys.exit(2)


def day(text, label):
    try:
        return dt.date.fromisoformat(text)
    except ValueError:
        refuse(f"{label} is not a date written as YYYY-MM-DD: {text!r}")


def check_open(d, label):
    if not (OPEN_FROM <= d <= OPEN_TO):
        refuse(f"{label} {d} is outside {OPEN_FROM} to {OPEN_TO}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--checked", action="store_true")
    ap.add_argument("--forecast", nargs=5, metavar=("ISSUED", "TOKYO_OPEN", "TOKYO_FULL", "KYOTO_OPEN", "KYOTO_FULL"))
    ap.add_argument("--source", default="JMC")
    ap.add_argument("--actual", nargs=2, metavar=("CITY", "DATE"))
    ap.add_argument("--by", default="scheduled task (cloud)")
    a = ap.parse_args()
    if not (a.checked or a.forecast or a.actual):
        refuse("nothing to do; give --checked, --forecast or --actual")

    data = json.loads(FILE.read_text(encoding="utf-8"))
    if data.get("schema") != 1 or data.get("dashboard") != "cherry_japan":
        refuse("this is not the schema 1 cherry_japan file")
    now = dt.datetime.now(dt.timezone.utc)
    today = now.date()
    series = data["forecast"]["series"]
    changed = []

    if a.forecast:
        issued, t_open, t_full, k_open, k_full = (day(x, n) for x, n in zip(
            a.forecast, ("issue date", "Tokyo opening", "Tokyo full bloom", "Kyoto opening", "Kyoto full bloom")))
        if issued > today + dt.timedelta(days=1):
            refuse(f"issue date {issued} is in the future")
        if series and issued < dt.date.fromisoformat(max(r["issued"] for r in series)):
            refuse(f"issue date {issued} is older than the newest row already in the file")
        check_open(t_open, "Tokyo opening")
        check_open(k_open, "Kyoto opening")
        for city, o, f in (("Tokyo", t_open, t_full), ("Kyoto", k_open, k_full)):
            if not (GAP_MIN <= (f - o).days <= GAP_MAX):
                refuse(f"{city} full bloom {f} is {(f - o).days} days after opening {o}; expected {GAP_MIN} to {GAP_MAX}")
        row = {"issued": issued.isoformat(), "source": a.source,
               "tokyo_open": t_open.isoformat(), "tokyo_full": t_full.isoformat(),
               "kyoto_open": k_open.isoformat(), "kyoto_full": k_full.isoformat()}
        same = [r for r in series if r["issued"] == row["issued"]]
        if same and same[0] == row:
            print("That forecast issue is already in the file; only the check time changes.")
        elif same:
            refuse(f"an issue dated {row['issued']} is already in the file with different dates; a person should look")
        else:
            series.append(row)
            series.sort(key=lambda r: r["issued"])
            changed.append("forecast issue " + row["issued"])
        data["forecast"]["checked_at"] = now.strftime("%Y-%m-%dT%H:%M:%SZ")

    if a.actual:
        city, d = a.actual[0], day(a.actual[1], "announced opening")
        if city not in ("Tokyo", "Kyoto"):
            refuse("the city must be Tokyo or Kyoto")
        check_open(d, city + " announced opening")
        if d > today + dt.timedelta(days=1):
            refuse(f"{city} announced opening {d} is in the future; an announcement is of a day that has come")
        key = city.lower() + "_open"
        old = data["actual"].get(key)
        if old and old != d.isoformat():
            refuse(f"{city} already has an announced opening of {old}; a person should look")
        if not old:
            data["actual"][key] = d.isoformat()
            changed.append(f"{city} announced opening {d}")
        data["forecast"]["checked_at"] = now.strftime("%Y-%m-%dT%H:%M:%SZ")

    if a.checked:
        data["forecast"]["checked_at"] = now.strftime("%Y-%m-%dT%H:%M:%SZ")

    data["updated_at"] = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    data["updated_by"] = a.by
    FILE.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("WRITTEN: " + ("; ".join(changed) if changed else "check time only"))


if __name__ == "__main__":
    main()
