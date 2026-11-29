1. River flood = a river carrying far more water than it usually does at its highest.
   Source: GloFAS (Copernicus Global Flood Awareness System) daily river discharge,
   via the Open-Meteo flood API. Large rivers only: GloFAS is a 0.05° (~5 km) global
   model, so flash floods, small streams and urban flooding are not covered.
2. River point: one GloFAS cell per district (RIVER_POINTS in app/service/districts.py),
   the cell with the highest mean discharge inside the district, Lake Kivu cells
   excluded. Nyarugenge uses the neighbouring Nyabarongo cell.
3. Thresholds per river point, from its annual maxima (highest daily discharge of
   each year 1997-2025; GloFAS data starts in 1997):
   2-year flow = median of the annual maxima (exceeded every other year)
   5-year flow = 80th percentile (exceeded about one year in five)
   A year with fewer than 330 days of data doesn't count. Fewer than 20 complete
   years -> unknown. 29 years are too few for a 20-year flow, so the rule stops at 5.
4. Levels:
   discharge >= 5-year flow  -> warning
   discharge >= 2-year flow  -> watch
   otherwise                 -> normal (missing discharge -> unknown)
5. Current level: the highest daily value in the next 7 days of the forecast ensemble
   median (river_discharge_median), from today in Kigali. Fetched at most once a day
   per district and kept in memory. Forecast unavailable -> unknown.
6. History: stored daily discharge (river_discharge), one level per day.
   Days before 1997 -> unknown.
7. Data: table daily_archive (variable 'discharge'), from
   https://flood-api.open-meteo.com/v1/flood?latitude=-2.075&longitude=30.075
   &start_date=1997-01-01&end_date=1997-12-31&daily=river_discharge&timezone=Africa/Kigali
   Loaded once (python -m app.jobs.load_archive --series discharge), then topped up
   on request. The last 7 days are re-fetched.
8. Endpoints (public):
   GET /api/v1/hazards/flood/{district}
   GET /api/v1/hazards/flood/{district}/history?start=2020-04-01&end=2020-05-31
