#!/usr/bin/env python3
"""Generate the public 14-day window from AY_BOSLUK_VERI."""
import argparse
import base64
import gzip
import json
import os
from datetime import date, datetime, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

ISTANBUL = ZoneInfo("Europe/Istanbul")
CITIES = ("Istanbul", "Ankara", "Izmir", "Bursa")
OUTPUT = Path(__file__).resolve().parents[1] / "ay-bosluk-saatleri/data.json"
LOW_COVERAGE = 21


def midnight(day):
    return datetime.combine(day, time.min, ISTANBUL)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--date", type=date.fromisoformat, default=datetime.now(ISTANBUL).date())
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()

    try:
        raw = base64.b64decode(os.environ["AY_BOSLUK_VERI"], validate=True)
        source = json.loads(gzip.decompress(raw))
        coverage_start = date.fromisoformat(source["valid_from"])
        coverage_end = date.fromisoformat(source["valid_until"]) + timedelta(days=1)
        if coverage_end <= coverage_start or args.date < coverage_start:
            raise ValueError
        window_end = min(args.date + timedelta(days=14), coverage_end)
        lower, upper = midnight(args.date), midnight(window_end)
        cities = {}
        for city in CITIES:
            selected = []
            for start, end, sign in source["cities"][city]:
                start_time, end_time = map(datetime.fromisoformat, (start, end))
                if any(t.utcoffset() != timedelta(hours=3) for t in (start_time, end_time)):
                    raise ValueError
                if start_time >= end_time or not isinstance(sign, str) or not sign:
                    raise ValueError
                if lower < upper and start_time < upper and end_time > lower:
                    selected.append([start, end, sign])
            cities[city] = sorted(selected)

        result = {
            "updated": args.date.isoformat(),
            "window_end": window_end.isoformat(),
            "cities": cities,
        }
    except (KeyError, TypeError, ValueError, OSError, EOFError):
        parser.exit(1, "AY_BOSLUK_VERI eksik, geçersiz veya istenen tarihi kapsamıyor.\n")

    args.output.write_text(json.dumps(result, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    remaining = max(0, (coverage_end - args.date).days)
    print(f"Kalan takvim günü: {remaining}. Haftalık dosya oluşturuldu.", flush=True)
    if remaining < LOW_COVERAGE:
        parser.exit(2, "21 günden az veri kaldı. AY_BOSLUK_VERI güncellenmeli.\n")


if __name__ == "__main__":
    main()
