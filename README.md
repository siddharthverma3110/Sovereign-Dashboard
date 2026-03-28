# Sovereign Dashboard

**Live demo → [sovereign-dashboard.onrender.com](https://sovereign-dashboard.onrender.com/)**

An interactive macroeconomic dashboard built with Plotly Dash, pulling live data directly from the IMF World Economic Outlook API. Select any country from the dropdown to explore key indicators across history and forecasts.

---

## Features

- **Country dropdown** — searchable list of all IMF member countries
- **KPI cards** — latest actual values for GDP growth, inflation, and unemployment with year-on-year delta
- **Macro overview chart** — GDP growth, CPI inflation, and unemployment over time
- **Fiscal position chart** — government balance (bars) and gross debt (line) on a dual axis
- **External balance chart** — current account balance as a percentage of GDP
- **Forecast vs actual** — dotted lines and shaded regions clearly distinguish IMF forecasts from confirmed data, using the `LATEST_ACTUAL_ANNUAL_DATA` field from the API

---

## Indicators

| IMF Code | Description |
|---|---|
| `NGDP_RPCH` | Real GDP Growth (%) |
| `PCPIPCH` | Inflation, CPI (%) |
| `LUR` | Unemployment Rate (%) |
| `GGXCNL_NGDP` | Govt Net Lending / Borrowing (% of GDP) |
| `BCA_NGDPD` | Current Account Balance (% of GDP) |
| `GGXWDG_NGDP` | Gross Government Debt (% of GDP) |

---

## Tech Stack

| Layer | Library |
|---|---|
| Web framework | [Dash](https://dash.plotly.com/) |
| Charts | [Plotly](https://plotly.com/python/) |
| Data | [IMF DataMapper API](https://www.imf.org/external/datamapper/api/v1) |
| Data wrangling | [pandas](https://pandas.pydata.org/) |
| Hosting | [Render](https://render.com/) |

No API key required — all data is fetched live from the public IMF endpoint.

---

## Project structure

```
sovereign-dashboard/
├── imf_dashboard.py   # Dash app — layout, callbacks, charts
├── requirements.txt   # Python dependencies
├── Procfile           # Render / gunicorn start command
└── README.md
```

---

## Deployment

The app is hosted on Render's free tier. Every push to `main` triggers an automatic redeploy.

The free tier spins down after 15 minutes of inactivity — the first request after a quiet period may take ~30 seconds to wake up.

---

## Data source

All data is sourced from the **IMF DataMapper API**:

```
https://www.imf.org/external/datamapper/api/v1
```

The API is public and requires no authentication. Forecast cut-off years are determined using the `LATEST_ACTUAL_ANNUAL_DATA` metadata field returned by the API.
