from dash import html, dcc
import plotly.graph_objects as go
from backtester.core.models import BacktestResult


def create_overview(result: BacktestResult) -> html.Div:
    """Create overview layout with key metrics and score gauge."""
    metrics = result.metrics

    # Score gauge
    gauge = go.Figure(go.Indicator(
        mode="gauge+number",
        value=result.score,
        title={"text": "Composite Score"},
        gauge={
            "axis": {"range": [1, 10]},
            "bar": {"color": "darkblue"},
            "steps": [
                {"range": [1, 4], "color": "red"},
                {"range": [4, 7], "color": "yellow"},
                {"range": [7, 10], "color": "green"},
            ],
        },
    ))
    gauge.update_layout(height=250, margin=dict(t=50, b=0, l=30, r=30))

    # Key metrics cards
    cards = []
    key_metrics = [
        ("Total Return", f"{metrics.get('total_return_pct', 0):.1f}%"),
        ("Sharpe Ratio", f"{metrics.get('sharpe_ratio', 0):.2f}"),
        ("Win Rate", f"{metrics.get('win_rate', 0):.1f}%"),
        ("Max Drawdown", f"{metrics.get('max_drawdown_pct', 0):.1f}%"),
        ("Profit Factor", f"{metrics.get('profit_factor', 0):.2f}"),
        ("Total Trades", f"{metrics.get('total_trades', 0):.0f}"),
        ("Total P&L", f"${metrics.get('total_pnl', 0):,.2f}"),
        ("Avg Trade Duration", f"{metrics.get('avg_trade_duration_days', 0):.1f}d"),
    ]

    for label, value in key_metrics:
        cards.append(html.Div([
            html.H4(label, style={"margin": "0", "color": "#666", "fontSize": "12px"}),
            html.P(value, style={"margin": "0", "fontSize": "20px", "fontWeight": "bold"}),
        ], style={
            "padding": "15px", "border": "1px solid #ddd", "borderRadius": "8px",
            "textAlign": "center", "backgroundColor": "#fafafa",
        }))

    return html.Div([
        html.H2(f"Results: {result.strategy_name}", style={"textAlign": "center"}),
        html.P(f"Symbols: {', '.join(result.config.symbols)} | "
               f"Timeframe: {result.config.timeframe.value}",
               style={"textAlign": "center", "color": "#666"}),
        dcc.Graph(figure=gauge),
        html.Div(cards, style={
            "display": "grid", "gridTemplateColumns": "repeat(4, 1fr)",
            "gap": "10px", "margin": "20px",
        }),
    ])
