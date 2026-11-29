"""One-off load of the daily archive. Not scheduled: run it once per district.

    python -m app.jobs.load_archive                      # both series, every district
    python -m app.jobs.load_archive gasabo huye          # only these districts
    python -m app.jobs.load_archive --series discharge   # only river discharge

Series: rain (since 1991) and discharge (river discharge, since 1997).
Safe to re-run: it continues from the last stored day. After this, requests
keep the archive up to date on their own.

One year is one request, which Open-Meteo counts as ~26 calls. Open-Meteo
allows 5,000 calls/hour, so pausing 20 s between requests (~4,700/hour)
stays under it. Per district, rain costs ~950 calls (~12 minutes) and
discharge ~780 (~10 minutes). The daily budget (8,000) covers about 4
districts of both: when it runs out, the command stops; run it again the
next day to continue.
"""

import argparse
import asyncio
import logging
from datetime import UTC, datetime

from app.db.session import SessionLocal
from app.service.archive import service as archive
from app.service.districts import DISTRICTS
from app.service.quota.service import QuotaExceededError

PAUSE_SECONDS = 20

log = logging.getLogger("load_archive")


async def main(series: list[archive.Series], districts: list[str]) -> int:
    until = archive.yesterday(datetime.now(UTC))
    failures = 0
    with SessionLocal() as session:
        for district in districts:
            for s in series:
                try:
                    days = await archive.load(
                        session, s, district, until, pause_seconds=PAUSE_SECONDS
                    )
                    log.info("series=%s district=%s days=%d", s.name, district, days)
                except QuotaExceededError:
                    log.error("daily budget reached; re-run tomorrow to continue")
                    return 1
                except Exception:  # one bad district must not stop the others
                    failures += 1
                    log.exception("load failed series=%s district=%s", s.name, district)
    return failures


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="python -m app.jobs.load_archive")
    parser.add_argument("districts", nargs="*", help="default: every district")
    parser.add_argument("--series", choices=archive.SERIES, help="default: both")
    args = parser.parse_args()
    if unknown := set(args.districts) - set(DISTRICTS):
        parser.error(f"unknown districts: {sorted(unknown)}")
    return args


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    args = parse_args()
    series = (
        [archive.SERIES[args.series]] if args.series else [*archive.SERIES.values()]
    )
    raise SystemExit(
        1 if asyncio.run(main(series, args.districts or [*DISTRICTS])) else 0
    )
