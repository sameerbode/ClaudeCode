from dash import html, dash_table
from backtester.core.models import BacktestResult
from backtester.store.leaderboard import Leaderboard


def create_leaderboard_table(
    all_results: list[BacktestResult],
    selected_id: str = "",
) -> html.Div:
    """Create interactive leaderboard — click a row to load that strategy."""
    lb = Leaderboard()
    rankings = lb.get_rankings()

    if not rankings:
        return html.Div(html.P(
            "No runs recorded yet.",
            style={"textAlign": "center", "color": "#666", "padding": "40px"},
        ))

    data = []
    for r in rankings:
        data.append({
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

    columns = [{"name": k, "id": k} for k in data[0].keys()]

    # Highlight the selected row
    style_data_conditional = [
        {
            "if": {"filter_query": f'{{ID}} = "{selected_id}"'},
            "backgroundColor": "#e3f2fd",
            "fontWeight": "bold",
        },
        {
            "if": {"state": "active"},
            "backgroundColor": "#bbdefb",
            "border": "1px solid #1976d2",
        },
    ]

    table = dash_table.DataTable(
        id="leaderboard-table",
        data=data,
        columns=columns,
        style_table={"overflowX": "auto"},
        style_cell={"textAlign": "center", "padding": "10px", "fontSize": "13px",
                     "cursor": "pointer"},
        style_header={"backgroundColor": "#1a1a2e", "color": "white",
                      "fontWeight": "bold", "fontSize": "13px"},
        style_data_conditional=style_data_conditional,
        page_size=20,
    )

    return html.Div([
        html.H2("Strategy Leaderboard", style={"textAlign": "center", "marginTop": "20px"}),
        html.P(
            "Click any row to load that strategy's Overview, Charts, and Trades.",
            style={"textAlign": "center", "color": "#666", "fontSize": "14px"},
        ),
        table,
    ])


# Keep backward compatibility
def create_leaderboard_layout() -> html.Div:
    return create_leaderboard_table([], "")
