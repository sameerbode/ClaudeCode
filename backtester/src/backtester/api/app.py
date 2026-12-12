from __future__ import annotations

import os
import sys

# Ensure UTF-8 output on Windows so Rich unicode characters don't crash
if sys.platform == "win32":
    os.environ.setdefault("PYTHONIOENCODING", "utf-8")
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

from datetime import datetime

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from backtester.api.schemas import (
    BacktestRequest,
    BacktestResponse,
    FormOptionsResponse,
    IndicatorInfo,
    LeaderboardEntry,
    MtfIndicatorInfo,
    TimeframeInfo,
    TradeOut,
)
from backtester.core.models import (
    BacktestConfig,
    StrategyCondition,
    StrategyDefinition,
    TimeFrame,
)
from backtester.core.orchestrator import Orchestrator
from backtester.indicators.registry import list_indicators
from backtester.store.leaderboard import Leaderboard
from backtester.store.results import ResultsStore
from backtester.strategies.builder import (
    INDICATORS,
    MTF_INDICATORS,
    MTF_TIMEFRAMES,
    StrategyBuilder,
)

app = FastAPI(title="Backtester API", version="1.0.0")

# Allow all origins for local dev — tighten in production
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

store = ResultsStore()
leaderboard = Leaderboard(store)


# ------------------------------------------------------------------
# Form options — everything the frontend needs to build the UI
# ------------------------------------------------------------------

@app.get("/api/options", response_model=FormOptionsResponse)
def get_form_options():
    """Return all available indicators, operators, timeframes for the strategy form."""
    indicators = []
    for ind in INDICATORS:
        operators = [{"key": op[0], "label": op[1]} for op in ind["operators"]]
        indicators.append(IndicatorInfo(
            key=ind["key"],
            name=ind["name"],
            description=ind["desc"],
            operators=operators,
            value_prompt=ind.get("value_prompt"),
            value_default=ind.get("value_default"),
        ))

    mtf_indicators = []
    for mtf in MTF_INDICATORS:
        mtf_indicators.append(MtfIndicatorInfo(
            key=mtf["key"],
            name=mtf["name"],
            column=mtf["column"],
            ask_period=mtf.get("ask_period", False),
            default_period=mtf.get("default_period"),
        ))

    timeframes = [
        TimeframeInfo(value=val, label=label)
        for val, label in MTF_TIMEFRAMES
    ]

    return FormOptionsResponse(
        indicators=indicators,
        mtf_indicators=mtf_indicators,
        timeframes=timeframes,
    )


# ------------------------------------------------------------------
# Run a backtest
# ------------------------------------------------------------------

@app.post("/api/backtest", response_model=BacktestResponse)
def run_backtest(req: BacktestRequest):
    """Run a full backtest and return results."""
    # Convert request to internal models
    entry_conditions = [
        StrategyCondition(indicator=c.indicator, operator=c.operator, value=c.value)
        for c in req.strategy.entry_conditions
    ]
    exit_conditions = [
        StrategyCondition(indicator=c.indicator, operator=c.operator, value=c.value)
        for c in req.strategy.exit_conditions
    ]

    # Use the builder's logic to derive indicators and params
    builder = StrategyBuilder()
    indicators_needed = builder._collect_indicators(entry_conditions, exit_conditions)
    parameters = builder._collect_params(entry_conditions, exit_conditions)

    strategy_def = StrategyDefinition(
        name=req.strategy.name,
        description=req.strategy.description,
        entry_conditions=entry_conditions,
        exit_conditions=exit_conditions,
        entry_logic=req.strategy.entry_logic,
        exit_logic=req.strategy.exit_logic,
        indicators_needed=indicators_needed,
        parameters=parameters,
    )

    try:
        timeframe = TimeFrame(req.timeframe)
    except ValueError:
        raise HTTPException(400, f"Invalid timeframe: {req.timeframe}")

    try:
        start_date = datetime.strptime(req.start_date, "%Y-%m-%d")
        end_date = datetime.strptime(req.end_date, "%Y-%m-%d")
    except ValueError:
        raise HTTPException(400, "Dates must be YYYY-MM-DD format")

    config = BacktestConfig(
        symbols=[s.upper() for s in req.symbols],
        timeframe=timeframe,
        start_date=start_date,
        end_date=end_date,
        initial_capital=req.initial_capital,
        position_size_pct=req.position_size_pct,
        commission_pct=req.commission_pct,
        stop_loss_pct=req.stop_loss_pct,
        take_profit_pct=req.take_profit_pct,
        strategy=strategy_def,
    )

    # Run the backtest
    try:
        orchestrator = Orchestrator()
        result = orchestrator.run(config, strategy_def, skip_confirm=True)
    except SystemExit:
        raise HTTPException(400, "Backtest failed — pre-flight deal-breakers found")
    except Exception as e:
        raise HTTPException(500, f"Backtest error: {str(e)}")

    # Convert to response
    trades = []
    for t in result.trades:
        duration = (t.exit_time - t.entry_time).days
        trades.append(TradeOut(
            entry_date=t.entry_time.strftime("%Y-%m-%d"),
            exit_date=t.exit_time.strftime("%Y-%m-%d"),
            entry_price=t.entry_price,
            exit_price=t.exit_price,
            quantity=t.quantity,
            side=t.side,
            pnl=round(t.pnl, 2),
            pnl_pct=round(t.pnl_pct, 2),
            exit_reason=t.exit_reason,
            duration_days=duration,
        ))

    return BacktestResponse(
        id=result.id,
        strategy_name=result.strategy_name,
        score=round(result.score, 1),
        metrics=result.metrics,
        trades=trades,
        equity_curve=result.equity_curve,
        equity_dates=[d.strftime("%Y-%m-%d") for d in result.equity_dates],
        config=config.model_dump(mode="json"),
    )


# ------------------------------------------------------------------
# Results & Leaderboard
# ------------------------------------------------------------------

@app.get("/api/results", response_model=list[BacktestResponse])
def list_results():
    """List all saved backtest results."""
    results = store.list_all()
    out = []
    for result in results:
        trades = []
        for t in result.trades:
            duration = (t.exit_time - t.entry_time).days
            trades.append(TradeOut(
                entry_date=t.entry_time.strftime("%Y-%m-%d"),
                exit_date=t.exit_time.strftime("%Y-%m-%d"),
                entry_price=t.entry_price,
                exit_price=t.exit_price,
                quantity=t.quantity,
                side=t.side,
                pnl=round(t.pnl, 2),
                pnl_pct=round(t.pnl_pct, 2),
                exit_reason=t.exit_reason,
                duration_days=duration,
            ))
        out.append(BacktestResponse(
            id=result.id,
            strategy_name=result.strategy_name,
            score=round(result.score, 1),
            metrics=result.metrics,
            trades=trades,
            equity_curve=result.equity_curve,
            equity_dates=[d.strftime("%Y-%m-%d") for d in result.equity_dates],
            config=result.config.model_dump(mode="json"),
        ))
    return out


@app.get("/api/results/{result_id}", response_model=BacktestResponse)
def get_result(result_id: str):
    """Get a single backtest result by ID."""
    result = store.load(result_id)
    if not result:
        raise HTTPException(404, f"Result {result_id} not found")

    trades = []
    for t in result.trades:
        duration = (t.exit_time - t.entry_time).days
        trades.append(TradeOut(
            entry_date=t.entry_time.strftime("%Y-%m-%d"),
            exit_date=t.exit_time.strftime("%Y-%m-%d"),
            entry_price=t.entry_price,
            exit_price=t.exit_price,
            quantity=t.quantity,
            side=t.side,
            pnl=round(t.pnl, 2),
            pnl_pct=round(t.pnl_pct, 2),
            exit_reason=t.exit_reason,
            duration_days=duration,
        ))

    return BacktestResponse(
        id=result.id,
        strategy_name=result.strategy_name,
        score=round(result.score, 1),
        metrics=result.metrics,
        trades=trades,
        equity_curve=result.equity_curve,
        equity_dates=[d.strftime("%Y-%m-%d") for d in result.equity_dates],
        config=result.config.model_dump(mode="json"),
    )


@app.delete("/api/results/{result_id}")
def delete_result(result_id: str):
    """Delete a backtest result."""
    if store.delete(result_id):
        return {"status": "deleted", "id": result_id}
    raise HTTPException(404, f"Result {result_id} not found")


@app.get("/api/leaderboard", response_model=list[LeaderboardEntry])
def get_leaderboard():
    """Get leaderboard rankings."""
    rankings = leaderboard.get_rankings()
    return [
        LeaderboardEntry(
            rank=r["rank"],
            id=r["id"],
            strategy=r["strategy"],
            score=r["score"],
            total_return=r["total_return"],
            sharpe=r["sharpe"],
            win_rate=r["win_rate"],
            max_drawdown=r["max_drawdown"],
            total_trades=int(r.get("total_trades", 0)),
            symbols=r["symbols"],
            timeframe=r.get("timeframe", ""),
            date=r["date"],
        )
        for r in rankings
    ]


@app.get("/api/compare")
def compare_results(ids: str):
    """Compare multiple results. Pass comma-separated IDs: ?ids=abc,def,ghi"""
    id_list = [i.strip() for i in ids.split(",") if i.strip()]
    if len(id_list) < 2:
        raise HTTPException(400, "Provide at least 2 comma-separated IDs")

    results = []
    for rid in id_list:
        r = store.load(rid)
        if not r:
            raise HTTPException(404, f"Result {rid} not found")
        results.append(r)

    comparison = []
    for r in results:
        initial = r.equity_curve[0] if r.equity_curve else 1
        pct_curve = [(v / initial - 1) * 100 for v in r.equity_curve] if r.equity_curve else []
        comparison.append({
            "id": r.id,
            "strategy_name": r.strategy_name,
            "score": round(r.score, 1),
            "metrics": r.metrics,
            "equity_curve_pct": pct_curve,
            "equity_dates": [d.strftime("%Y-%m-%d") for d in r.equity_dates],
            "symbols": r.config.symbols,
            "timeframe": r.config.timeframe.value,
        })

    return comparison


@app.get("/api/indicators")
def get_available_indicators():
    """List all registered indicator engine names."""
    return list_indicators()
