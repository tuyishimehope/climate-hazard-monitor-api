"""One-off load of daily rain since 1991. Not scheduled: run it once per district.

    python -m app.jobs.load_rain_archive            # every district
    python -m app.jobs.load_rain_archive gasabo     # only these

Safe to re-run: it continues from the last stored day. After this, requests
keep the archive up to date on their own.

One year is one request, which Open-Meteo counts as ~26 calls. Pausing
between requests stays under its 600 calls/minute limit. A district costs
~950 calls, so the daily budget covers about 8 districts per day.
"""

import asyncio
import logging
import sys
from datetime import UTC, datetime

from app.db.session import SessionLocal
from app.service.quota.service import QuotaExceededError
from app.service.rain_archive import service as archive
from app.service.rainfall.districts import DISTRICTS

PAUSE_SECONDS = 3

log = logging.getLogger("load_rain_archive")


async def main(districts: list[str]) -> int:
    until = archive.yesterday(datetime.now(UTC))
    failures = 0
    with SessionLocal() as session:
        for district in districts:
            try:
                days = await archive.load(
                    session, district, until, pause_seconds=PAUSE_SECONDS
                )
                log.info("district=%s days stored=%d", district, days)
            except QuotaExceededError:
                log.error("daily budget reached; re-run tomorrow to continue")
                return 1
            except Exception:  # one bad district must not stop the others
                failures += 1
                log.exception("load failed district=%s", district)
    return failures


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    names = sys.argv[1:] or list(DISTRICTS)
    if unknown := set(names) - set(DISTRICTS):
        raise SystemExit(f"Unknown districts: {sorted(unknown)}")
    raise SystemExit(1 if asyncio.run(main(names)) else 0)
