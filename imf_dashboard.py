"""
IMF World Economic Outlook Dashboard
=====================================
Fetches data directly from the IMF WEO API and visualizes
multiple indicators for any country via a dropdown.

Requirements:
    pip install dash plotly pandas requests

Run:
    python imf_dashboard.py
Then open http://127.0.0.1:8050 in your browser.
"""

import dash
from dash import dcc, html, Input, Output, callback
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd
import requests
import json

# ── IMF WEO API helpers ──────────────────────────────────────────────────────

WEO_BASE = "https://www.imf.org/external/datamapper/api/v1"

INDICATORS = {
    "NGDP_RPCH": "Real GDP Growth (%)",
    "PCPIPCH":   "Inflation, CPI (%)",
    "LUR":        "Unemployment Rate (%)",
    "GGXCNL_NGDP": "Govt Net Lending/Borrowing (% GDP)",
    "BCA_NGDPD":  "Current Account Balance (% GDP)",
    "GGXWDG_NGDP": "Gross Govt Debt (% GDP)",
}

INDICATOR_COLORS = {
    "NGDP_RPCH":    "#00D4AA",
    "PCPIPCH":      "#FF6B6B",
    "LUR":           "#FFD166",
    "GGXCNL_NGDP":  "#A78BFA",
    "BCA_NGDPD":    "#38BDF8",
    "GGXWDG_NGDP":  "#FB923C",
}


def fetch_countries():
    """Return {iso: label} dict from IMF API."""
    try:
        r = requests.get(f"{WEO_BASE}/countries", timeout=15)
        r.raise_for_status()
        raw = r.json().get("countries", {})
        return {k: (v.get("label") or k) for k, v in raw.items()}
    except Exception:
        # Fallback: a curated list
        return {
            "USA": "United States", "CHN": "China", "DEU": "Germany",
            "JPN": "Japan", "IND": "India", "GBR": "United Kingdom",
            "FRA": "France", "BRA": "Brazil", "CAN": "Canada",
            "ITA": "Italy", "KOR": "Korea", "AUS": "Australia",
            "MEX": "Mexico", "IDN": "Indonesia", "RUS": "Russia",
            "SAU": "Saudi Arabia", "NGA": "Nigeria", "ZAF": "South Africa",
            "ARG": "Argentina", "TUR": "Turkey",
        }


def fetch_indicator(indicator: str, iso: str):
    """Return a Series (year → value) for one indicator / country."""
    url = f"{WEO_BASE}/{indicator}/{iso}"
    try:
        r = requests.get(url, timeout=15)
        r.raise_for_status()
        data = r.json().get("values", {}).get(indicator, {}).get(iso, {})
        if not data:
            return pd.Series(dtype=float)
        s = pd.Series(data)
        s.index = s.index.astype(int)
        s = pd.to_numeric(s, errors="coerce").sort_index()
        return s
    except Exception:
        return pd.Series(dtype=float)


def fetch_latest_actual_year(iso: str) -> int:
    """Return the last actual (non-forecast) year using LATEST_ACTUAL_ANNUAL_DATA."""
    url = f"{WEO_BASE}/NGDP_RPCH/{iso}"
    try:
        r = requests.get(url, timeout=15)
        r.raise_for_status()
        payload = r.json()
        # The API embeds latestActualAnnualData in the descriptions block
        meta = payload.get("descriptions", {}).get("NGDP_RPCH", {})
        laa = (
            meta.get("latestActualAnnualData")
            or meta.get("latest_actual_annual_data")
        )
        if laa is not None:
            return int(laa)
        # Also try top-level key
        laa2 = payload.get("latestActualAnnualData") or payload.get("latest_actual_annual_data")
        if laa2 is not None:
            return int(laa2)
    except Exception:
        pass
    from datetime import date
    return date.today().year - 1


# ── Pre-load country list ────────────────────────────────────────────────────

COUNTRIES = fetch_countries()
COUNTRY_OPTIONS = sorted(
    [{"label": name, "value": iso} for iso, name in COUNTRIES.items() if name],
    key=lambda x: x["label"],
)

# ── App layout ───────────────────────────────────────────────────────────────

app = dash.Dash(__name__, title="Sovereign Dashboard")

server = app.server

app.layout = html.Div(
    id="root",
    children=[
        # ── Header ──────────────────────────────────────────────────────────
        html.Div(
            className="header",
            children=[
                html.Div(className="header-accent"),
                html.Div(
                    className="header-content",
                    children=[
                        html.Div(
                            className="header-left",
                            children=[
                                html.Div([
                                    html.Span("Sovereign Dashboard", className="logo-title"),
                                    html.Div("IMF — World Economic Outlook", className="logo-sub"),
                                ]),
                            ],
                        ),
                        html.Div(
                            className="controls",
                            children=[
                                html.Label("SELECT COUNTRY", className="select-label"),
                                dcc.Dropdown(
                                    id="country-dropdown",
                                    options=COUNTRY_OPTIONS,
                                    value="USA",
                                    clearable=False,
                                    searchable=True,
                                    className="country-select",
                                ),
                            ],
                        ),
                    ],
                ),
            ],
        ),

        # ── Subtitle / description ───────────────────────────────────────
        html.Div(
            id="country-subtitle",
            className="subtitle",
        ),

        # ── KPI cards ────────────────────────────────────────────────────
        html.Div(id="kpi-cards", className="kpi-row"),

        # ── Charts ───────────────────────────────────────────────────────
        html.Div(
            className="charts-grid",
            children=[
                html.Div(
                    dcc.Graph(id="main-chart", config={"displayModeBar": False}),
                    className="chart-card wide",
                ),
                html.Div(
                    dcc.Graph(id="fiscal-chart", config={"displayModeBar": False}),
                    className="chart-card",
                ),
                html.Div(
                    dcc.Graph(id="external-chart", config={"displayModeBar": False}),
                    className="chart-card",
                ),
            ],
        ),

        # ── Footer ───────────────────────────────────────────────────────
        html.Div(
            "Data: IMF World Economic Outlook API  •  Built with Plotly Dash",
            className="footer",
        ),
    ],
)

# ── Plotly theme helper ──────────────────────────────────────────────────────

PLOT_LAYOUT = dict(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    font=dict(family="'DM Sans', sans-serif", color="#CBD5E1"),
    margin=dict(l=40, r=20, t=50, b=40),
    legend=dict(
        bgcolor="rgba(15,23,42,0.6)",
        bordercolor="rgba(148,163,184,0.2)",
        borderwidth=1,
        font=dict(size=11),
    ),
    xaxis=dict(
        gridcolor="rgba(148,163,184,0.08)",
        linecolor="rgba(148,163,184,0.2)",
        tickfont=dict(size=11),
    ),
    yaxis=dict(
        gridcolor="rgba(148,163,184,0.08)",
        linecolor="rgba(148,163,184,0.2)",
        tickfont=dict(size=11),
    ),
    hovermode="x unified",
    hoverlabel=dict(
        bgcolor="#1E293B",
        bordercolor="rgba(148,163,184,0.3)",
        font=dict(family="'DM Mono', monospace", size=12),
    ),
)


# ── Callbacks ────────────────────────────────────────────────────────────────

@callback(
    Output("country-subtitle", "children"),
    Output("kpi-cards", "children"),
    Output("main-chart", "figure"),
    Output("fiscal-chart", "figure"),
    Output("external-chart", "figure"),
    Input("country-dropdown", "value"),
)
def update_dashboard(iso):
    country_name = COUNTRIES.get(iso, iso)

    # Fetch all indicators
    series = {ind: fetch_indicator(ind, iso) for ind in INDICATORS}

    # Latest year with data across at least one indicator
    all_years = sorted({yr for s in series.values() for yr in s.index})
    latest = all_years[-1] if all_years else 2024
    # Restrict to reasonable historical window
    YEAR_FROM = max(1990, latest - 30)
    series = {k: v[v.index >= YEAR_FROM] for k, v in series.items()}

    # Fetch last actual (non-forecast) year from IMF metadata
    last_actual = fetch_latest_actual_year(iso)

    # ── Subtitle ────────────────────────────────────────────────────────────
    subtitle = html.Span([
        html.Span(country_name, style={"color": "#00D4AA", "fontWeight": "700"}),
        f"  ·  Last actual: {last_actual}  ·  Forecast: {last_actual + 1}–{latest}  ·  Source: IMF WEO",
    ])

    # ── KPI cards ───────────────────────────────────────────────────────────
    kpi_defs = [
        ("NGDP_RPCH", "GDP Growth",   "%"),
        ("PCPIPCH",   "Inflation",     "%"),
        ("LUR",        "Unemployment", "%"),
    ]
    cards = []
    for ind, label, unit in kpi_defs:
        s = series.get(ind, pd.Series(dtype=float))
        # Use last actual year value, not the latest forecast year
        val  = s.get(last_actual,     None)
        prev = s.get(last_actual - 1, None)
        if val is None and len(s):
            val = s.iloc[-1]
        if prev is None and len(s) > 1:
            prev = s.iloc[-2]

        val_str = f"{val:+.1f}{unit}" if val is not None else "N/A"
        delta_el = None
        if val is not None and prev is not None:
            diff = val - prev
            cls = "delta-up" if diff >= 0 else "delta-down"
            arrow = "▲" if diff >= 0 else "▼"
            delta_el = html.Span(f"{arrow} {abs(diff):.1f}", className=cls)

        cards.append(
            html.Div(
                className="kpi-card",
                style={"borderTopColor": INDICATOR_COLORS[ind]},
                children=[
                    html.Div(
                        children=[
                            html.Span(label, className="kpi-label"),
                            html.Span(f" {last_actual}", className="kpi-year-tag"),
                        ],
                        style={"display": "flex", "alignItems": "center", "gap": "6px", "marginBottom": "10px"},
                    ),
                    html.Div(val_str, className="kpi-value"),
                    delta_el or html.Div(),
                ],
            )
        )

    # ── Main chart: GDP growth + Inflation + Unemployment ───────────────────
    fig_main = go.Figure()
    for ind in ["NGDP_RPCH", "PCPIPCH", "LUR"]:
        s = series.get(ind, pd.Series(dtype=float))
        if s.empty:
            continue
        color = INDICATOR_COLORS[ind]
        label = INDICATORS[ind]

        s_actual   = s[s.index <= last_actual]
        s_forecast = s[s.index >= last_actual]   # overlap by 1 yr keeps lines connected

        # Solid line — historical actuals
        if not s_actual.empty:
            fig_main.add_trace(go.Scatter(
                x=s_actual.index, y=s_actual.values,
                name=label,
                line=dict(color=color, width=2.5),
                mode="lines",
                legendgroup=ind,
                hovertemplate=f"<b>{label}</b><br>%{{y:.2f}}%<extra></extra>",
            ))
        # Dotted line — IMF forecasts
        if not s_forecast.empty:
            fig_main.add_trace(go.Scatter(
                x=s_forecast.index, y=s_forecast.values,
                name=f"{label} (forecast)",
                line=dict(color=color, width=2.5, dash="dot"),
                mode="lines",
                legendgroup=ind,
                showlegend=False,
                hovertemplate=f"<b>{label} (forecast)</b><br>%{{y:.2f}}%<extra></extra>",
            ))
    fig_main.add_hline(y=0, line=dict(color="rgba(255,255,255,0.12)", width=1, dash="dot"))
    # Forecast region shading
    if last_actual < latest:
        fig_main.add_vrect(
            x0=last_actual, x1=latest,
            fillcolor="rgba(148,163,184,0.05)",
            layer="below", line_width=0,
            annotation_text="Forecast", annotation_position="top left",
            annotation_font=dict(size=10, color="#64748B"),
        )
    fig_main.update_layout(
        **PLOT_LAYOUT,
        title=dict(text="Macro Overview", font=dict(size=14, color="#94A3B8"), x=0.01),
        yaxis_ticksuffix="%",
    )

    # ── Fiscal chart: Govt balance + Govt debt ───────────────────────────────
    fig_fiscal = make_subplots(specs=[[{"secondary_y": True}]])
    s_bal  = series.get("GGXCNL_NGDP", pd.Series(dtype=float))
    s_debt = series.get("GGXWDG_NGDP", pd.Series(dtype=float))

    if not s_bal.empty:
        fig_fiscal.add_trace(go.Bar(
            x=s_bal.index, y=s_bal.values,
            name="Govt Balance (% GDP)",
            marker_color=[INDICATOR_COLORS["GGXCNL_NGDP"] if v >= 0 else "#FF6B6B"
                          for v in s_bal.values],
            opacity=0.8,
            hovertemplate="<b>Govt Balance</b><br>%{y:.2f}%<extra></extra>",
        ), secondary_y=False)

    if not s_debt.empty:
        s_debt_actual   = s_debt[s_debt.index <= last_actual]
        s_debt_forecast = s_debt[s_debt.index >= last_actual]
        if not s_debt_actual.empty:
            fig_fiscal.add_trace(go.Scatter(
                x=s_debt_actual.index, y=s_debt_actual.values,
                name="Gross Debt (% GDP)",
                line=dict(color=INDICATOR_COLORS["GGXWDG_NGDP"], width=2.5),
                legendgroup="debt",
                hovertemplate="<b>Gross Debt</b><br>%{y:.2f}%<extra></extra>",
            ), secondary_y=True)
        if not s_debt_forecast.empty:
            fig_fiscal.add_trace(go.Scatter(
                x=s_debt_forecast.index, y=s_debt_forecast.values,
                name="Gross Debt (% GDP) (forecast)",
                line=dict(color=INDICATOR_COLORS["GGXWDG_NGDP"], width=2.5, dash="dot"),
                legendgroup="debt", showlegend=False,
                hovertemplate="<b>Gross Debt (forecast)</b><br>%{y:.2f}%<extra></extra>",
            ), secondary_y=True)

    fig_fiscal.update_layout(
        **PLOT_LAYOUT,
        title=dict(text="Fiscal Position", font=dict(size=14, color="#94A3B8"), x=0.01),
        barmode="relative",
    )
    fig_fiscal.update_yaxes(ticksuffix="%", secondary_y=False,
                             gridcolor="rgba(148,163,184,0.08)")
    fig_fiscal.update_yaxes(ticksuffix="%", secondary_y=True, showgrid=False)

    # ── External chart: Current account ─────────────────────────────────────
    fig_ext = go.Figure()
    s_ca = series.get("BCA_NGDPD", pd.Series(dtype=float))
    if not s_ca.empty:
        s_ca_actual   = s_ca[s_ca.index <= last_actual]
        s_ca_forecast = s_ca[s_ca.index >= last_actual]
        if not s_ca_actual.empty:
            fig_ext.add_trace(go.Scatter(
                x=s_ca_actual.index, y=s_ca_actual.values,
                name="Current Account (% GDP)",
                line=dict(color=INDICATOR_COLORS["BCA_NGDPD"], width=2.5),
                fill="tozeroy",
                fillcolor="rgba(56,189,248,0.12)",
                legendgroup="ca",
                hovertemplate="<b>Current Account</b><br>%{y:.2f}%<extra></extra>",
            ))
        if not s_ca_forecast.empty:
            fig_ext.add_trace(go.Scatter(
                x=s_ca_forecast.index, y=s_ca_forecast.values,
                name="Current Account (forecast)",
                line=dict(color=INDICATOR_COLORS["BCA_NGDPD"], width=2.5, dash="dot"),
                legendgroup="ca", showlegend=False,
                hovertemplate="<b>Current Account (forecast)</b><br>%{y:.2f}%<extra></extra>",
            ))
    fig_ext.add_hline(y=0, line=dict(color="rgba(255,255,255,0.12)", width=1, dash="dot"))
    if last_actual < latest:
        fig_ext.add_vrect(
            x0=last_actual, x1=latest,
            fillcolor="rgba(148,163,184,0.05)",
            layer="below", line_width=0,
        )
    fig_ext.update_layout(
        **PLOT_LAYOUT,
        title=dict(text="External Balance", font=dict(size=14, color="#94A3B8"), x=0.01),
        yaxis_ticksuffix="%",
    )

    return subtitle, cards, fig_main, fig_fiscal, fig_ext


# ── Inline CSS via index_string ──────────────────────────────────────────────

app.index_string = """
<!DOCTYPE html>
<html>
<head>
    {%metas%}
    <title>{%title%}</title>
    {%favicon%}
    {%css%}
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@300;400;500;600;700&family=DM+Mono:wght@400;500&family=Playfair+Display:wght@700&display=swap" rel="stylesheet">
    <style>
        *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

        :root {
            --bg-base:    #060B14;
            --bg-surface: #0F172A;
            --bg-card:    #1E293B;
            --border:     rgba(148,163,184,0.12);
            --text-hi:    #F1F5F9;
            --text-mid:   #94A3B8;
            --text-lo:    #475569;
            --accent:     #00D4AA;
            --red:        #FF6B6B;
        }

        body {
            background: var(--bg-base);
            color: var(--text-hi);
            font-family: 'DM Sans', sans-serif;
            min-height: 100vh;
            overflow-x: hidden;
        }

        /* subtle grid texture */
        body::before {
            content: '';
            position: fixed; inset: 0;
            background-image:
                linear-gradient(rgba(0,212,170,0.03) 1px, transparent 1px),
                linear-gradient(90deg, rgba(0,212,170,0.03) 1px, transparent 1px);
            background-size: 40px 40px;
            pointer-events: none; z-index: 0;
        }

        #root { position: relative; z-index: 1; max-width: 1400px; margin: 0 auto; padding: 0 24px 48px; }

        /* ── Header ── */
        .header {
            position: relative;
            padding: 28px 0 24px;
            border-bottom: 1px solid var(--border);
            margin-bottom: 8px;
        }
        .header-accent {
            position: absolute; bottom: -1px; left: 0;
            width: 120px; height: 2px;
            background: linear-gradient(90deg, var(--accent), transparent);
        }
        .header-content {
            display: flex; align-items: center; justify-content: space-between;
            flex-wrap: wrap; gap: 16px;
        }
        .header-left { display: flex; align-items: baseline; gap: 4px; }
        .logo-title {
            display: block;
            font-family: 'Playfair Display', serif;
            font-size: 2rem; font-weight: 700;
            color: var(--text-hi);
            letter-spacing: -0.5px;
            line-height: 1.1;
        }
        .logo-sub {
            font-size: 0.78rem; font-weight: 400;
            color: var(--accent);
            letter-spacing: 2px;
            text-transform: uppercase;
            margin-top: 4px;
        }

        /* ── Dropdown ── */
        .controls { display: flex; align-items: center; gap: 12px; }
        .select-label {
            font-size: 0.65rem; font-weight: 600;
            letter-spacing: 2px; color: var(--text-lo);
        }
        .country-select { min-width: 220px; }

        /* White background on control + menu — cover all Dash/React-Select variants */
        .country-select .Select-control,
        .country-select .Select--single > .Select-control,
        .country-select .is-open > .Select-control,
        .country-select .Select-menu-outer,
        .country-select .VirtualizedSelectOption,
        .country-select .VirtualizedSelectFocusedOption {
            background: #FFFFFF !important;
            border-color: #CBD5E1 !important;
            border-radius: 8px !important;
        }
        /* Force selected-value text to black via every selector Dash uses */
        .country-select .Select-value-label,
        .country-select .Select-value,
        .country-select .Select--single .Select-value-label,
        .country-select .Select-single-value,
        .country-select div[class$="-singleValue"],
        .country-select div[class*="-singleValue"] { color: #111111 !important; }
        /* Option rows */
        .country-select .Select-option { background: #FFFFFF !important; color: #111111 !important; }
        .country-select .Select-option.is-focused { background: #E8FDF8 !important; color: #007A5E !important; }
        .country-select .Select-option.is-selected { background: #F0FDF9 !important; color: #00A880 !important; }
        /* Search/type input */
        .country-select .Select-input input,
        .country-select .Select-input > input,
        .country-select input { color: #111111 !important; }
        .country-select .Select-placeholder { color: #666666 !important; }
        .country-select .Select-arrow { border-top-color: #555555 !important; }
        .country-select .Select-clear-zone,
        .country-select .Select-clear { color: #555555 !important; }

        /* ── Subtitle ── */
        .subtitle {
            padding: 14px 2px;
            font-size: 0.82rem;
            color: var(--text-mid);
            letter-spacing: 0.3px;
            font-family: 'DM Mono', monospace;
        }

        /* ── KPI cards ── */
        .kpi-row {
            display: grid;
            grid-template-columns: repeat(3, 1fr);
            gap: 16px;
            margin-bottom: 24px;
        }
        .kpi-card {
            background: var(--bg-surface);
            border: 1px solid var(--border);
            border-top: 3px solid;
            border-radius: 10px;
            padding: 20px 24px;
            transition: transform 0.2s, box-shadow 0.2s;
        }
        .kpi-card:hover { transform: translateY(-2px); box-shadow: 0 8px 32px rgba(0,0,0,0.4); }
        .kpi-label { font-size: 0.7rem; font-weight: 600; letter-spacing: 2px; color: var(--text-lo); text-transform: uppercase; }
        .kpi-year-tag { font-size: 0.65rem; font-weight: 500; color: var(--accent); font-family: 'DM Mono', monospace; opacity: 0.8; }
        .kpi-value { font-size: 2rem; font-weight: 700; letter-spacing: -1px; margin-bottom: 6px; font-family: 'DM Mono', monospace; }
        .delta-up   { font-size: 0.8rem; color: var(--accent); }
        .delta-down { font-size: 0.8rem; color: var(--red); }

        /* ── Charts ── */
        .charts-grid {
            display: grid;
            grid-template-columns: 1fr 1fr;
            grid-template-rows: auto auto;
            gap: 16px;
        }
        .chart-card {
            background: var(--bg-surface);
            border: 1px solid var(--border);
            border-radius: 12px;
            overflow: hidden;
            padding: 4px;
            transition: box-shadow 0.2s;
        }
        .chart-card:hover { box-shadow: 0 8px 40px rgba(0,0,0,0.45); }
        .chart-card.wide { grid-column: 1 / -1; }

        /* ── Footer ── */
        .footer {
            margin-top: 32px;
            text-align: center;
            font-size: 0.72rem;
            color: var(--text-lo);
            letter-spacing: 0.5px;
            font-family: 'DM Mono', monospace;
        }

        /* ── Responsive ── */
        @media (max-width: 768px) {
            .kpi-row          { grid-template-columns: 1fr; }
            .charts-grid      { grid-template-columns: 1fr; }
            .chart-card.wide  { grid-column: 1; }
            .header-content   { flex-direction: column; align-items: flex-start; }
        }
    </style>
</head>
<body>
    {%app_entry%}
    <footer>
        {%config%}
        {%scripts%}
        {%renderer%}
    </footer>
</body>
</html>
"""

if __name__ == "__main__":
    import os
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 8050)))
