from dash import html, dash_table
from backtester.core.models import BacktestResult


def create_trade_table(result: BacktestResult) -> html.Div:
    """Create trade log table."""
    if not result.trades:
        return html.Div(html.P("No trades executed.", style={"textAlign": "center", "color": "#666"}))

    data = []
    for i, t in enumerate(result.trades, 1):
        invested = t.entry_price * t.quantity
        exit_value = t.exit_price * t.quantity
        duration = (t.exit_time - t.entry_time).days if t.entry_time and t.exit_time else 0
        data.append({
            "#": i,
            "Side": t.side.upper(),
            "Entry Date": t.entry_time.strftime("%Y-%m-%d") if t.entry_time else "",
            "Entry Price": f"${t.entry_price:.2f}",
            "Invested": f"${invested:,.2f}",
            "Shares": f"{t.quantity:.4f}",
            "Exit Date": t.exit_time.strftime("%Y-%m-%d") if t.exit_time else "",
            "Exit Price": f"${t.exit_price:.2f}",
            "Exit Value": f"${exit_value:,.2f}",
            "Days": duration,
            "PnL": f"${t.pnl:.2f}",
            "PnL Pct": f"{t.pnl_pct:+.2f}%",
            "Exit Reason": t.exit_reason,
        })

    columns = [{"name": k, "id": k} for k in data[0].keys()]

    # Color PnL/PnL Pct cells per row based on trade outcome
    style_data_conditional = []
    for i, t in enumerate(result.trades):
        color = "#e74c3c" if t.pnl < 0 else "#27ae60"
        style_data_conditional.append({
            "if": {"row_index": i, "column_id": "PnL"},
            "color": color, "fontWeight": "bold",
        })
        style_data_conditional.append({
            "if": {"row_index": i, "column_id": "PnL Pct"},
            "color": color, "fontWeight": "bold",
        })

    table = dash_table.DataTable(
        id="trade-log-table",
        data=data,
        columns=columns,
        style_table={"overflowX": "auto"},
        style_cell={"textAlign": "center", "padding": "8px", "fontSize": "13px"},
        style_header={"backgroundColor": "#f0f0f0", "fontWeight": "bold"},
        style_data_conditional=style_data_conditional,
        page_size=20,
    )

    # Summary stats
    total_pnl = sum(t.pnl for t in result.trades)
    winners = sum(1 for t in result.trades if t.pnl >= 0)
    losers = sum(1 for t in result.trades if t.pnl < 0)
    pnl_color = "#27ae60" if total_pnl >= 0 else "#e74c3c"

    summary = html.Div([
        html.Span(f"Total Trades: {len(result.trades)}  |  ", style={"fontWeight": "bold"}),
        html.Span(f"Winners: {winners}  |  ", style={"color": "#27ae60", "fontWeight": "bold"}),
        html.Span(f"Losers: {losers}  |  ", style={"color": "#e74c3c", "fontWeight": "bold"}),
        html.Span(f"Net P/L: ${total_pnl:,.2f}", style={"color": pnl_color, "fontWeight": "bold"}),
    ], style={"textAlign": "center", "padding": "15px", "fontSize": "16px"})

    return html.Div([
        html.H3("Trade Log", style={"textAlign": "center"}),
        summary,
        table,
    ])
