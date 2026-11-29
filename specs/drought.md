1. Drought = a long period with much less rain than normal *for this place and time of year*.
   A fixed amount doesn't work: in the dry season (about June-August) little rain is normal,
   so "<= 20 mm in 30 days" flagged a drought every year.
2. Window: the 30 days ending on the assessed day (current status: ending yesterday).
   Any day missing -> unknown.
3. Baseline: the same 30 days in each year of 1991-2020 (WMO standard climate period).
   percentile = share of baseline years that were as dry or drier (ties count as "as dry").
   normal = median of the baseline totals. Fewer than 25 complete years -> unknown.
4. Levels (settings, uncalibrated):
   normal < DROUGHT_DRY_SEASON_MM (20)            -> normal (dry season)
   percentile <= DROUGHT_WARNING_PERCENTILE (10)  -> warning
   percentile <= DROUGHT_WATCH_PERCENTILE (20)    -> watch
   otherwise                                      -> normal
5. Data: daily rain per district in table daily_archive (variable 'rain'), from
   https://archive-api.open-meteo.com/v1/archive?latitude=-1.87&longitude=30.13
   &start_date=1991-01-01&end_date=1991-12-31&daily=precipitation_sum&timezone=Africa/Kigali
   Loaded once (python -m app.jobs.load_archive --series rain), then topped up on request.
   The last 7 days are re-fetched: the archive revises recent days.
6. Endpoints (public):
   GET /api/v1/hazards/drought/{district}
   GET /api/v1/hazards/drought/{district}/history?start=2026-01-01&end=2026-03-31
   History: default last 90 days, max 366 days per request, start >= 1991-01-01.
