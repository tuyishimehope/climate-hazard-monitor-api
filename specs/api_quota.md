# API quota (Open-Meteo usage)

1. Goal: know how many Open-Meteo calls we make per day, and stop before the free limit.
   Free tier: 600/min, 5,000/hour, 10,000/day, 300,000/month (non-commercial only).
   Open-Meteo has no quota header or usage endpoint, so we count ourselves.

2. Weight: Open-Meteo counts long requests as several calls.
   More than 14 days or more than 10 variables for one location = more than 1 call.
   weight = max(1, days / 14) * max(1, variables / 10)   (inferred from their examples)
   days = end_date - start_date + 1
   Archive load: one year per request, 1 variable -> ~26
   Archive top-up on a request: up to 14 days, 1 variable -> 1.0

3. Storage: one INSERT per HTTP request (append-only log). Never read-then-update.
   Table api_calls:
     id, provider ("open-meteo"), source ("archive"; older rows: "rainfall" | "drought"),
     called_at (timestamptz, indexed), status_code (null on network error),
     ok (bool), weight (float), duration_ms (int)

4. Rules:
   - Record every request, including failures and timeouts (record in `finally`).
   - Record in its own session and commit, so the log survives if the feature rolls back.
   - The HTTP client does not receive a DB session from callers.
   - A failure to record logs an error but never breaks the feature.

5. Guard (optional, step 2):
   Before a request, sum today's weight (UTC day).
   If sum + weight > DAILY_BUDGET (default 8,000 = 80% of 10,000) -> refuse.
   Hazard requests skip the top-up and answer from stored data. load_archive stops.
   Small race between check and insert is accepted.

6. Admin endpoint:
   GET /api/v1/admin/api-usage?start=2026-11-01&end=2026-11-26&provider=open-meteo&source=archive_rain
   Defaults: last 7 days, all providers, all sources. Max range 92 days.
   Response, one row per UTC day (days with no calls included as 0):
     { "day": "2026-11-26", "calls": 41, "weighted_calls": 63.4, "failures": 2,
       "daily_limit": 10000, "percent_of_limit": 0.6 }
   Plus totals for the range and the current month (against 300,000).
   Must not be public: protect before deploying (no auth exists yet).

7. Retention: delete rows older than 180 days (daily job). Max 10k rows/day.

8. Acceptance (manual):
   - First hazard request of the day for a loaded district -> 1 row (top-up), weight 1.0.
   - Second request the same day -> no new row.
   - Open-Meteo down -> 1 row with ok=false, endpoint still returns 200 from stored data.
   - Admin endpoint for today shows the counts above.
   - Budget set to 1 -> no Open-Meteo call made, endpoint answers from stored data.
