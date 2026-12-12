from dash import html, dcc
import plotly.graph_objects as go
from backtester.core.models import BacktestResult


def create_charts(result: BacktestResult) -> html.Div:
    """Create equity curve with trade entries/exits, and drawdown chart."""
    children = []

    # Main chart: Equity curve with trade entry/exit markers overlaid
    if result.equity_curve and result.equity_dates:
        eq_fig = go.Figure()

        # Equity line
        eq_fig.add_trace(go.Scatter(
            x=result.equity_dates,
            y=result.equity_curve,
            mode="lines",
            name="Portfolio Value",
            line=dict(color="#3498db", width=2),
            hovertemplate="Date: %{x|%Y-%m-%d}<br>Portfolio: $%{y:,.2f}<extra></extra>",
        ))

        # Starting capital reference line
        initial = result.equity_curve[0] if result.equity_curve else 0
        eq_fig.add_hline(
            y=initial, line_dash="dash", line_color="gray",
            annotation_text=f"Starting Capital: ${initial:,.0f}",
            annotation_position="top left",
        )

        # Trade markers on the equity curve
        if result.trades:
            # Build a date->equity lookup from the equity curve
            equity_by_date: dict = {}
            for dt, eq in zip(result.equity_dates, result.equity_curve):
                # Normalize to date for matching
                key = dt.strftime("%Y-%m-%d") if hasattr(dt, 'strftime') else str(dt)[:10]
                equity_by_date[key] = eq

            entry_times = []
            entry_equity = []
            entry_texts = []
            exit_times = []
            exit_equity = []
            exit_texts = []
            pnl_colors = []

            running_capital = initial
            for t in result.trades:
                invested = t.entry_price * t.quantity
                exit_value = t.exit_price * t.quantity

                # Find equity at entry/exit time
                entry_key = t.entry_time.strftime("%Y-%m-%d")
                exit_key = t.exit_time.strftime("%Y-%m-%d")
                eq_at_entry = equity_by_date.get(entry_key, running_capital)
                eq_at_exit = equity_by_date.get(exit_key, running_capital + t.pnl)

                duration = (t.exit_time - t.entry_time).days

                entry_times.append(t.entry_time)
                entry_equity.append(eq_at_entry)
                entry_texts.append(
                    f"<b>BUY</b><br>"
                    f"Portfolio: ${eq_at_entry:,.2f}<br>"
                    f"Stock Price: ${t.entry_price:.2f}<br>"
                    f"Shares: {t.quantity:.4f}<br>"
                    f"Invested: ${invested:,.2f}<br>"
                    f"Trade Length: {duration} days"
                )

                exit_times.append(t.exit_time)
                exit_equity.append(eq_at_exit)
                pnl_sign = "+" if t.pnl >= 0 else ""
                exit_texts.append(
                    f"<b>SELL</b> ({t.exit_reason})<br>"
                    f"Portfolio: ${eq_at_exit:,.2f}<br>"
                    f"Stock Price: ${t.exit_price:.2f}<br>"
                    f"Shares: {t.quantity:.4f}<br>"
                    f"Exit Value: ${exit_value:,.2f}<br>"
                    f"P/L: {pnl_sign}${t.pnl:.2f} ({pnl_sign}{t.pnl_pct:.1f}%)<br>"
                    f"Trade Length: {duration} days"
                )
                pnl_colors.append("#27ae60" if t.pnl >= 0 else "#e74c3c")
                running_capital = eq_at_exit

            # Entry markers on equity curve — colored by trade outcome
            eq_fig.add_trace(go.Scatter(
                x=entry_times, y=entry_equity,
                mode="markers",
                name="Entry (BUY)",
                marker=dict(symbol="triangle-up", size=14, color=pnl_colors,
                            line=dict(width=1, color="white")),
                hovertext=entry_texts,
                hoverinfo="text",
            ))

            # Exit markers on equity curve
            eq_fig.add_trace(go.Scatter(
                x=exit_times, y=exit_equity,
                mode="markers",
                name="Exit (SELL)",
                marker=dict(symbol="triangle-down", size=14, color=pnl_colors,
                            line=dict(width=1, color="white")),
                hovertext=exit_texts,
                hoverinfo="text",
            ))

            # P/L annotations at exit points
            for i, t in enumerate(result.trades):
                pnl_sign = "+" if t.pnl >= 0 else ""
                color = pnl_colors[i]
                eq_fig.add_annotation(
                    x=exit_times[i],
                    y=exit_equity[i],
                    text=f"{pnl_sign}${t.pnl:.0f}",
                    showarrow=True,
                    arrowhead=0,
                    arrowcolor=color,
                    ax=40,
                    ay=-25 if (i % 2 == 0) else 25,
                    font=dict(size=11, color=color, family="Arial Black"),
                    bgcolor="rgba(255,255,255,0.8)",
                    bordercolor=color,
                    borderwidth=1,
                    borderpad=3,
                )

        eq_fig.update_layout(
            title="Portfolio Value with Trade Entries & Exits",
            xaxis_title="Date",
            yaxis_title="Portfolio Value ($)",
            height=500,
            hovermode="closest",
            yaxis_tickformat="$,.0f",
        )
        children.append(dcc.Graph(figure=eq_fig))

    # Drawdown chart
    if result.equity_curve:
        peak = result.equity_curve[0]
        drawdowns = []
        for val in result.equity_curve:
            if val > peak:
                peak = val
            dd = (peak - val) / peak * 100
            drawdowns.append(-dd)

        dd_fig = go.Figure()
        dd_fig.add_trace(go.Scatter(
            x=result.equity_dates,
            y=drawdowns,
            fill="tozeroy",
            name="Drawdown",
            line=dict(color="red"),
            hovertemplate="Date: %{x|%Y-%m-%d}<br>Drawdown: %{y:.2f}%<extra></extra>",
        ))
        dd_fig.update_layout(
            title="Drawdown",
            xaxis_title="Date",
            yaxis_title="Drawdown (%)",
            height=300,
        )
        children.append(dcc.Graph(figure=dd_fig))

    return html.Div(children)
