from dash import html, dcc
import plotly.graph_objects as go
from backtester.core.models import BacktestResult


# Color palette for overlaying multiple equity curves
COLORS = [
    "#3498db", "#e74c3c", "#2ecc71", "#9b59b6", "#f39c12",
    "#1abc9c", "#e67e22", "#34495e", "#e91e63", "#00bcd4",
]


def create_compare_layout(
    all_results: list[BacktestResult],
    selected_results: list[BacktestResult],
) -> html.Div:
    """Create comparison view with checklist and overlaid equity curves + metrics table."""
    # Build checklist options from all results
    options = []
    for r in all_results:
        label = (
            f"{r.strategy_name} ({r.id}) — "
            f"Score: {r.score:.1f}, Return: {r.metrics.get('total_return_pct', 0):.1f}%"
        )
        options.append({"label": label, "value": r.id})

    selected_ids = [r.id for r in selected_results]

    children = [
        html.H2("Compare Strategies", style={"textAlign": "center", "marginTop": "20px"}),
        html.P(
            "Select strategies to overlay their equity curves and compare metrics.",
            style={"textAlign": "center", "color": "#666", "fontSize": "14px"},
        ),
        html.Div([
            dcc.Checklist(
                id="compare-checklist",
                options=options,
                value=selected_ids,
                style={"padding": "10px"},
                labelStyle={"display": "block", "padding": "4px 0", "fontSize": "14px"},
            ),
        ], style={
            "maxHeight": "200px", "overflowY": "auto",
            "border": "1px solid #ddd", "borderRadius": "8px",
            "margin": "10px 20px", "backgroundColor": "#fafafa",
        }),
    ]

    if not selected_results:
        children.append(html.P(
            "Select at least two strategies above to compare.",
            style={"textAlign": "center", "color": "#999", "padding": "40px"},
        ))
        return html.Div(children)

    # Equity curve overlay chart
    eq_fig = go.Figure()
    for i, r in enumerate(selected_results):
        color = COLORS[i % len(COLORS)]
        if r.equity_curve and r.equity_dates:
            # Normalize to percentage return for fair comparison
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
        xaxis_title="Date",
        yaxis_title="Return (%)",
        height=500,
        hovermode="x unified",
        yaxis_tickformat=".1f",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="center", x=0.5),
    )
    children.append(dcc.Graph(figure=eq_fig))

    # Metrics comparison table
    children.append(_create_metrics_table(selected_results))

    return html.Div(children)


def _create_metrics_table(results: list[BacktestResult]) -> html.Div:
    """Create a side-by-side metrics comparison table."""
    metrics_config = [
        ("Score", lambda r: f"{r.score:.1f}"),
        ("Total Return", lambda r: f"{r.metrics.get('total_return_pct', 0):.1f}%"),
        ("Total PnL", lambda r: f"${r.metrics.get('total_pnl', 0):,.2f}"),
        ("Sharpe Ratio", lambda r: f"{r.metrics.get('sharpe_ratio', 0):.2f}"),
        ("Sortino Ratio", lambda r: f"{r.metrics.get('sortino_ratio', 0):.2f}"),
        ("Win Rate", lambda r: f"{r.metrics.get('win_rate', 0):.1f}%"),
        ("Profit Factor", lambda r: f"{r.metrics.get('profit_factor', 0):.2f}"),
        ("Max Drawdown", lambda r: f"{r.metrics.get('max_drawdown_pct', 0):.1f}%"),
        ("Total Trades", lambda r: f"{r.metrics.get('total_trades', 0):.0f}"),
        ("Avg Win", lambda r: f"${r.metrics.get('avg_win', 0):.2f}"),
        ("Avg Loss", lambda r: f"${r.metrics.get('avg_loss', 0):.2f}"),
        ("Avg Duration", lambda r: f"{r.metrics.get('avg_trade_duration_days', 0):.1f}d"),
        ("Symbols", lambda r: ", ".join(r.config.symbols)),
        ("Period", lambda r: (
            f"{r.config.start_date.strftime('%Y-%m-%d')} to "
            f"{r.config.end_date.strftime('%Y-%m-%d')}"
        )),
    ]

    # Build header row
    header = [html.Th("Metric", style={"padding": "10px", "textAlign": "left"})]
    for i, r in enumerate(results):
        color = COLORS[i % len(COLORS)]
        header.append(html.Th(
            f"{r.strategy_name} ({r.id})",
            style={"padding": "10px", "textAlign": "center", "color": color},
        ))

    # Build data rows — highlight the best value in each row
    rows = []
    for metric_name, fmt_fn in metrics_config:
        cells = [html.Td(metric_name, style={
            "padding": "8px", "fontWeight": "bold", "borderRight": "1px solid #eee",
        })]

        # Get raw values for comparison (to highlight best)
        raw_vals = []
        for r in results:
            try:
                # Extract numeric for comparison
                s = fmt_fn(r).replace("$", "").replace(",", "").replace("%", "").replace("d", "")
                raw_vals.append(float(s))
            except (ValueError, TypeError):
                raw_vals.append(None)

        # Determine best (higher is better for most, lower for drawdown)
        lower_better = metric_name in ("Max Drawdown", "Avg Loss")
        best_idx = None
        if len(results) > 1:
            valid = [(i, v) for i, v in enumerate(raw_vals) if v is not None]
            if valid:
                if lower_better:
                    best_idx = min(valid, key=lambda x: x[1])[0]
                else:
                    best_idx = max(valid, key=lambda x: x[1])[0]

        for i, r in enumerate(results):
            style = {"padding": "8px", "textAlign": "center"}
            if i == best_idx and len(results) > 1:
                style["backgroundColor"] = "#e8f5e9"
                style["fontWeight"] = "bold"
            cells.append(html.Td(fmt_fn(r), style=style))

        rows.append(html.Tr(cells))

    table = html.Table(
        [html.Thead(html.Tr(header))] + [html.Tbody(rows)],
        style={
            "width": "100%", "borderCollapse": "collapse",
            "margin": "20px auto", "border": "1px solid #ddd",
        },
    )

    return html.Div([
        html.H3("Metrics Comparison", style={"textAlign": "center", "marginTop": "30px"}),
        table,
    ])
