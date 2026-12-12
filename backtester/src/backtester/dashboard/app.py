"""Dash web frontend for the backtester.

Provides a full web UI with:
- New Strategy builder form (replaces CLI interactive builder)
- Results viewer (overview, charts, trades)
- Leaderboard with clickable rows
- Compare view for multiple strategies
"""

from __future__ import annotations

import json
import threading
import traceback
import webbrowser
from datetime import datetime
from pathlib import Path

from dash import (
    Dash,
    Input,
    Output,
    State,
    callback_context,
    dash_table,
    dcc,
    html,
    no_update,
)
import plotly.graph_objects as go

from backtester.core.models import (
    BacktestConfig,
    BacktestResult,
    StrategyCondition,
    StrategyDefinition,
    TimeFrame,
)
from backtester.dashboard.layouts.charts import create_charts
from backtester.dashboard.layouts.compare import COLORS, _create_metrics_table
from backtester.dashboard.layouts.overview import create_overview
from backtester.dashboard.layouts.trades import create_trade_table
from backtester.strategies.builder import (
    INDICATOR_DEPS,
    INDICATORS,
    MTF_INDICATORS,
    MTF_PREFIXES,
    MTF_TIMEFRAMES,
    StrategyBuilder,
)
from backtester.store.leaderboard import Leaderboard
from backtester.store.results import ResultsStore

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

TIMEFRAME_OPTIONS = [
    {"label": "1 Minute", "value": "1m"},
    {"label": "5 Minutes", "value": "5m"},
    {"label": "15 Minutes", "value": "15m"},
    {"label": "30 Minutes", "value": "30m"},
    {"label": "1 Hour", "value": "1h"},
    {"label": "4 Hours", "value": "4h"},
    {"label": "1 Day", "value": "1d"},
    {"label": "1 Week", "value": "1wk"},
    {"label": "1 Month", "value": "1mo"},
]

INDICATOR_OPTIONS = [{"label": ind["name"], "value": ind["key"]} for ind in INDICATORS]

MTF_INDICATOR_OPTIONS = [
    {"label": m["name"], "value": str(i)} for i, m in enumerate(MTF_INDICATORS)
]

MTF_TIMEFRAME_OPTIONS = [
    {"label": label, "value": val} for val, label in MTF_TIMEFRAMES
]

MAX_CONDITIONS = 6  # max entry or exit conditions supported

# ---------------------------------------------------------------------------
# Styles
# ---------------------------------------------------------------------------

HEADER_STYLE = {
    "textAlign": "center",
    "padding": "15px 20px",
    "backgroundColor": "#1a1a2e",
    "color": "white",
    "margin": "0",
    "fontSize": "24px",
}

SIDEBAR_STYLE = {
    "position": "fixed",
    "top": "0",
    "left": "0",
    "bottom": "0",
    "width": "220px",
    "backgroundColor": "#1a1a2e",
    "padding": "0",
    "overflowY": "auto",
    "zIndex": "1000",
}

SIDEBAR_LINK_STYLE = {
    "display": "block",
    "padding": "14px 20px",
    "color": "#ccc",
    "textDecoration": "none",
    "fontSize": "15px",
    "borderBottom": "1px solid #2a2a4e",
    "cursor": "pointer",
}

SIDEBAR_LINK_ACTIVE = {
    **SIDEBAR_LINK_STYLE,
    "color": "white",
    "backgroundColor": "#16213e",
    "fontWeight": "bold",
    "borderLeft": "3px solid #3498db",
}

CONTENT_STYLE = {
    "marginLeft": "220px",
    "padding": "20px",
    "fontFamily": "Arial, sans-serif",
}

CARD_STYLE = {
    "border": "1px solid #ddd",
    "borderRadius": "8px",
    "padding": "20px",
    "marginBottom": "15px",
    "backgroundColor": "#fafafa",
}

FORM_LABEL = {
    "fontWeight": "bold",
    "display": "block",
    "marginBottom": "4px",
    "marginTop": "10px",
    "fontSize": "14px",
}

FORM_INPUT = {
    "width": "100%",
    "padding": "6px 10px",
    "borderRadius": "4px",
    "border": "1px solid #ccc",
    "fontSize": "14px",
    "boxSizing": "border-box",
}


SAVED_STRATEGIES_DIR = Path.home() / ".backtester" / "saved_strategies"
SAVED_STRATEGIES_DIR.mkdir(parents=True, exist_ok=True)


def _list_saved_strategies() -> list[dict]:
    """Return list of {label, value} for saved strategy files."""
    options = []
    for f in sorted(SAVED_STRATEGIES_DIR.glob("*.json")):
        options.append({"label": f.stem, "value": f.stem})
    return options


BUTTON_STYLE = {
    "padding": "8px 18px",
    "border": "none",
    "borderRadius": "4px",
    "cursor": "pointer",
    "fontSize": "14px",
    "fontWeight": "bold",
}


# ---------------------------------------------------------------------------
# Helpers: build condition rows for the form
# ---------------------------------------------------------------------------

def _make_condition_row(prefix: str, idx: int) -> html.Div:
    """Build a single condition row with indicator/operator/value fields.

    prefix: 'entry' or 'exit'
    idx: 0-based index
    """
    n = idx  # short alias

    def _id(field):
        return f"{prefix}-cond-{n}-{field}"

    # Operator options for each indicator
    indicator_dd = dcc.Dropdown(
        id=_id("indicator"),
        options=INDICATOR_OPTIONS,
        placeholder="Select indicator...",
        clearable=False,
        style={"fontSize": "13px"},
    )

    operator_dd = dcc.Dropdown(
        id=_id("operator"),
        options=[],
        placeholder="Operator",
        clearable=False,
        style={"fontSize": "13px"},
    )

    # Value input (generic)
    value_input = dcc.Input(
        id=_id("value"),
        type="text",
        placeholder="Value",
        style={**FORM_INPUT, "width": "100px"},
    )

    # Fast/slow for crossover
    fast_input = dcc.Input(
        id=_id("fast"),
        type="number",
        placeholder="Fast",
        style={**FORM_INPUT, "width": "70px"},
    )
    slow_input = dcc.Input(
        id=_id("slow"),
        type="number",
        placeholder="Slow",
        style={**FORM_INPUT, "width": "70px"},
    )
    crossover_div = html.Div(
        id=_id("crossover-group"),
        children=[
            html.Span("Fast: ", style={"fontSize": "13px"}),
            fast_input,
            html.Span(" Slow: ", style={"fontSize": "13px", "marginLeft": "8px"}),
            slow_input,
        ],
        style={"display": "none"},
    )

    # MTF sub-fields
    mtf_indicator_dd = dcc.Dropdown(
        id=_id("mtf-indicator"),
        options=MTF_INDICATOR_OPTIONS,
        placeholder="MTF Indicator",
        clearable=False,
        style={"fontSize": "13px", "width": "160px"},
    )
    mtf_timeframe_dd = dcc.Dropdown(
        id=_id("mtf-timeframe"),
        options=MTF_TIMEFRAME_OPTIONS,
        placeholder="Timeframe",
        clearable=False,
        style={"fontSize": "13px", "width": "130px"},
    )
    mtf_period_input = dcc.Input(
        id=_id("mtf-period"),
        type="number",
        placeholder="Period",
        style={**FORM_INPUT, "width": "70px"},
    )
    mtf_value_input = dcc.Input(
        id=_id("mtf-value"),
        type="text",
        placeholder="e.g. -10",
        style={**FORM_INPUT, "width": "80px"},
    )
    mtf_div = html.Div(
        id=_id("mtf-group"),
        children=[
            html.Span("Indicator: ", style={"fontSize": "13px"}),
            mtf_indicator_dd,
            html.Span(" TF: ", style={"fontSize": "13px", "marginLeft": "6px"}),
            mtf_timeframe_dd,
            html.Span(" Period: ", style={"fontSize": "13px", "marginLeft": "6px"}),
            mtf_period_input,
            html.Span(" Threshold: ", style={"fontSize": "13px", "marginLeft": "6px", "fontWeight": "bold"}),
            mtf_value_input,
        ],
        style={"display": "none", "alignItems": "center", "gap": "4px", "flexWrap": "wrap"},
    )

    # Custom column name
    custom_input = dcc.Input(
        id=_id("custom-col"),
        type="text",
        placeholder="Column name (e.g. vwap)",
        style={**FORM_INPUT, "width": "160px"},
    )
    custom_div = html.Div(
        id=_id("custom-group"),
        children=[html.Span("Column: ", style={"fontSize": "13px"}), custom_input],
        style={"display": "none"},
    )

    # Value group (hidden for crossover / some indicators)
    value_div = html.Div(
        id=_id("value-group"),
        children=[
            html.Span("Value: ", style={"fontSize": "13px", "fontWeight": "bold"}),
            value_input,
        ],
        style={"display": "inline-flex", "alignItems": "center", "gap": "4px"},
    )

    return html.Div(
        id=_id("row"),
        children=[
            # Row 1: indicator + operator
            html.Div(
                [
                    html.Div(indicator_dd, style={"flex": "2", "minWidth": "180px"}),
                    html.Div(operator_dd, style={"flex": "1.5", "minWidth": "160px"}),
                    html.Div(value_div, style={"flex": "1", "minWidth": "130px"}),
                    html.Div(crossover_div, style={"flex": "1.5"}),
                    html.Div(custom_div, style={"flex": "1.5"}),
                ],
                style={
                    "display": "flex",
                    "gap": "8px",
                    "alignItems": "center",
                    "flexWrap": "wrap",
                },
            ),
            # Row 2: MTF sub-fields (shown only for MTF indicator)
            html.Div(mtf_div, style={"marginTop": "6px"}),
        ],
        style={"display": "none", "marginBottom": "8px", "padding": "8px",
               "border": "1px solid #eee", "borderRadius": "6px", "backgroundColor": "#fff"},
    )


# ---------------------------------------------------------------------------
# Layout builder
# ---------------------------------------------------------------------------

def _build_layout(initial_result_id: str | None = None) -> html.Div:
    """Construct the full app layout with all component IDs present."""

    # --- Sidebar ---
    sidebar = html.Div(
        [
            html.Div(
                "Backtester",
                style={
                    "color": "white",
                    "fontSize": "20px",
                    "fontWeight": "bold",
                    "padding": "20px",
                    "borderBottom": "1px solid #2a2a4e",
                    "textAlign": "center",
                },
            ),
            html.Div(
                "New Strategy",
                id="nav-new",
                n_clicks=0,
                style=SIDEBAR_LINK_ACTIVE,
            ),
            html.Div("Results", id="nav-results", n_clicks=0, style=SIDEBAR_LINK_STYLE),
            html.Div("Scanner", id="nav-scanner", n_clicks=0, style=SIDEBAR_LINK_STYLE),
            html.Div("Leaderboard", id="nav-leaderboard", n_clicks=0, style=SIDEBAR_LINK_STYLE),
            html.Div("Compare", id="nav-compare", n_clicks=0, style=SIDEBAR_LINK_STYLE),
        ],
        style=SIDEBAR_STYLE,
    )

    # --- Hidden stores ---
    stores = html.Div([
        dcc.Store(id="current-page", data="new"),
        dcc.Store(id="selected-run-id", data=initial_result_id or ""),
        dcc.Store(id="backtest-status", data=""),
        dcc.Store(id="entry-count", data=1),
        dcc.Store(id="exit-count", data=1),
        dcc.Store(id="run-complete-signal", data=""),
        dcc.Store(id="scan-count", data=1),
    ])

    # --- New Strategy page ---
    entry_rows = [_make_condition_row("entry", i) for i in range(MAX_CONDITIONS)]
    exit_rows = [_make_condition_row("exit", i) for i in range(MAX_CONDITIONS)]

    # Make first row of each visible
    entry_rows[0].style = {**entry_rows[0].style, "display": "block"}
    exit_rows[0].style = {**exit_rows[0].style, "display": "block"}

    new_strategy_page = html.Div(
        id="page-new",
        children=[
            html.H2("New Strategy", style={"marginBottom": "5px"}),
            html.P("Build and backtest a new trading strategy.",
                   style={"color": "#666", "marginTop": "0"}),

            # Save / Load strategy
            html.Div([
                html.Div([
                    html.Label("Strategy Name", style=FORM_LABEL),
                    dcc.Input(id="strategy-name", type="text", placeholder="My Strategy",
                              style=FORM_INPUT, value=""),
                ], style={"flex": "1", "maxWidth": "300px"}),
                html.Div([
                    html.Label("Saved Strategies", style=FORM_LABEL),
                    dcc.Dropdown(
                        id="load-strategy-dd",
                        options=_list_saved_strategies(),
                        placeholder="Load a saved strategy...",
                        clearable=True,
                        style={"fontSize": "14px", "minWidth": "220px"},
                    ),
                ], style={"flex": "1", "maxWidth": "300px"}),
                html.Div([
                    html.Label("\u00a0", style=FORM_LABEL),  # spacer label
                    html.Div([
                        html.Button("Save Strategy", id="save-strategy-btn", n_clicks=0,
                                    style={**BUTTON_STYLE, "backgroundColor": "#8e44ad",
                                           "color": "white", "marginRight": "8px"}),
                        html.Button("Delete Saved", id="delete-strategy-btn", n_clicks=0,
                                    style={**BUTTON_STYLE, "backgroundColor": "#e74c3c",
                                           "color": "white"}),
                    ]),
                ], style={"flex": "1"}),
            ], style={"display": "flex", "gap": "15px", "alignItems": "flex-end",
                       "marginBottom": "15px", "flexWrap": "wrap"}),
            html.Div(id="save-load-status",
                     style={"fontSize": "13px", "marginBottom": "10px", "minHeight": "20px"}),

            # Entry conditions
            html.Div([
                html.H3("Entry Conditions (BUY when...)",
                        style={"marginBottom": "5px", "color": "#27ae60"}),
                html.Div(id="entry-conditions-container", children=entry_rows),
                html.Button("+ Add Entry Condition", id="add-entry-btn", n_clicks=0,
                            style={"marginTop": "8px", "padding": "6px 16px",
                                   "backgroundColor": "#27ae60", "color": "white",
                                   "border": "none", "borderRadius": "4px", "cursor": "pointer"}),
                html.Div([
                    html.Label("Entry Logic:", style={**FORM_LABEL, "display": "inline", "marginRight": "10px"}),
                    dcc.RadioItems(
                        id="entry-logic",
                        options=[{"label": "AND (all must be true)", "value": "AND"},
                                 {"label": "OR (any can be true)", "value": "OR"}],
                        value="AND",
                        inline=True,
                        style={"display": "inline-block", "fontSize": "14px"},
                    ),
                ], id="entry-logic-group", style={"marginTop": "10px", "display": "none"}),
            ], style=CARD_STYLE),

            # Exit conditions
            html.Div([
                html.H3("Exit Conditions (SELL when...)",
                        style={"marginBottom": "5px", "color": "#e74c3c"}),
                html.Div(id="exit-conditions-container", children=exit_rows),
                html.Button("+ Add Exit Condition", id="add-exit-btn", n_clicks=0,
                            style={"marginTop": "8px", "padding": "6px 16px",
                                   "backgroundColor": "#e74c3c", "color": "white",
                                   "border": "none", "borderRadius": "4px", "cursor": "pointer"}),
                html.Div([
                    html.Label("Exit Logic:", style={**FORM_LABEL, "display": "inline", "marginRight": "10px"}),
                    dcc.RadioItems(
                        id="exit-logic",
                        options=[{"label": "AND (all must be true)", "value": "AND"},
                                 {"label": "OR (any can be true)", "value": "OR"}],
                        value="OR",
                        inline=True,
                        style={"display": "inline-block", "fontSize": "14px"},
                    ),
                ], id="exit-logic-group", style={"marginTop": "10px", "display": "none"}),
            ], style=CARD_STYLE),

            # Configuration
            html.Div([
                html.H3("Backtest Configuration", style={"marginBottom": "10px", "color": "#3498db"}),
                html.Div([
                    html.Div([
                        html.Label("Symbols (comma-separated)", style=FORM_LABEL),
                        dcc.Input(id="config-symbols", type="text", value="AAPL",
                                  placeholder="AAPL, MSFT, TSLA", style=FORM_INPUT),
                    ], style={"flex": "1"}),
                    html.Div([
                        html.Label("Timeframe", style=FORM_LABEL),
                        dcc.Dropdown(id="config-timeframe", options=TIMEFRAME_OPTIONS,
                                     value="1d", clearable=False, style={"fontSize": "14px"}),
                    ], style={"flex": "1"}),
                ], style={"display": "flex", "gap": "15px"}),

                html.Div([
                    html.Div([
                        html.Label("Start Date", style=FORM_LABEL),
                        dcc.DatePickerSingle(id="config-start-date",
                                             date="2023-01-01",
                                             min_date_allowed="2000-01-01",
                                             max_date_allowed="2030-12-31",
                                             display_format="YYYY-MM-DD",
                                             style={"width": "100%"}),
                    ], style={"flex": "1"}),
                    html.Div([
                        html.Label("End Date", style=FORM_LABEL),
                        dcc.DatePickerSingle(id="config-end-date",
                                             date=datetime.now().strftime("%Y-%m-%d"),
                                             min_date_allowed="2000-01-01",
                                             max_date_allowed="2030-12-31",
                                             display_format="YYYY-MM-DD",
                                             style={"width": "100%"}),
                    ], style={"flex": "1"}),
                    html.Div([
                        html.Label("Initial Capital ($)", style=FORM_LABEL),
                        dcc.Input(id="config-capital", type="number", value=10000,
                                  style=FORM_INPUT),
                    ], style={"flex": "1"}),
                    html.Div([
                        html.Label("Position Size (%)", style=FORM_LABEL),
                        dcc.Input(id="config-position-size", type="number", value=100,
                                  min=1, max=100, style=FORM_INPUT),
                    ], style={"flex": "1"}),
                ], style={"display": "flex", "gap": "15px", "marginTop": "5px"}),

                html.Div([
                    html.Div([
                        html.Label("Stop Loss (%)", style=FORM_LABEL),
                        dcc.Input(id="config-stop-loss", type="number", value=None,
                                  placeholder="None", min=0, style=FORM_INPUT),
                    ], style={"flex": "1"}),
                    html.Div([
                        html.Label("Take Profit (%)", style=FORM_LABEL),
                        dcc.Input(id="config-take-profit", type="number", value=None,
                                  placeholder="None", min=0, style=FORM_INPUT),
                    ], style={"flex": "1"}),
                    html.Div(style={"flex": "2"}),  # spacer
                ], style={"display": "flex", "gap": "15px", "marginTop": "5px"}),
            ], style=CARD_STYLE),

            # Run button + status
            html.Div([
                html.Button(
                    "Run Backtest",
                    id="run-backtest-btn",
                    n_clicks=0,
                    style={
                        "padding": "12px 40px",
                        "backgroundColor": "#3498db",
                        "color": "white",
                        "border": "none",
                        "borderRadius": "6px",
                        "fontSize": "16px",
                        "fontWeight": "bold",
                        "cursor": "pointer",
                    },
                ),
                dcc.Loading(
                    id="run-loading",
                    type="circle",
                    children=html.Div(id="run-status-output", style={"marginTop": "10px"}),
                ),
            ], style={"textAlign": "center", "marginTop": "20px", "marginBottom": "30px"}),
        ],
        style={"display": "block"},
    )

    # --- Results page ---
    results_page = html.Div(
        id="page-results",
        children=[
            html.H2("Results", style={"marginBottom": "5px"}),
            html.Div(id="results-run-label",
                     style={"color": "#666", "marginBottom": "10px", "fontSize": "14px"}),
            dcc.Tabs(id="results-tabs", value="overview", children=[
                dcc.Tab(label="Overview", value="overview"),
                dcc.Tab(label="Charts", value="charts"),
                dcc.Tab(label="Trades", value="trades"),
            ]),
            html.Div(id="results-content", style={"padding": "10px"}),
        ],
        style={"display": "none"},
    )

    # --- Leaderboard page ---
    leaderboard_page = html.Div(
        id="page-leaderboard",
        children=[
            html.Div([
                html.H2("Strategy Leaderboard", style={"marginBottom": "5px", "display": "inline-block"}),
                html.Button("Clear All Results", id="clear-all-btn", n_clicks=0,
                            style={**BUTTON_STYLE, "backgroundColor": "#e74c3c",
                                   "color": "white", "float": "right", "marginTop": "8px"}),
            ], style={"overflow": "hidden"}),
            html.P("Click any row to load that strategy in the Results view.",
                   style={"color": "#666", "marginTop": "0", "fontSize": "14px"}),
            html.Div(id="lb-selected-indicator",
                     style={"textAlign": "center", "padding": "8px", "fontSize": "14px"}),
            dcc.ConfirmDialog(id="clear-all-confirm",
                              message="Are you sure you want to delete ALL past results? This cannot be undone."),
            html.Div(id="leaderboard-table-container", children=[
                dash_table.DataTable(
                    id="leaderboard-table",
                    data=[],
                    columns=[],
                    style_table={"display": "none"},
                    style_cell={"textAlign": "center", "padding": "10px", "fontSize": "13px",
                                "cursor": "pointer"},
                    style_header={"backgroundColor": "#1a1a2e", "color": "white",
                                  "fontWeight": "bold", "fontSize": "13px"},
                    style_data_conditional=[
                        {"if": {"state": "active"}, "backgroundColor": "#bbdefb",
                         "border": "1px solid #1976d2"},
                    ],
                    page_size=20,
                ),
            ]),
        ],
        style={"display": "none"},
    )

    # --- Compare page ---
    compare_page = html.Div(
        id="page-compare",
        children=[
            html.H2("Compare Strategies", style={"marginBottom": "5px"}),
            html.P("Select strategies to overlay equity curves and compare metrics.",
                   style={"color": "#666", "marginTop": "0", "fontSize": "14px"}),
            html.Div(id="compare-checklist-container", children=[
                dcc.Checklist(
                    id="compare-checklist",
                    options=[],
                    value=[],
                    style={"padding": "10px"},
                    labelStyle={"display": "block", "padding": "4px 0", "fontSize": "14px"},
                ),
            ], style={
                "maxHeight": "200px", "overflowY": "auto",
                "border": "1px solid #ddd", "borderRadius": "8px",
                "margin": "10px 0", "backgroundColor": "#fafafa",
            }),
            html.Div(id="compare-output"),
        ],
        style={"display": "none"},
    )

    # --- Scanner page ---
    from backtester.scanner.universe import UNIVERSE_OPTIONS

    scanner_universe_options = [
        {"label": label, "value": key}
        for key, (label, _) in UNIVERSE_OPTIONS.items()
    ]
    scanner_tf_options = [
        {"label": "1 Day", "value": "1d"},
        {"label": "1 Hour", "value": "1h"},
        {"label": "1 Week", "value": "1wk"},
    ]

    # Build scanner-specific condition rows with prefix "scan"
    scan_rows = [_make_condition_row("scan", i) for i in range(MAX_CONDITIONS)]
    scan_rows[0].style = {**scan_rows[0].style, "display": "block"}

    scanner_page = html.Div(
        id="page-scanner",
        children=[
            html.H2("Market Scanner", style={"marginBottom": "5px"}),
            html.P(
                "Scan US stocks/crypto to find symbols matching entry conditions right now.",
                style={"color": "#666", "marginTop": "0", "fontSize": "14px"},
            ),

            # Conditions section
            html.Div([
                html.H3("Conditions (find symbols where...)",
                        style={"marginBottom": "5px", "color": "#27ae60"}),
                html.Div(id="scan-conditions-container", children=scan_rows),
                html.Button("+ Add Condition", id="add-scan-btn", n_clicks=0,
                            style={"marginTop": "8px", "padding": "6px 16px",
                                   "backgroundColor": "#27ae60", "color": "white",
                                   "border": "none", "borderRadius": "4px", "cursor": "pointer"}),
                html.Div([
                    html.Label("Logic:", style={**FORM_LABEL, "display": "inline", "marginRight": "10px"}),
                    dcc.RadioItems(
                        id="scan-logic",
                        options=[{"label": "AND (all must be true)", "value": "AND"},
                                 {"label": "OR (any can be true)", "value": "OR"}],
                        value="AND",
                        inline=True,
                        style={"display": "inline-block", "fontSize": "14px"},
                    ),
                ], id="scan-logic-group", style={"marginTop": "10px", "display": "none"}),
            ], style=CARD_STYLE),

            html.Div([
                # Universe selection
                html.Div([
                    html.Label("Universe:", style={"fontWeight": "bold", "marginBottom": "3px"}),
                    dcc.Dropdown(
                        id="scanner-universe",
                        options=scanner_universe_options,
                        value="top100",
                        style={"width": "100%"},
                    ),
                ], style={"flex": "1", "marginRight": "15px"}),

                # Timeframe
                html.Div([
                    html.Label("Timeframe:", style={"fontWeight": "bold", "marginBottom": "3px"}),
                    dcc.Dropdown(
                        id="scanner-timeframe",
                        options=scanner_tf_options,
                        value="1d",
                        style={"width": "100%"},
                    ),
                ], style={"flex": "0.7", "marginRight": "15px"}),

                # Scan button
                html.Div([
                    html.Label("\u00A0", style={"display": "block", "marginBottom": "3px"}),
                    html.Button("Scan Now", id="scanner-run-btn", n_clicks=0,
                                style={**BUTTON_STYLE, "backgroundColor": "#27ae60",
                                       "color": "white", "width": "140px", "height": "36px"}),
                ]),
            ], style={"display": "flex", "alignItems": "flex-start", "marginBottom": "15px"}),

            # Shows what conditions are being scanned
            html.Div(id="scanner-status", style={"padding": "8px", "fontSize": "14px"}),

            # Results table wrapped in loading spinner
            dcc.Loading(
                id="scanner-loading",
                type="default",
                children=html.Div(id="scanner-results", children=[
                    dash_table.DataTable(
                        id="scanner-table",
                        data=[],
                        columns=[
                            {"name": "Symbol", "id": "Symbol"},
                            {"name": "Price", "id": "Price"},
                            {"name": "Signal", "id": "Signal"},
                            {"name": "Reason", "id": "Reason"},
                        ],
                        style_table={"overflowX": "auto"},
                        style_cell={"textAlign": "center", "padding": "8px", "fontSize": "13px"},
                        style_header={"backgroundColor": "#f0f0f0", "fontWeight": "bold"},
                        style_data_conditional=[
                            {
                                "if": {"filter_query": "{Signal} = 'BUY'", "column_id": "Signal"},
                                "color": "#27ae60", "fontWeight": "bold",
                            },
                        ],
                        page_size=25,
                    ),
                ]),
            ),
        ],
        style={"display": "none"},
    )

    # --- Main layout ---
    return html.Div([
        stores,
        sidebar,
        html.Div(
            [new_strategy_page, results_page, scanner_page, leaderboard_page, compare_page],
            style=CONTENT_STYLE,
        ),
    ])


# ---------------------------------------------------------------------------
# App factory
# ---------------------------------------------------------------------------

def create_app(result: BacktestResult | None = None) -> Dash:
    """Create the Dash app. If *result* is provided, pre-select it in Results."""
    import time
    app = Dash(
        __name__,
        title="Backtester Dashboard",
        suppress_callback_exceptions=True,
        serve_locally=True,
        update_title="Scanning...",
    )
    app.config.suppress_callback_exceptions = True

    store = ResultsStore()
    lb = Leaderboard(store)

    initial_id = result.id if result else ""
    app.layout = _build_layout(initial_result_id=initial_id)

    # ------------------------------------------------------------------
    # Helper: fresh result map
    # ------------------------------------------------------------------
    def _result_map() -> dict[str, BacktestResult]:
        return {r.id: r for r in store.list_all()}

    # ------------------------------------------------------------------
    # Navigation callback
    # ------------------------------------------------------------------
    @app.callback(
        Output("current-page", "data"),
        Output("nav-new", "style"),
        Output("nav-results", "style"),
        Output("nav-scanner", "style"),
        Output("nav-leaderboard", "style"),
        Output("nav-compare", "style"),
        Output("page-new", "style"),
        Output("page-results", "style"),
        Output("page-scanner", "style"),
        Output("page-leaderboard", "style"),
        Output("page-compare", "style"),
        Input("nav-new", "n_clicks"),
        Input("nav-results", "n_clicks"),
        Input("nav-scanner", "n_clicks"),
        Input("nav-leaderboard", "n_clicks"),
        Input("nav-compare", "n_clicks"),
        Input("run-complete-signal", "data"),
        State("current-page", "data"),
    )
    def navigate(n_new, n_results, n_scanner, n_lb, n_compare, run_signal, current):
        ctx = callback_context
        triggered = ctx.triggered[0]["prop_id"] if ctx.triggered else ""

        if "run-complete-signal" in triggered and run_signal:
            page = "results"
        elif "nav-new" in triggered:
            page = "new"
        elif "nav-results" in triggered:
            page = "results"
        elif "nav-scanner" in triggered:
            page = "scanner"
        elif "nav-leaderboard" in triggered:
            page = "leaderboard"
        elif "nav-compare" in triggered:
            page = "compare"
        else:
            page = current or "new"

        pages = ["new", "results", "scanner", "leaderboard", "compare"]
        nav_styles = {p: SIDEBAR_LINK_ACTIVE if page == p else SIDEBAR_LINK_STYLE for p in pages}
        page_styles = {p: {"display": "block"} if page == p else {"display": "none"} for p in pages}

        return (
            page,
            nav_styles["new"], nav_styles["results"], nav_styles["scanner"],
            nav_styles["leaderboard"], nav_styles["compare"],
            page_styles["new"], page_styles["results"], page_styles["scanner"],
            page_styles["leaderboard"], page_styles["compare"],
        )

    # ------------------------------------------------------------------
    # Add condition row callbacks (entry + exit)
    # ------------------------------------------------------------------
    for prefix in ("entry", "exit", "scan"):
        _register_add_condition_callback(app, prefix)

    # ------------------------------------------------------------------
    # Operator / value visibility callbacks for each condition row
    # ------------------------------------------------------------------
    for prefix in ("entry", "exit", "scan"):
        for idx in range(MAX_CONDITIONS):
            _register_indicator_change_callback(app, prefix, idx)

    # ------------------------------------------------------------------
    # Run backtest
    # ------------------------------------------------------------------
    # Build the State list for all condition fields
    condition_states = []
    for prefix in ("entry", "exit"):
        for idx in range(MAX_CONDITIONS):
            for field in ("indicator", "operator", "value", "fast", "slow",
                          "mtf-indicator", "mtf-timeframe", "mtf-period", "custom-col",
                          "mtf-value"):
                condition_states.append(State(f"{prefix}-cond-{idx}-{field}", "value"))

    @app.callback(
        Output("run-status-output", "children"),
        Output("selected-run-id", "data", allow_duplicate=True),
        Output("run-complete-signal", "data", allow_duplicate=True),
        Input("run-backtest-btn", "n_clicks"),
        [
            State("strategy-name", "value"),
            State("entry-logic", "value"),
            State("exit-logic", "value"),
            State("entry-count", "data"),
            State("exit-count", "data"),
            State("config-symbols", "value"),
            State("config-timeframe", "value"),
            State("config-start-date", "date"),
            State("config-end-date", "date"),
            State("config-capital", "value"),
            State("config-position-size", "value"),
            State("config-stop-loss", "value"),
            State("config-take-profit", "value"),
        ] + condition_states,
        prevent_initial_call=True,
    )
    def run_backtest(n_clicks, name, entry_logic, exit_logic,
                     entry_count, exit_count,
                     symbols_raw, timeframe, start_date, end_date,
                     capital, position_size, stop_loss, take_profit,
                     *cond_values):
        if not n_clicks:
            return no_update, no_update, no_update

        # Parse condition values from the flat list
        # Order: entry conditions (MAX_CONDITIONS * 10 fields), exit conditions (MAX_CONDITIONS * 10 fields)
        fields_per = 10  # indicator, operator, value, fast, slow, mtf-indicator, mtf-timeframe, mtf-period, custom-col, mtf-value
        entry_cond_vals = list(cond_values[:MAX_CONDITIONS * fields_per])
        exit_cond_vals = list(cond_values[MAX_CONDITIONS * fields_per:])

        try:
            # Validate name
            if not name or not name.strip():
                return _status_msg("Please enter a strategy name.", "red"), no_update, no_update

            # Parse conditions
            entry_conditions = _parse_conditions(entry_cond_vals, entry_count, fields_per)
            if not entry_conditions:
                return _status_msg("Add at least one entry condition.", "red"), no_update, no_update

            exit_conditions = _parse_conditions(exit_cond_vals, exit_count, fields_per)
            if not exit_conditions:
                return _status_msg("Add at least one exit condition.", "red"), no_update, no_update

            # Use StrategyBuilder helpers to derive indicators/params
            builder = StrategyBuilder()
            builder._mtf_requirements = _collect_mtf_requirements(
                entry_cond_vals, exit_cond_vals, entry_count, exit_count, fields_per
            )
            indicators_needed = builder._collect_indicators(entry_conditions, exit_conditions)
            parameters = builder._collect_params(entry_conditions, exit_conditions)

            strategy_def = StrategyDefinition(
                name=name.strip(),
                description="",
                entry_conditions=entry_conditions,
                exit_conditions=exit_conditions,
                entry_logic=entry_logic or "AND",
                exit_logic=exit_logic or "OR",
                indicators_needed=indicators_needed,
                parameters=parameters,
            )

            # Build config
            symbols = [s.strip().upper() for s in (symbols_raw or "AAPL").split(",") if s.strip()]
            tf = TimeFrame(timeframe) if timeframe else TimeFrame.D1
            sd = datetime.strptime(start_date[:10], "%Y-%m-%d") if start_date else datetime(2023, 1, 1)
            ed = datetime.strptime(end_date[:10], "%Y-%m-%d") if end_date else datetime(2024, 1, 1)
            cap = float(capital) if capital else 10000.0
            pos = float(position_size) if position_size else 100.0
            sl = float(stop_loss) if stop_loss else None
            tp = float(take_profit) if take_profit else None

            config = BacktestConfig(
                symbols=symbols,
                timeframe=tf,
                start_date=sd,
                end_date=ed,
                initial_capital=cap,
                position_size_pct=pos,
                stop_loss_pct=sl,
                take_profit_pct=tp,
                strategy=strategy_def,
            )

            # Run backtest with captured console output
            import io as _io
            from rich.console import Console as RichConsole
            from backtester.core.orchestrator import Orchestrator

            log_buffer = _io.StringIO()
            log_console = RichConsole(file=log_buffer, force_terminal=True, width=120)
            orch = Orchestrator(console=log_console)

            try:
                bt_result = orch.run(config, strategy_def, skip_confirm=True)
            except SystemExit:
                # Capture preflight output even on failure
                log_text = log_buffer.getvalue()
                log_html = _rich_text_to_html(log_text)
                msg = html.Div([
                    html.Span("Backtest aborted -- deal-breakers found.",
                              style={"color": "red", "fontWeight": "bold"}),
                    html.Div(log_html, style=_LOG_BOX_STYLE),
                ])
                return msg, no_update, no_update

            log_text = log_buffer.getvalue()
            log_html = _rich_text_to_html(log_text)

            msg = html.Div([
                html.Span("Backtest complete! ", style={"color": "#27ae60", "fontWeight": "bold"}),
                html.Span(f"Score: {bt_result.score:.1f}/10 | "
                          f"Return: {bt_result.metrics.get('total_return_pct', 0):.1f}% | "
                          f"Trades: {int(bt_result.metrics.get('total_trades', 0))}"),
                html.Br(),
                html.Span(f"Result ID: {bt_result.id}", style={"fontSize": "12px", "color": "#666"}),
                html.Div(log_html, style=_LOG_BOX_STYLE),
            ])
            return msg, bt_result.id, bt_result.id

        except Exception as e:
            # Capture any partial log output on error too
            partial_log = ""
            try:
                partial_log = log_buffer.getvalue()
            except Exception:
                pass
            tb = traceback.format_exc()
            children = [
                html.Span(f"Error: {e}", style={"color": "red", "fontWeight": "bold"}),
                html.Pre(tb, style={"fontSize": "11px", "maxHeight": "200px", "overflow": "auto",
                                    "backgroundColor": "#f5f5f5", "padding": "10px", "marginTop": "8px"}),
            ]
            if partial_log:
                children.insert(1, html.Div(_rich_text_to_html(partial_log), style=_LOG_BOX_STYLE))
            return html.Div(children), no_update, no_update

    # ------------------------------------------------------------------
    # Results page
    # ------------------------------------------------------------------
    @app.callback(
        Output("results-content", "children"),
        Output("results-run-label", "children"),
        Input("results-tabs", "value"),
        Input("selected-run-id", "data"),
    )
    def render_results(tab, selected_id):
        if not selected_id:
            return html.P("No result selected. Run a backtest or click a leaderboard row.",
                          style={"textAlign": "center", "color": "#999", "padding": "40px"}), ""

        rmap = _result_map()
        r = rmap.get(selected_id)
        if not r:
            return html.P(f"Result '{selected_id}' not found.",
                          style={"textAlign": "center", "color": "#e74c3c"}), ""

        # When a new run is selected, always show overview
        ctx = callback_context
        triggered = ctx.triggered[0]["prop_id"] if ctx.triggered else ""
        if "selected-run-id" in triggered:
            tab = "overview"

        label = f"Viewing: {r.strategy_name} ({r.id}) -- Score: {r.score:.1f}"

        # Unique wrapper IDs force Dash to fully replace the DOM node
        # instead of trying to diff in-place (which causes ghost elements)
        if tab == "overview":
            return html.Div(create_overview(r), id="active-tab-overview"), label
        elif tab == "charts":
            return html.Div(create_charts(r), id="active-tab-charts"), label
        elif tab == "trades":
            return html.Div(create_trade_table(r), id="active-tab-trades"), label
        return html.Div(), label

    # ------------------------------------------------------------------
    # Leaderboard page
    # ------------------------------------------------------------------
    @app.callback(
        Output("leaderboard-table", "data"),
        Output("leaderboard-table", "columns"),
        Output("leaderboard-table", "style_table"),
        Input("current-page", "data"),
        Input("run-complete-signal", "data"),
    )
    def refresh_leaderboard(page, _signal):
        rankings = lb.get_rankings()
        if not rankings:
            return [], [], {"display": "none"}

        lb_data = []
        for r in rankings:
            lb_data.append({
                "Rank": r["rank"],
                "ID": r["id"],
                "Strategy": r["strategy"],
                "Score": f"{r['score']:.1f}",
                "Return": f"{r['total_return']:.1f}%",
                "Sharpe": f"{r['sharpe']:.2f}",
                "Win Rate": f"{r['win_rate']:.1f}%",
                "Max DD": f"{r['max_drawdown']:.1f}%",
                "Trades": str(int(r.get("total_trades", 0))),
                "Symbols": r["symbols"],
                "Date": r["date"],
            })
        lb_columns = [{"name": k, "id": k} for k in lb_data[0].keys()]

        return lb_data, lb_columns, {"overflowX": "auto"}

    @app.callback(
        Output("selected-run-id", "data", allow_duplicate=True),
        Output("run-complete-signal", "data", allow_duplicate=True),
        Output("lb-selected-indicator", "children"),
        Input("leaderboard-table", "active_cell"),
        State("leaderboard-table", "data"),
        prevent_initial_call=True,
    )
    def on_leaderboard_click(active_cell, table_data):
        if not active_cell or not table_data:
            return no_update, no_update, ""
        row = table_data[active_cell["row"]]
        run_id = row.get("ID", "")
        rmap = _result_map()
        if run_id and run_id in rmap:
            msg = html.Span([
                "Loaded: ",
                html.B(f"{row.get('Strategy', '')} ({run_id})"),
                " -- switching to Results view",
            ], style={"color": "#1976d2"})
            # Use run_id as signal to navigate to results
            return run_id, f"lb-{run_id}", msg
        return no_update, no_update, ""

    # ------------------------------------------------------------------
    # Compare page
    # ------------------------------------------------------------------
    @app.callback(
        Output("compare-checklist", "options"),
        Input("current-page", "data"),
        Input("run-complete-signal", "data"),
    )
    def refresh_compare_checklist(page, _signal):
        all_results = store.list_all()
        options = []
        for r in all_results:
            label = (
                f"{r.strategy_name} ({r.id}) -- "
                f"Score: {r.score:.1f}, Return: {r.metrics.get('total_return_pct', 0):.1f}%"
            )
            options.append({"label": label, "value": r.id})
        return options

    @app.callback(
        Output("compare-output", "children"),
        Input("compare-checklist", "value"),
    )
    def on_compare_select(selected_ids):
        if not selected_ids or len(selected_ids) < 2:
            return html.P(
                "Select at least 2 strategies above to compare.",
                style={"textAlign": "center", "color": "#999", "padding": "40px"},
            )
        rmap = _result_map()
        selected = [rmap[rid] for rid in selected_ids if rid in rmap]
        if len(selected) < 2:
            return html.P("Not enough valid results.", style={"textAlign": "center", "color": "#999"})

        return _build_compare_content(selected)

    # ------------------------------------------------------------------
    # Save strategy
    # ------------------------------------------------------------------
    save_states = []
    for prefix in ("entry", "exit"):
        for idx in range(MAX_CONDITIONS):
            for field in ("indicator", "operator", "value", "fast", "slow",
                          "mtf-indicator", "mtf-timeframe", "mtf-period", "custom-col",
                          "mtf-value"):
                save_states.append(State(f"{prefix}-cond-{idx}-{field}", "value"))

    @app.callback(
        Output("save-load-status", "children"),
        Output("load-strategy-dd", "options"),
        Input("save-strategy-btn", "n_clicks"),
        [
            State("strategy-name", "value"),
            State("entry-logic", "value"),
            State("exit-logic", "value"),
            State("entry-count", "data"),
            State("exit-count", "data"),
            State("config-symbols", "value"),
            State("config-timeframe", "value"),
            State("config-start-date", "date"),
            State("config-end-date", "date"),
            State("config-capital", "value"),
            State("config-position-size", "value"),
            State("config-stop-loss", "value"),
            State("config-take-profit", "value"),
        ] + save_states,
        prevent_initial_call=True,
    )
    def save_strategy(n_clicks, name, entry_logic, exit_logic,
                      entry_count, exit_count,
                      symbols, timeframe, start_date, end_date,
                      capital, position_size, stop_loss, take_profit,
                      *cond_values):
        if not n_clicks:
            return no_update, no_update
        if not name or not name.strip():
            return html.Span("Enter a strategy name first.", style={"color": "red"}), no_update

        data = {
            "name": name.strip(),
            "entry_logic": entry_logic,
            "exit_logic": exit_logic,
            "entry_count": entry_count,
            "exit_count": exit_count,
            "symbols": symbols,
            "timeframe": timeframe,
            "start_date": start_date,
            "end_date": end_date,
            "capital": capital,
            "position_size": position_size,
            "stop_loss": stop_loss,
            "take_profit": take_profit,
            "conditions": list(cond_values),
        }
        filename = name.strip().replace(" ", "_").replace("/", "-")
        filepath = SAVED_STRATEGIES_DIR / f"{filename}.json"
        filepath.write_text(json.dumps(data, indent=2, default=str))
        msg = html.Span(f"Saved: {filename}", style={"color": "#8e44ad", "fontWeight": "bold"})
        return msg, _list_saved_strategies()

    # ------------------------------------------------------------------
    # Delete saved strategy
    # ------------------------------------------------------------------
    @app.callback(
        Output("save-load-status", "children", allow_duplicate=True),
        Output("load-strategy-dd", "options", allow_duplicate=True),
        Output("load-strategy-dd", "value", allow_duplicate=True),
        Input("delete-strategy-btn", "n_clicks"),
        State("load-strategy-dd", "value"),
        prevent_initial_call=True,
    )
    def delete_saved_strategy(n_clicks, selected):
        if not n_clicks or not selected:
            return no_update, no_update, no_update
        filepath = SAVED_STRATEGIES_DIR / f"{selected}.json"
        if filepath.exists():
            filepath.unlink()
        msg = html.Span(f"Deleted: {selected}", style={"color": "#e74c3c", "fontWeight": "bold"})
        return msg, _list_saved_strategies(), None

    # ------------------------------------------------------------------
    # Load strategy — populate form fields from saved JSON
    # ------------------------------------------------------------------
    load_outputs = [
        Output("strategy-name", "value", allow_duplicate=True),
        Output("entry-logic", "value", allow_duplicate=True),
        Output("exit-logic", "value", allow_duplicate=True),
        Output("entry-count", "data", allow_duplicate=True),
        Output("exit-count", "data", allow_duplicate=True),
        Output("config-symbols", "value", allow_duplicate=True),
        Output("config-timeframe", "value", allow_duplicate=True),
        Output("config-start-date", "date", allow_duplicate=True),
        Output("config-end-date", "date", allow_duplicate=True),
        Output("config-capital", "value", allow_duplicate=True),
        Output("config-position-size", "value", allow_duplicate=True),
        Output("config-stop-loss", "value", allow_duplicate=True),
        Output("config-take-profit", "value", allow_duplicate=True),
        Output("save-load-status", "children", allow_duplicate=True),
    ]
    # Add outputs for every condition field
    for prefix in ("entry", "exit"):
        for idx in range(MAX_CONDITIONS):
            for field in ("indicator", "operator", "value", "fast", "slow",
                          "mtf-indicator", "mtf-timeframe", "mtf-period", "custom-col",
                          "mtf-value"):
                load_outputs.append(Output(f"{prefix}-cond-{idx}-{field}", "value", allow_duplicate=True))
    # Add outputs for condition row visibility
    for prefix in ("entry", "exit"):
        for idx in range(MAX_CONDITIONS):
            load_outputs.append(Output(f"{prefix}-cond-{idx}-row", "style", allow_duplicate=True))
    # Logic group visibility
    load_outputs.append(Output("entry-logic-group", "style", allow_duplicate=True))
    load_outputs.append(Output("exit-logic-group", "style", allow_duplicate=True))

    @app.callback(
        load_outputs,
        Input("load-strategy-dd", "value"),
        prevent_initial_call=True,
    )
    def load_strategy(selected):
        n_no_update = len(load_outputs)
        if not selected:
            return [no_update] * n_no_update

        filepath = SAVED_STRATEGIES_DIR / f"{selected}.json"
        if not filepath.exists():
            result = [no_update] * n_no_update
            result[13] = html.Span("File not found.", style={"color": "red"})
            return result

        data = json.loads(filepath.read_text())

        # Base config fields (first 14 outputs)
        base = [
            data.get("name", ""),
            data.get("entry_logic", "AND"),
            data.get("exit_logic", "OR"),
            data.get("entry_count", 1),
            data.get("exit_count", 1),
            data.get("symbols", "AAPL"),
            data.get("timeframe", "1d"),
            data.get("start_date", "2023-01-01"),
            data.get("end_date", datetime.now().strftime("%Y-%m-%d")),
            data.get("capital", 10000),
            data.get("position_size", 100),
            data.get("stop_loss", None),
            data.get("take_profit", None),
            html.Span(f"Loaded: {selected}", style={"color": "#27ae60", "fontWeight": "bold"}),
        ]

        # Condition field values (10 fields * MAX_CONDITIONS * 2 prefixes)
        saved_conds = data.get("conditions", [])
        cond_outputs = list(saved_conds) if saved_conds else []
        # Pad to expected length
        total_cond_fields = MAX_CONDITIONS * 10 * 2
        while len(cond_outputs) < total_cond_fields:
            cond_outputs.append(None)
        cond_outputs = cond_outputs[:total_cond_fields]

        # Row visibility styles
        entry_count = data.get("entry_count", 1) or 1
        exit_count = data.get("exit_count", 1) or 1
        row_styles = []
        for count in (entry_count, exit_count):
            for idx in range(MAX_CONDITIONS):
                if idx < count:
                    row_styles.append({"display": "block", "marginBottom": "8px", "padding": "8px",
                                       "border": "1px solid #eee", "borderRadius": "6px",
                                       "backgroundColor": "#fff"})
                else:
                    row_styles.append({"display": "none", "marginBottom": "8px", "padding": "8px",
                                       "border": "1px solid #eee", "borderRadius": "6px",
                                       "backgroundColor": "#fff"})

        # Logic group visibility
        entry_logic_style = {"marginTop": "10px", "display": "block"} if entry_count >= 2 else {"marginTop": "10px", "display": "none"}
        exit_logic_style = {"marginTop": "10px", "display": "block"} if exit_count >= 2 else {"marginTop": "10px", "display": "none"}

        return base + cond_outputs + row_styles + [entry_logic_style, exit_logic_style]

    # ------------------------------------------------------------------
    # Clear all results
    # ------------------------------------------------------------------
    @app.callback(
        Output("clear-all-confirm", "displayed"),
        Input("clear-all-btn", "n_clicks"),
        prevent_initial_call=True,
    )
    def show_clear_confirm(n_clicks):
        if n_clicks:
            return True
        return False

    @app.callback(
        Output("leaderboard-table", "data", allow_duplicate=True),
        Output("leaderboard-table", "style_table", allow_duplicate=True),
        Output("lb-selected-indicator", "children", allow_duplicate=True),
        Output("run-complete-signal", "data", allow_duplicate=True),
        Input("clear-all-confirm", "submit_n_clicks"),
        prevent_initial_call=True,
    )
    def clear_all_results(submit_n_clicks):
        if not submit_n_clicks:
            return no_update, no_update, no_update, no_update
        # Delete all result files
        for f in store.results_dir.glob("*.json"):
            f.unlink()
        msg = html.Span("All results cleared.", style={"color": "#e74c3c", "fontWeight": "bold"})
        return [], {"display": "none"}, msg, f"cleared-{datetime.now().timestamp()}"

    # ------------------------------------------------------------------
    # Scanner callback — reads conditions from scanner's own form
    # ------------------------------------------------------------------
    scanner_cond_states = []
    for idx in range(MAX_CONDITIONS):
        for field in ("indicator", "operator", "value", "fast", "slow",
                      "mtf-indicator", "mtf-timeframe", "mtf-period", "custom-col",
                      "mtf-value"):
            scanner_cond_states.append(State(f"scan-cond-{idx}-{field}", "value"))

    @app.callback(
        Output("scanner-status", "children"),
        Output("scanner-table", "data"),
        Output("scanner-table", "columns"),
        Input("scanner-run-btn", "n_clicks"),
        [
            State("scan-logic", "value"),
            State("scan-count", "data"),
            State("scanner-universe", "value"),
            State("scanner-timeframe", "value"),
        ] + scanner_cond_states,
        prevent_initial_call=True,
    )
    def run_scanner(n_clicks, scan_logic, scan_count, universe_key, timeframe,
                    *scan_cond_values):
        if not n_clicks:
            return no_update, no_update, no_update

        # Parse conditions from the scanner's own form
        fields_per = 10
        cond_vals = list(scan_cond_values[:MAX_CONDITIONS * fields_per])
        entry_conditions = _parse_conditions(cond_vals, scan_count, fields_per)

        if not entry_conditions:
            return (
                html.Span("No conditions set. Add at least one condition above.",
                          style={"color": "red"}),
                no_update, no_update,
            )

        builder = StrategyBuilder()
        indicators_needed = builder._collect_indicators(entry_conditions, [])
        parameters = builder._collect_params(entry_conditions, [])

        strategy_def = StrategyDefinition(
            name="scanner",
            entry_conditions=entry_conditions,
            exit_conditions=[],
            entry_logic=scan_logic or "AND",
            exit_logic="OR",
            indicators_needed=indicators_needed,
            parameters=parameters,
        )

        # Get universe
        from backtester.scanner.universe import UNIVERSE_OPTIONS, get_full_sp500
        _, symbols = UNIVERSE_OPTIONS.get(universe_key, ("", []))
        if symbols is None:
            symbols = get_full_sp500()

        # Run scanner
        from backtester.scanner.engine import ScannerEngine
        scanner = ScannerEngine()

        try:
            results = scanner.scan(symbols, strategy_def, timeframe=timeframe)
        except Exception as e:
            return html.Span(f"Scanner error: {e}", style={"color": "red"}), no_update, no_update

        # Build table data
        buy_count = sum(1 for r in results if r.signal == "BUY")

        # Build columns dynamically based on indicators present
        base_cols = ["Symbol", "Price", "Signal", "Since", "Reason"]
        all_ind_keys = set()
        for r in results:
            all_ind_keys.update(r.indicator_values.keys())
        strat_indicators = set()
        for c in entry_conditions:
            strat_indicators.add(c.indicator.lower())
            if isinstance(c.value, str) and not c.value.replace(".", "").replace("-", "").isdigit():
                strat_indicators.add(c.value.lower())
        display_indicators = sorted(k for k in all_ind_keys if k in strat_indicators)

        columns = [{"name": c, "id": c} for c in base_cols + display_indicators]

        table_data = []
        for r in results:
            row = {
                "Symbol": r.symbol,
                "Price": f"${r.price:.2f}",
                "Signal": r.signal or "-",
                "Since": f"{r.bars_ago} bars" if r.bars_ago else "-",
                "Reason": r.reason or "",
            }
            for ind_key in display_indicators:
                val = r.indicator_values.get(ind_key)
                row[ind_key] = f"{val:.2f}" if val is not None else "-"
            table_data.append(row)

        # Build "scanning for" summary
        entry_desc = f" {scan_logic or 'AND'} ".join(
            f"{c.indicator} {c.operator} {c.value}" for c in entry_conditions
        )
        tf_labels = {"1d": "Daily", "1h": "1 Hour", "1wk": "Weekly"}
        tf_label = tf_labels.get(timeframe, timeframe)

        status = html.Div([
            html.Div([
                html.Span("Scanning for: ", style={"fontWeight": "bold"}),
                html.Span(entry_desc, style={"color": "#2c3e50",
                          "backgroundColor": "#ecf0f1", "padding": "2px 8px",
                          "borderRadius": "4px", "fontSize": "13px"}),
                html.Span(f"  |  Timeframe: {tf_label}", style={"fontWeight": "bold"}),
            ], style={"marginBottom": "8px"}),
            html.Div([
                html.Span(f"Scanned {len(symbols)} symbols. ", style={"fontWeight": "bold"}),
                html.Span(f"BUY signals: {buy_count}", style={"color": "#27ae60", "fontWeight": "bold"}),
                html.Span(f"  |  No signal: {len(results) - buy_count}",
                          style={"color": "#666"}),
            ]),
        ])

        return status, table_data, columns

    return app


# ---------------------------------------------------------------------------
# Condition-row callbacks (registered per-prefix and per-index)
# ---------------------------------------------------------------------------

def _register_add_condition_callback(app: Dash, prefix: str):
    """Register callback to show/hide condition rows and the logic selector."""
    row_outputs = [Output(f"{prefix}-cond-{i}-row", "style") for i in range(MAX_CONDITIONS)]

    @app.callback(
        row_outputs + [
            Output(f"{prefix}-count", "data"),
            Output(f"{prefix}-logic-group", "style"),
        ],
        Input(f"add-{prefix}-btn", "n_clicks"),
        State(f"{prefix}-count", "data"),
        prevent_initial_call=True,
    )
    def add_condition(n_clicks, current_count):
        new_count = min((current_count or 1) + 1, MAX_CONDITIONS)
        styles = []
        for i in range(MAX_CONDITIONS):
            if i < new_count:
                styles.append({"display": "block", "marginBottom": "8px", "padding": "8px",
                               "border": "1px solid #eee", "borderRadius": "6px",
                               "backgroundColor": "#fff"})
            else:
                styles.append({"display": "none", "marginBottom": "8px", "padding": "8px",
                               "border": "1px solid #eee", "borderRadius": "6px",
                               "backgroundColor": "#fff"})
        logic_style = {"marginTop": "10px", "display": "block"} if new_count >= 2 else {"marginTop": "10px", "display": "none"}
        return styles + [new_count, logic_style]


def _register_indicator_change_callback(app: Dash, prefix: str, idx: int):
    """Register callback that updates operator options and shows/hides value/crossover/mtf groups."""

    def _id(field):
        return f"{prefix}-cond-{idx}-{field}"

    @app.callback(
        Output(_id("operator"), "options"),
        Output(_id("operator"), "value"),
        Output(_id("value-group"), "style"),
        Output(_id("crossover-group"), "style"),
        Output(_id("mtf-group"), "style"),
        Output(_id("custom-group"), "style"),
        Output(_id("value"), "value"),
        Output(_id("fast"), "value"),
        Output(_id("slow"), "value"),
        Input(_id("indicator"), "value"),
        prevent_initial_call=True,
    )
    def on_indicator_change(ind_key):
        hide = {"display": "none"}
        show_inline = {"display": "inline-flex", "alignItems": "center", "gap": "4px"}
        show_flex = {"display": "flex", "alignItems": "center", "gap": "4px", "flexWrap": "wrap"}

        if not ind_key:
            return [], None, show_inline, hide, hide, hide, None, None, None

        # Find the indicator definition
        ind = None
        for i in INDICATORS:
            if i["key"] == ind_key:
                ind = i
                break

        if not ind:
            return [], None, show_inline, hide, hide, hide, None, None, None

        ops = [{"label": desc, "value": key} for key, desc in ind["operators"]]
        default_op = ind["operators"][0][0] if ind["operators"] else None

        if ind_key in ("ema_cross", "sma_cross", "ema_compare", "sma_compare"):
            # Crossover / Compare: show fast/slow, hide value
            fast_default = 8 if ind_key in ("ema_cross", "ema_compare") else 20
            slow_default = 21 if ind_key in ("ema_cross", "ema_compare") else 50
            return ops, default_op, hide, show_inline, hide, hide, None, fast_default, slow_default
        elif ind_key == "_mtf":
            # MTF: show mtf group AND value input (for threshold), hide crossover
            return ops, default_op, show_inline, hide, show_flex, hide, "0", None, None
        elif ind_key == "_custom":
            # Custom: show custom col + value
            return ops, default_op, show_inline, hide, hide, show_inline, "0", None, None
        else:
            # Standard: show value, hide crossover/mtf
            default_val = ind.get("value_default", "")
            return ops, default_op, show_inline, hide, hide, hide, default_val, None, None


# ---------------------------------------------------------------------------
# Parse form conditions into StrategyCondition list
# ---------------------------------------------------------------------------

def _parse_conditions(
    cond_values: list,
    count: int,
    fields_per: int,
) -> list[StrategyCondition]:
    """Parse the flat condition values into StrategyCondition objects."""
    conditions = []
    for i in range(count or 0):
        base = i * fields_per
        if base + fields_per > len(cond_values):
            break

        indicator = cond_values[base]       # indicator
        operator = cond_values[base + 1]    # operator
        value_raw = cond_values[base + 2]   # value
        fast = cond_values[base + 3]        # fast
        slow = cond_values[base + 4]        # slow
        mtf_ind = cond_values[base + 5]     # mtf-indicator
        mtf_tf = cond_values[base + 6]      # mtf-timeframe
        mtf_period = cond_values[base + 7]  # mtf-period
        custom_col = cond_values[base + 8]  # custom-col
        mtf_value = cond_values[base + 9]   # mtf-value (threshold)

        if not indicator or not operator:
            continue

        # Determine the actual indicator key and value
        if indicator in ("ema_cross", "sma_cross", "ema_compare", "sma_compare"):
            # Crossover / Compare
            f = int(fast) if fast else (8 if indicator in ("ema_cross", "ema_compare") else 20)
            s = int(slow) if slow else (21 if indicator in ("ema_cross", "ema_compare") else 50)
            value = f"{f},{s}"
            ind_key = indicator
        elif indicator == "_mtf":
            # Multi-timeframe
            if mtf_ind is None or mtf_tf is None:
                continue
            mtf_idx = int(mtf_ind)
            if mtf_idx < 0 or mtf_idx >= len(MTF_INDICATORS):
                continue
            mtf_info = MTF_INDICATORS[mtf_idx]
            column = mtf_info["column"]
            # Handle period substitution
            if mtf_info.get("ask_period") and mtf_period:
                column = column.format(period=int(mtf_period))
            elif mtf_info.get("ask_period"):
                column = column.format(period=mtf_info.get("default_period", 20))
            prefix = MTF_PREFIXES.get(mtf_tf, mtf_tf)
            ind_key = f"{prefix}_{column}"
            # Use the dedicated MTF threshold field
            raw = mtf_value if mtf_value is not None and mtf_value != "" else value_raw
            try:
                value = float(raw) if raw else 0
            except (ValueError, TypeError):
                value = raw or 0
        elif indicator == "_custom":
            ind_key = custom_col.strip() if custom_col else indicator
            try:
                value = float(value_raw) if value_raw else 0
            except (ValueError, TypeError):
                value = value_raw or 0
        else:
            ind_key = indicator
            val_default = ""
            for ind_def in INDICATORS:
                if ind_def["key"] == indicator:
                    val_default = ind_def.get("value_default", "")
                    break
            raw = value_raw if value_raw is not None and value_raw != "" else val_default
            try:
                value = float(raw) if raw else 0
            except (ValueError, TypeError):
                value = raw or "signal"

        conditions.append(StrategyCondition(indicator=ind_key, operator=operator, value=value))

    return conditions


def _collect_mtf_requirements(
    entry_vals: list, exit_vals: list,
    entry_count: int, exit_count: int,
    fields_per: int,
) -> list[dict]:
    """Collect MTF requirements from form values for the StrategyBuilder."""
    reqs = []
    for cond_values, count in [(entry_vals, entry_count), (exit_vals, exit_count)]:
        for i in range(count or 0):
            base = i * fields_per
            if base + fields_per > len(cond_values):
                break
            indicator = cond_values[base]
            mtf_ind = cond_values[base + 5]
            mtf_tf = cond_values[base + 6]
            mtf_period = cond_values[base + 7]

            if indicator != "_mtf" or mtf_ind is None or mtf_tf is None:
                continue

            mtf_idx = int(mtf_ind)
            if mtf_idx < 0 or mtf_idx >= len(MTF_INDICATORS):
                continue

            mtf_info = MTF_INDICATORS[mtf_idx]
            column = mtf_info["column"]
            if mtf_info.get("ask_period") and mtf_period:
                column = column.format(period=int(mtf_period))
            elif mtf_info.get("ask_period"):
                column = column.format(period=mtf_info.get("default_period", 20))

            prefix = MTF_PREFIXES.get(mtf_tf, mtf_tf)
            reqs.append({
                "timeframe": mtf_tf,
                "indicator": mtf_info["key"],
                "column": column,
                "prefix": prefix,
                "custom": False,
            })
    return reqs


def _status_msg(text: str, color: str = "#333") -> html.Span:
    return html.Span(text, style={"color": color, "fontWeight": "bold"})


_LOG_BOX_STYLE = {
    "marginTop": "12px",
    "padding": "12px",
    "backgroundColor": "#1a1a2e",
    "color": "#e0e0e0",
    "borderRadius": "6px",
    "fontFamily": "Consolas, 'Courier New', monospace",
    "fontSize": "12px",
    "maxHeight": "350px",
    "overflowY": "auto",
    "whiteSpace": "pre-wrap",
    "lineHeight": "1.5",
}

# ANSI color code to CSS color mapping
_ANSI_COLORS = {
    "30": "#555", "31": "#e74c3c", "32": "#27ae60", "33": "#f39c12",
    "34": "#3498db", "35": "#9b59b6", "36": "#1abc9c", "37": "#ecf0f1",
    "90": "#888", "91": "#ff6b6b", "92": "#2ecc71", "93": "#f1c40f",
    "94": "#5dade2", "95": "#bb8fce", "96": "#48c9b0", "97": "#fff",
}


def _rich_text_to_html(text: str) -> html.Div:
    """Convert Rich console output (with ANSI codes) to Dash HTML elements."""
    import re

    lines = text.split("\n")
    elements = []

    for line in lines:
        if not line.strip():
            elements.append(html.Br())
            continue

        parts = []
        pos = 0
        # Match ANSI escape sequences: ESC[...m
        for m in re.finditer(r'\x1b\[([0-9;]*)m', line):
            # Text before this escape
            before = line[pos:m.start()]
            if before:
                parts.append(before)

            codes = m.group(1).split(";")
            style = {}
            for code in codes:
                if code in _ANSI_COLORS:
                    style["color"] = _ANSI_COLORS[code]
                elif code == "1":
                    style["fontWeight"] = "bold"
                elif code == "0":
                    style = {}  # reset

            # Find text until next escape or end of line
            next_esc = re.search(r'\x1b\[', line[m.end():])
            if next_esc:
                content = line[m.end():m.end() + next_esc.start()]
                pos = m.end() + next_esc.start()
            else:
                content = line[m.end():]
                pos = len(line)

            if content and style:
                parts.append(html.Span(content, style=style))
            elif content:
                parts.append(content)

        # Remaining text after last escape
        remainder = line[pos:]
        if remainder:
            parts.append(remainder)

        if not parts:
            parts = [line]

        elements.append(html.Div(parts))

    return html.Div(elements)


def _build_compare_content(results: list[BacktestResult]) -> html.Div:
    """Build the comparison charts and table."""
    children = []

    # Equity curve overlay
    eq_fig = go.Figure()
    for i, r in enumerate(results):
        color = COLORS[i % len(COLORS)]
        if r.equity_curve and r.equity_dates:
            initial = r.equity_curve[0] if r.equity_curve[0] != 0 else 1
            pct_curve = [(v / initial - 1) * 100 for v in r.equity_curve]
            eq_fig.add_trace(go.Scatter(
                x=r.equity_dates,
                y=pct_curve,
                mode="lines",
                name=f"{r.strategy_name} ({r.id})",
                line=dict(color=color, width=2),
                hovertemplate=(
                    f"<b>{r.strategy_name}</b><br>"
                    "Date: %{x|%Y-%m-%d}<br>"
                    "Return: %{y:.2f}%<extra></extra>"
                ),
            ))

    eq_fig.add_hline(y=0, line_dash="dash", line_color="gray")
    eq_fig.update_layout(
        title="Equity Curves Comparison (% Return)",
        xaxis_title="Date", yaxis_title="Return (%)",
        height=500, hovermode="x unified", yaxis_tickformat=".1f",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="center", x=0.5),
    )
    children.append(dcc.Graph(figure=eq_fig))
    children.append(_create_metrics_table(results))

    return html.Div(children)


# ---------------------------------------------------------------------------
# Entry points
# ---------------------------------------------------------------------------

def open_charts(result: BacktestResult, port: int = 8050):
    """Open the dashboard in a browser, pre-selecting the given result."""
    app = create_app(result)

    timer = threading.Timer(1.5, lambda: webbrowser.open(f"http://127.0.0.1:{port}"))
    timer.daemon = True
    timer.start()

    print(f"\nDashboard running at http://127.0.0.1:{port}")
    print("Press Ctrl+C to stop.\n")
    app.run(debug=False, port=port)


def open_web(port: int = 8050):
    """Open the dashboard in a browser without a pre-selected result."""
    app = create_app()

    timer = threading.Timer(1.5, lambda: webbrowser.open(f"http://127.0.0.1:{port}"))
    timer.daemon = True
    timer.start()

    print(f"\nDashboard running at http://127.0.0.1:{port}")
    print("Press Ctrl+C to stop.\n")
    app.run(debug=False, port=port)
