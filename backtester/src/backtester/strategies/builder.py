from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from rich.console import Console
from rich.prompt import Confirm, FloatPrompt, IntPrompt, Prompt
from rich.table import Table

from backtester.core.models import (
    BacktestConfig,
    StrategyCondition,
    StrategyDefinition,
    TimeFrame,
)

console = Console()
LAST_CONFIG_PATH = Path.home() / ".backtester" / "last_config.json"

# Each indicator: display name, description, available comparisons, and what value to ask for
INDICATORS = [
    {
        "key": "ema_cross",
        "name": "EMA Crossover",
        "desc": "Fast EMA crosses slow EMA  (e.g. 8 EMA crosses 21 EMA)",
        "operators": [
            ("crosses_above", "fast EMA crosses ABOVE slow EMA  (bullish / golden cross)"),
            ("crosses_below", "fast EMA crosses BELOW slow EMA  (bearish / death cross)"),
        ],
        "value_prompt": None,  # handled specially
        "value_default": None,
    },
    {
        "key": "sma_cross",
        "name": "SMA Crossover",
        "desc": "Fast SMA crosses slow SMA  (e.g. 50 SMA crosses 200 SMA)",
        "operators": [
            ("crosses_above", "fast SMA crosses ABOVE slow SMA  (bullish / golden cross)"),
            ("crosses_below", "fast SMA crosses BELOW slow SMA  (bearish / death cross)"),
        ],
        "value_prompt": None,  # handled specially
        "value_default": None,
    },
    {
        "key": "ema_compare",
        "name": "EMA vs EMA (position)",
        "desc": "Check if a fast EMA is currently above/below a slow EMA  (e.g. 8 EMA above 21 EMA)",
        "operators": [
            ("above", "fast EMA is ABOVE slow EMA  (bullish trend)"),
            ("below", "fast EMA is BELOW slow EMA  (bearish trend)"),
        ],
        "value_prompt": None,
        "value_default": None,
    },
    {
        "key": "sma_compare",
        "name": "SMA vs SMA (position)",
        "desc": "Check if a fast SMA is currently above/below a slow SMA  (e.g. 50 SMA above 200 SMA)",
        "operators": [
            ("above", "fast SMA is ABOVE slow SMA  (bullish trend)"),
            ("below", "fast SMA is BELOW slow SMA  (bearish trend)"),
        ],
        "value_prompt": None,
        "value_default": None,
    },
    {
        "key": "rsi",
        "name": "RSI (Relative Strength Index)",
        "desc": "Momentum oscillator (0-100). Oversold < 30, Overbought > 70",
        "operators": [
            ("below", "RSI is below a value    (e.g. RSI < 30 = oversold)"),
            ("above", "RSI is above a value    (e.g. RSI > 70 = overbought)"),
        ],
        "value_prompt": "RSI threshold (0-100)",
        "value_default": "30",
    },
    {
        "key": "sma",
        "name": "SMA (price vs SMA)",
        "desc": "Check if price is above/below a single SMA",
        "operators": [
            ("above", "price is ABOVE the SMA  (bullish)"),
            ("below", "price is BELOW the SMA  (bearish)"),
        ],
        "value_prompt": "SMA period (number of bars)",
        "value_default": "20",
    },
    {
        "key": "ema",
        "name": "EMA (price vs EMA)",
        "desc": "Check if price is above/below a single EMA",
        "operators": [
            ("above", "price is ABOVE the EMA  (bullish)"),
            ("below", "price is BELOW the EMA  (bearish)"),
        ],
        "value_prompt": "EMA period (number of bars)",
        "value_default": "20",
    },
    {
        "key": "macd",
        "name": "MACD",
        "desc": "Trend-following momentum. MACD line vs signal line crossover",
        "operators": [
            ("crosses_above", "MACD crosses ABOVE signal line  (bullish)"),
            ("crosses_below", "MACD crosses BELOW signal line  (bearish)"),
        ],
        "value_prompt": None,
        "value_default": "signal",
    },
    {
        "key": "bollinger",
        "name": "Bollinger Bands",
        "desc": "Volatility bands around SMA. Touch lower = potential bounce",
        "operators": [
            ("touches_lower", "price touches LOWER band  (potential buy)"),
            ("touches_upper", "price touches UPPER band  (potential sell)"),
        ],
        "value_prompt": None,
        "value_default": "band",
    },
    {
        "key": "stochastic",
        "name": "Stochastic Oscillator",
        "desc": "Momentum indicator (0-100). Oversold < 20, Overbought > 80",
        "operators": [
            ("below", "is below a value    (e.g. Stoch < 20 = oversold)"),
            ("above", "is above a value    (e.g. Stoch > 80 = overbought)"),
        ],
        "value_prompt": "Stochastic threshold (0-100)",
        "value_default": "20",
    },
    {
        "key": "atr",
        "name": "ATR (Average True Range)",
        "desc": "Measures volatility. Higher = more volatile",
        "operators": [
            ("above", "ATR is above a value  (high volatility)"),
            ("below", "ATR is below a value  (low volatility)"),
        ],
        "value_prompt": "ATR threshold",
        "value_default": "2.0",
    },
    {
        "key": "price",
        "name": "Price level",
        "desc": "Compare price directly against a fixed dollar value",
        "operators": [
            ("above", "price is ABOVE a value"),
            ("below", "price is BELOW a value"),
        ],
        "value_prompt": "Price level ($)",
        "value_default": "100",
    },
    {
        "key": "bx",
        "name": "BX Trender",
        "desc": "RSI of EMA spread (-50 to +50). Above 0 = bullish, below 0 = bearish",
        "operators": [
            ("above", "BX Trender is ABOVE a value  (e.g. > 0 = bullish)"),
            ("below", "BX Trender is BELOW a value  (e.g. < 0 = bearish)"),
        ],
        "value_prompt": "BX Trender threshold",
        "value_default": "0",
    },
    {
        "key": "_mtf",
        "name": "Multi-timeframe indicator",
        "desc": "Check an indicator from a DIFFERENT timeframe (e.g. weekly RSI on a daily chart)",
        "operators": [
            ("above", "indicator is ABOVE a value"),
            ("below", "indicator is BELOW a value"),
        ],
        "value_prompt": "Threshold value",
        "value_default": "0",
    },
    {
        "key": "_custom",
        "name": "Custom indicator (advanced)",
        "desc": "Use any indicator column name from your data",
        "operators": [
            ("above", "indicator is ABOVE a value"),
            ("below", "indicator is BELOW a value"),
        ],
        "value_prompt": "Threshold value",
        "value_default": "0",
    },
]

# Indicators available for multi-timeframe use (with the column name they produce)
MTF_INDICATORS = [
    {"key": "rsi", "name": "RSI", "column": "rsi"},
    {"key": "macd", "name": "MACD Line", "column": "macd"},
    {"key": "macd", "name": "MACD Histogram", "column": "macd_hist"},
    {"key": "macd", "name": "MACD Signal", "column": "macd_signal"},
    {"key": "sma", "name": "SMA", "column": "sma_{period}", "ask_period": True, "default_period": 20},
    {"key": "ema", "name": "EMA", "column": "ema_{period}", "ask_period": True, "default_period": 20},
    {"key": "stochastic", "name": "Stochastic %K", "column": "stoch_k"},
    {"key": "atr", "name": "ATR", "column": "atr"},
    {"key": "bollinger", "name": "Bollinger Upper", "column": "bb_upper"},
    {"key": "bollinger", "name": "Bollinger Lower", "column": "bb_lower"},
    {"key": "bx", "name": "BX Trender", "column": "bx"},
]

MTF_TIMEFRAMES = [
    ("1m", "1 Minute"), ("5m", "5 Minutes"), ("15m", "15 Minutes"),
    ("30m", "30 Minutes"), ("1h", "1 Hour"), ("4h", "4 Hours"),
    ("1d", "1 Day"), ("1wk", "1 Week"), ("1mo", "1 Month"),
]

# Short prefixes for MTF column naming (e.g. w_macd_hist for weekly MACD histogram)
MTF_PREFIXES = {
    "1m": "1m", "5m": "5m", "15m": "15m", "30m": "30m",
    "1h": "1h", "4h": "4h", "1d": "d", "1wk": "w", "1mo": "mo",
}

# Map indicator key to which indicator engine names are needed
INDICATOR_DEPS = {
    "rsi": ["rsi"],
    "sma": ["sma"],
    "ema": ["ema"],
    "sma_cross": ["sma"],
    "ema_cross": ["ema"],
    "ema_compare": ["ema"],
    "sma_compare": ["sma"],
    "macd": ["macd"],
    "bollinger": ["bollinger"],
    "stochastic": ["stochastic"],
    "atr": ["atr"],
    "price": [],
    "bx": ["bx"],
}


class StrategyBuilder:
    """Interactive strategy builder that walks user through setup."""

    def _save_last_config(self, strategy_def: StrategyDefinition, config: BacktestConfig) -> None:
        """Save the last used config so it can be reused next time."""
        LAST_CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
        data = {
            "strategy": strategy_def.model_dump(mode="json"),
            "config": config.model_dump(mode="json"),
        }
        LAST_CONFIG_PATH.write_text(json.dumps(data, indent=2, default=str))

    def _load_last_config(self) -> tuple[StrategyDefinition, BacktestConfig] | None:
        """Load the last used config if it exists."""
        if not LAST_CONFIG_PATH.exists():
            return None
        try:
            data = json.loads(LAST_CONFIG_PATH.read_text())
            strategy_def = StrategyDefinition.model_validate(data["strategy"])
            config = BacktestConfig.model_validate(data["config"])
            return strategy_def, config
        except Exception:
            return None

    def _display_saved_config(self, strategy_def: StrategyDefinition, config: BacktestConfig) -> None:
        """Show the previously saved config."""
        console.print("\n[bold yellow]Previous configuration found:[/bold yellow]")
        table = Table(show_header=True, header_style="bold blue")
        table.add_column("Setting", style="bold")
        table.add_column("Value")

        table.add_row("Strategy", strategy_def.name)
        table.add_row("Symbols", ", ".join(config.symbols))
        table.add_row("Timeframe", config.timeframe.value)
        start_str = config.start_date.strftime("%Y-%m-%d")
        end_str = config.end_date.strftime("%Y-%m-%d")
        table.add_row("Period", f"{start_str} to {end_str}")
        table.add_row("Capital", f"${config.initial_capital:,.2f}")
        table.add_row("Position Size", f"{config.position_size_pct}%")
        table.add_row("Stop-Loss", f"{config.stop_loss_pct}%" if config.stop_loss_pct else "None")
        table.add_row("Take-Profit", f"{config.take_profit_pct}%" if config.take_profit_pct else "None")

        console.print(table)
        self._display_conditions("Entry (BUY)", strategy_def.entry_conditions, strategy_def.entry_logic)
        self._display_conditions("Exit (SELL)", strategy_def.exit_conditions, strategy_def.exit_logic)

    def _modify_config(self, strategy_def: StrategyDefinition, config: BacktestConfig) -> tuple[StrategyDefinition, BacktestConfig]:
        """Let user selectively modify parts of a saved config."""
        tf_labels = {
            "1m": "1 Minute", "5m": "5 Minutes", "15m": "15 Minutes",
            "30m": "30 Minutes", "1h": "1 Hour", "4h": "4 Hours",
            "1d": "1 Day", "1wk": "1 Week", "1mo": "1 Month",
        }

        console.print("\n[bold cyan]What would you like to change?[/bold cyan]")
        console.print("  [bold]1.[/bold] Strategy name")
        console.print("  [bold]2.[/bold] Entry conditions")
        console.print("  [bold]3.[/bold] Exit conditions")
        console.print("  [bold]4.[/bold] Symbols")
        console.print("  [bold]5.[/bold] Timeframe & dates")
        console.print("  [bold]6.[/bold] Capital & position sizing")
        console.print("  [bold]7.[/bold] Stop-loss / Take-profit")
        console.print("  [bold]done[/bold] — keep everything else as-is")

        changes = Prompt.ask("\nEnter numbers to change (comma-separated, e.g. 1,4)", default="done")

        if changes.lower() == "done":
            return strategy_def, config

        to_change = {c.strip() for c in changes.split(",")}

        if "1" in to_change:
            strategy_def.name = Prompt.ask("Strategy name", default=strategy_def.name)
            strategy_def.description = Prompt.ask("Description", default=strategy_def.description)

        if "2" in to_change:
            strategy_def.entry_conditions = self._ask_conditions("Entry")
            if len(strategy_def.entry_conditions) > 1:
                strategy_def.entry_logic = Prompt.ask("Combine entry with", choices=["AND", "OR"], default=strategy_def.entry_logic)

        if "3" in to_change:
            strategy_def.exit_conditions = self._ask_conditions("Exit")
            if len(strategy_def.exit_conditions) > 1:
                strategy_def.exit_logic = Prompt.ask("Combine exit with", choices=["AND", "OR"], default=strategy_def.exit_logic)

        if "4" in to_change:
            symbols_raw = Prompt.ask("Symbols (comma-separated)", default=", ".join(config.symbols))
            config.symbols = [s.strip().upper() for s in symbols_raw.split(",")]

        if "5" in to_change:
            timeframes = list(TimeFrame)
            console.print("\n  Timeframes:")
            for i, tf in enumerate(timeframes, 1):
                label = tf_labels.get(tf.value, tf.value)
                current = " [green](current)[/green]" if tf == config.timeframe else ""
                console.print(f"    [bold]{i}.[/bold] {label}{current}")
            current_idx = timeframes.index(config.timeframe) + 1
            tf_choice = Prompt.ask("  Pick timeframe", default=str(current_idx))
            try:
                tf_idx = int(tf_choice) - 1
                config.timeframe = timeframes[tf_idx] if 0 <= tf_idx < len(timeframes) else config.timeframe
            except (ValueError, IndexError):
                pass
            start_str = Prompt.ask("Start date", default=config.start_date.strftime("%Y-%m-%d"))
            end_str = Prompt.ask("End date", default=config.end_date.strftime("%Y-%m-%d"))
            config.start_date = datetime.strptime(start_str, "%Y-%m-%d")
            config.end_date = datetime.strptime(end_str, "%Y-%m-%d")

        if "6" in to_change:
            config.initial_capital = FloatPrompt.ask("Initial capital ($)", default=config.initial_capital)
            config.position_size_pct = FloatPrompt.ask("Position size (%)", default=config.position_size_pct)

        if "7" in to_change:
            if Confirm.ask("Set a stop-loss?", default=config.stop_loss_pct is not None):
                config.stop_loss_pct = FloatPrompt.ask("Stop-loss (%)", default=config.stop_loss_pct or 5.0)
            else:
                config.stop_loss_pct = None
            if Confirm.ask("Set a take-profit?", default=config.take_profit_pct is not None):
                config.take_profit_pct = FloatPrompt.ask("Take-profit (%)", default=config.take_profit_pct or 10.0)
            else:
                config.take_profit_pct = None

        # Re-derive indicators and params after any condition changes
        strategy_def.indicators_needed = self._collect_indicators(
            strategy_def.entry_conditions, strategy_def.exit_conditions
        )
        strategy_def.parameters = self._collect_params(
            strategy_def.entry_conditions, strategy_def.exit_conditions
        )
        config.strategy = strategy_def

        return strategy_def, config

    def _show_indicator_menu(self) -> None:
        """Display the numbered indicator menu."""
        console.print()
        table = Table(
            title="Available Indicators",
            show_header=True,
            header_style="bold cyan",
            show_lines=True,
        )
        table.add_column("#", style="bold", width=4, justify="right")
        table.add_column("Indicator", style="bold")
        table.add_column("Description")

        for i, ind in enumerate(INDICATORS, 1):
            table.add_row(str(i), ind["name"], ind["desc"])

        console.print(table)

    def _pick_indicator(self) -> dict | str | None:
        """Let user pick an indicator by number.

        Returns:
            dict for a valid indicator, "back" to undo last, None for 'done'.
        """
        choice = Prompt.ask(
            "\nPick indicator # ([bold]done[/bold] to finish, [bold]back[/bold] to undo last)",
            default="done",
        )
        if choice.lower() == "done":
            return None
        if choice.lower() == "back":
            return "back"

        try:
            idx = int(choice) - 1
            if 0 <= idx < len(INDICATORS):
                return INDICATORS[idx]
        except ValueError:
            pass

        console.print(f"[red]Invalid choice '{choice}'. Enter 1-{len(INDICATORS)}, 'done', or 'back'.[/red]")
        return self._pick_indicator()

    def _pick_operator(self, indicator: dict) -> str:
        """Let user pick an operator by number for the chosen indicator."""
        operators = indicator["operators"]
        console.print(f"\n  [bold]{indicator['name']}[/bold] — how should it trigger?")
        for i, (op_key, op_desc) in enumerate(operators, 1):
            console.print(f"    [bold]{i}.[/bold] {op_desc}")

        choice = Prompt.ask("  Pick option", default="1")
        try:
            idx = int(choice) - 1
            if 0 <= idx < len(operators):
                return operators[idx][0]
        except ValueError:
            pass

        console.print(f"[red]Invalid choice. Enter 1-{len(operators)}.[/red]")
        return self._pick_operator(indicator)

    def _pick_value(self, indicator: dict) -> float | str:
        """Ask for the threshold value if the indicator needs one."""
        key = indicator["key"]

        # EMA crossover / compare — ask for fast and slow periods
        if key in ("ema_cross", "ema_compare"):
            fast = IntPrompt.ask("  Fast EMA period", default=8)
            slow = IntPrompt.ask("  Slow EMA period", default=21)
            return f"{fast},{slow}"

        # SMA crossover / compare — ask for fast and slow periods
        if key in ("sma_cross", "sma_compare"):
            fast = IntPrompt.ask("  Fast SMA period", default=20)
            slow = IntPrompt.ask("  Slow SMA period", default=50)
            return f"{fast},{slow}"

        if indicator["value_prompt"] is None:
            return indicator["value_default"]

        value_str = Prompt.ask(
            f"  {indicator['value_prompt']}",
            default=indicator["value_default"],
        )
        try:
            return float(value_str)
        except ValueError:
            return value_str

    def _pick_mtf_indicator(self) -> tuple[str, str, float | str] | None:
        """Walk user through picking a multi-timeframe indicator.

        Returns (indicator_key, operator, value) where indicator_key is
        prefixed with the timeframe, e.g. 'w_macd_hist' for weekly MACD histogram.
        Returns None if user cancels.
        """
        # Step 1: Pick the indicator
        console.print("\n  [bold]Pick the indicator to check from another timeframe:[/bold]")
        for i, mtf_ind in enumerate(MTF_INDICATORS, 1):
            console.print(f"    [bold]{i}.[/bold] {mtf_ind['name']}")
        custom_num = len(MTF_INDICATORS) + 1
        console.print(f"    [bold]{custom_num}.[/bold] Custom indicator (enter name)")

        choice = Prompt.ask("  Pick indicator #", default="1")
        try:
            idx = int(choice) - 1
            if idx == len(MTF_INDICATORS):
                # Custom indicator
                is_custom = True
                column = Prompt.ask("  Enter indicator/column name (e.g. bx_trender)")
                indicator_key = "_custom"
                indicator_name = column
            elif 0 <= idx < len(MTF_INDICATORS):
                is_custom = False
                mtf_ind = MTF_INDICATORS[idx]
                column = mtf_ind["column"]
                indicator_key = mtf_ind["key"]
                indicator_name = mtf_ind["name"]
            else:
                console.print("[red]Invalid choice.[/red]")
                return None
        except ValueError:
            console.print("[red]Invalid choice.[/red]")
            return None

        # If indicator needs a period (e.g. SMA, EMA), ask for it
        if not is_custom and MTF_INDICATORS[idx].get("ask_period"):
            period = IntPrompt.ask(
                f"  {indicator_name} period",
                default=MTF_INDICATORS[idx].get("default_period", 20),
            )
            column = column.format(period=period)

        # Step 2: Pick the timeframe
        console.print("\n  [bold]Pick the timeframe to pull this indicator from:[/bold]")
        for i, (tf_val, tf_label) in enumerate(MTF_TIMEFRAMES, 1):
            console.print(f"    [bold]{i}.[/bold] {tf_label}")

        tf_choice = Prompt.ask("  Pick timeframe #", default="8")  # default weekly
        try:
            tf_idx = int(tf_choice) - 1
            if not (0 <= tf_idx < len(MTF_TIMEFRAMES)):
                console.print("[red]Invalid choice.[/red]")
                return None
        except ValueError:
            console.print("[red]Invalid choice.[/red]")
            return None

        tf_val, tf_label = MTF_TIMEFRAMES[tf_idx]
        prefix = MTF_PREFIXES[tf_val]

        # Step 3: Pick operator
        console.print(f"\n  [bold]{indicator_name} ({tf_label})[/bold] — how should it trigger?")
        console.print(f"    [bold]1.[/bold] indicator is ABOVE a value")
        console.print(f"    [bold]2.[/bold] indicator is BELOW a value")
        op_choice = Prompt.ask("  Pick option", default="1")
        operator = "above" if op_choice != "2" else "below"

        # Step 4: Ask for threshold
        threshold_str = Prompt.ask("  Threshold value", default="0")
        try:
            threshold = float(threshold_str)
        except ValueError:
            threshold = threshold_str

        # Build the prefixed column key: e.g. "w_macd_hist" or "w_bx_trender"
        ind_key = f"{prefix}_{column}"

        # Store MTF metadata so orchestrator knows to fetch this data
        if not hasattr(self, "_mtf_requirements"):
            self._mtf_requirements = []
        self._mtf_requirements.append({
            "timeframe": tf_val,
            "indicator": indicator_key,
            "column": column,
            "prefix": prefix,
            "custom": is_custom,
        })

        console.print(
            f"  [dim]Will check {tf_label} {indicator_name} "
            f"(column: {ind_key}) {operator} {threshold}[/dim]"
        )

        return ind_key, operator, threshold

    def _ask_conditions(self, label: str) -> list[StrategyCondition]:
        """Walk user through adding conditions with numbered menus."""
        conditions: list[StrategyCondition] = []

        console.print(f"\n[bold cyan]{'=' * 40}[/bold cyan]")
        console.print(f"[bold cyan]  {label} Conditions[/bold cyan]")
        console.print(f"[bold cyan]  When should the strategy {label.upper()}?[/bold cyan]")
        console.print(f"[bold cyan]{'=' * 40}[/bold cyan]")

        self._show_indicator_menu()

        while True:
            result = self._pick_indicator()

            # Back — remove last condition
            if result == "back":
                if conditions:
                    removed = conditions.pop()
                    desc = self._describe_condition(removed.indicator, removed.operator, removed.value)
                    console.print(f"  [yellow]- Removed: {desc}[/yellow]")
                    console.print(f"  [dim]({len(conditions)} condition(s) remaining)[/dim]")
                else:
                    console.print("[yellow]Nothing to undo.[/yellow]")
                continue

            # Done
            if result is None:
                if not conditions:
                    console.print("[yellow]You need at least one condition. Please add one.[/yellow]")
                    continue
                break

            indicator = result

            ind_key = indicator["key"]

            # Multi-timeframe indicator — special flow
            if ind_key == "_mtf":
                mtf_result = self._pick_mtf_indicator()
                if mtf_result is None:
                    continue
                ind_key, operator, value = mtf_result
                conditions.append(
                    StrategyCondition(indicator=ind_key, operator=operator, value=value)
                )
                readable = self._describe_condition(ind_key, operator, value)
                console.print(f"\n  [green]+ Added: {readable}[/green]")
                console.print(f"  [dim]({len(conditions)} condition(s) so far)[/dim]")
                continue

            # Custom indicator — ask for column name
            if ind_key == "_custom":
                ind_key = Prompt.ask("  Enter the indicator/column name (e.g. vwap, obv, adx)")

            operator = self._pick_operator(indicator)
            value = self._pick_value(indicator)

            conditions.append(
                StrategyCondition(
                    indicator=ind_key,
                    operator=operator,
                    value=value,
                )
            )

            # Show human-readable summary of what was added
            readable = self._describe_condition(ind_key, operator, value)
            console.print(f"\n  [green]+ Added: {readable}[/green]")
            console.print(f"  [dim]({len(conditions)} condition(s) so far)[/dim]")

        return conditions

    def _describe_condition(self, key: str, operator: str, value: float | str) -> str:
        """Create a human-readable description of a condition."""
        # EMA/SMA crossover
        if key == "ema_cross" and "," in str(value):
            fast, slow = str(value).split(",")
            direction = "above" if "above" in operator else "below"
            return f"EMA {fast} crosses {direction} EMA {slow}"

        if key == "ema_compare" and "," in str(value):
            fast, slow = str(value).split(",")
            return f"EMA {fast} is {operator} EMA {slow}"

        if key == "sma_cross" and "," in str(value):
            fast, slow = str(value).split(",")
            direction = "above" if "above" in operator else "below"
            return f"SMA {fast} crosses {direction} SMA {slow}"

        if key == "sma_compare" and "," in str(value):
            fast, slow = str(value).split(",")
            return f"SMA {fast} is {operator} SMA {slow}"

        # Multi-timeframe indicator (prefixed key like w_macd_hist, mo_rsi)
        prefix_to_label = {v: k for k, v in MTF_PREFIXES.items()}
        for pfx, tf_val in prefix_to_label.items():
            if key.startswith(f"{pfx}_"):
                col_name = key[len(pfx) + 1:]  # strip prefix
                tf_label = dict(MTF_TIMEFRAMES).get(tf_val, tf_val)
                return f"{tf_label} {col_name.upper()} is {operator} {value}"

        names = {ind["key"]: ind["name"].split("(")[0].strip() for ind in INDICATORS}
        name = names.get(key, key.upper())

        if operator == "crosses_above":
            return f"{name} crosses above signal line"
        elif operator == "crosses_below":
            return f"{name} crosses below signal line"
        elif operator == "touches_lower":
            return f"Price touches lower {name}"
        elif operator == "touches_upper":
            return f"Price touches upper {name}"
        elif operator == "above":
            return f"{name} is above {value}"
        elif operator == "below":
            return f"{name} is below {value}"
        return f"{name} {operator} {value}"

    def _display_conditions(
        self, title: str, conditions: list[StrategyCondition], logic: str
    ) -> None:
        """Display conditions in a rich table."""
        table = Table(title=title, show_header=True, header_style="bold magenta")
        table.add_column("#", style="dim", width=4)
        table.add_column("Condition", style="bold")

        joiner = f" [bold cyan]{logic}[/bold cyan] "
        descriptions = []
        for i, cond in enumerate(conditions, 1):
            desc = self._describe_condition(cond.indicator, cond.operator, cond.value)
            table.add_row(str(i), desc)
            descriptions.append(desc)

        console.print(table)
        if len(conditions) > 1:
            console.print(f"  Trigger when: {joiner.join(descriptions)}")

    def _is_mtf_key(self, key: str) -> bool:
        """Check if an indicator key is an MTF-prefixed column (e.g. w_bx, mo_rsi)."""
        for prefix in MTF_PREFIXES.values():
            if key.startswith(f"{prefix}_"):
                return True
        return False

    def _collect_indicators(
        self,
        entry_conditions: list[StrategyCondition],
        exit_conditions: list[StrategyCondition],
    ) -> list[str]:
        """Derive the set of indicators needed from conditions."""
        indicators: set[str] = set()
        for cond in entry_conditions + exit_conditions:
            # Skip MTF-prefixed indicators — they're handled by the orchestrator
            if self._is_mtf_key(cond.indicator):
                continue
            deps = INDICATOR_DEPS.get(cond.indicator, [cond.indicator])
            indicators.update(deps)
        return sorted(indicators)

    def _collect_params(
        self,
        entry_conditions: list[StrategyCondition],
        exit_conditions: list[StrategyCondition],
    ) -> dict:
        """Derive indicator parameters (e.g. which EMA periods to compute)."""
        params: dict = {}
        ema_periods: set[int] = set()
        sma_periods: set[int] = set()

        for cond in entry_conditions + exit_conditions:
            if cond.indicator in ("ema_cross", "ema_compare"):
                parts = str(cond.value).split(",")
                if len(parts) == 2:
                    ema_periods.add(int(parts[0]))
                    ema_periods.add(int(parts[1]))
            elif cond.indicator in ("sma_cross", "sma_compare"):
                parts = str(cond.value).split(",")
                if len(parts) == 2:
                    sma_periods.add(int(parts[0]))
                    sma_periods.add(int(parts[1]))
            elif cond.indicator == "ema":
                ema_periods.add(int(cond.value))
            elif cond.indicator == "sma":
                sma_periods.add(int(cond.value))

        if ema_periods:
            params["ema_periods"] = sorted(ema_periods)
        if sma_periods:
            params["sma_periods"] = sorted(sma_periods)

        # Include MTF requirements — merge builder state + derive from conditions
        mtf_list = list(self._mtf_requirements) if hasattr(self, "_mtf_requirements") else []
        # Also detect MTF conditions directly from indicator keys (for reloaded configs)
        existing_keys = {(m["prefix"], m["column"]) for m in mtf_list}
        prefix_to_tf = {v: k for k, v in MTF_PREFIXES.items()}
        for cond in entry_conditions + exit_conditions:
            if self._is_mtf_key(cond.indicator):
                for pfx, tf_val in prefix_to_tf.items():
                    if cond.indicator.startswith(f"{pfx}_"):
                        col = cond.indicator[len(pfx) + 1:]
                        if (pfx, col) not in existing_keys:
                            # Determine the base indicator name from the column
                            ind_name = col.split("_")[0] if "_" in col else col
                            # Check if it's a known registered indicator
                            if ind_name in INDICATOR_DEPS:
                                base_ind = ind_name
                            else:
                                base_ind = "_custom"
                            mtf_list.append({
                                "timeframe": tf_val,
                                "indicator": base_ind,
                                "column": col,
                                "prefix": pfx,
                                "custom": base_ind == "_custom",
                            })
                            existing_keys.add((pfx, col))
                        break
        if mtf_list:
            params["mtf"] = mtf_list

        return params

    def build(self) -> tuple[StrategyDefinition, BacktestConfig]:
        """Interactive flow to build a strategy and backtest config."""
        self._mtf_requirements = []
        console.print(
            "\n[bold green]========================================[/bold green]"
        )
        console.print(
            "[bold green]   Interactive Strategy Builder[/bold green]"
        )
        console.print(
            "[bold green]========================================[/bold green]\n"
        )

        # Check for saved config
        saved = self._load_last_config()
        if saved:
            prev_strategy, prev_config = saved
            self._display_saved_config(prev_strategy, prev_config)
            console.print("\n  [bold]1.[/bold] Reuse as-is (run immediately)")
            console.print("  [bold]2.[/bold] Modify (change specific parts)")
            console.print("  [bold]3.[/bold] Start fresh (new strategy)")
            choice = Prompt.ask("\nWhat would you like to do?", choices=["1", "2", "3"], default="1")

            if choice == "1":
                # Reuse exactly — skip to confirmation
                return self._finalize(prev_strategy, prev_config)

            if choice == "2":
                strategy_def, config = self._modify_config(prev_strategy, prev_config)
                return self._finalize(strategy_def, config)

            # choice == "3" — fall through to full builder

        # 1. Strategy name
        name = Prompt.ask("[bold]Give your strategy a name[/bold]")
        description = Prompt.ask(
            "[bold]Brief description[/bold] (optional, press Enter to skip)",
            default="",
        )

        # 2. Entry conditions
        entry_conditions = self._ask_conditions("Entry")
        if len(entry_conditions) > 1:
            console.print("\n  You have multiple entry conditions.")
            console.print("  [bold]AND[/bold] = ALL conditions must be true")
            console.print("  [bold]OR[/bold]  = ANY condition can be true")
            entry_logic = Prompt.ask(
                "  Combine with",
                choices=["AND", "OR"],
                default="AND",
            )
        else:
            entry_logic = "AND"

        # 3. Exit conditions
        exit_conditions = self._ask_conditions("Exit")
        if len(exit_conditions) > 1:
            console.print("\n  You have multiple exit conditions.")
            console.print("  [bold]AND[/bold] = ALL conditions must be true")
            console.print("  [bold]OR[/bold]  = ANY condition can trigger exit")
            exit_logic = Prompt.ask(
                "  Combine with",
                choices=["AND", "OR"],
                default="OR",
            )
        else:
            exit_logic = "OR"

        # 4. Display understanding
        console.print(
            "\n[bold yellow]Here's what I understand your strategy to be:[/bold yellow]"
        )
        self._display_conditions("Entry Conditions (BUY when...)", entry_conditions, entry_logic)
        self._display_conditions("Exit Conditions (SELL when...)", exit_conditions, exit_logic)

        # 5. Confirm or edit
        if not Confirm.ask("\nDoes this look correct?", default=True):
            console.print("[yellow]Let's redo the conditions.[/yellow]")
            entry_conditions = self._ask_conditions("Entry")
            if len(entry_conditions) > 1:
                entry_logic = Prompt.ask(
                    "  Combine entry conditions with",
                    choices=["AND", "OR"],
                    default="AND",
                )
            exit_conditions = self._ask_conditions("Exit")
            if len(exit_conditions) > 1:
                exit_logic = Prompt.ask(
                    "  Combine exit conditions with",
                    choices=["AND", "OR"],
                    default="OR",
                )

        # Derive indicators and parameters
        indicators_needed = self._collect_indicators(entry_conditions, exit_conditions)
        parameters = self._collect_params(entry_conditions, exit_conditions)

        # Build StrategyDefinition
        strategy_def = StrategyDefinition(
            name=name,
            description=description,
            entry_conditions=entry_conditions,
            exit_conditions=exit_conditions,
            entry_logic=entry_logic,
            exit_logic=exit_logic,
            indicators_needed=indicators_needed,
            parameters=parameters,
        )

        # 6. Backtest configuration
        console.print(
            "\n[bold cyan]========================================[/bold cyan]"
        )
        console.print("[bold cyan]  Backtest Configuration[/bold cyan]")
        console.print(
            "[bold cyan]========================================[/bold cyan]"
        )

        symbols_raw = Prompt.ask(
            "\nSymbols to test (comma-separated)", default="AAPL"
        )
        symbols = [s.strip().upper() for s in symbols_raw.split(",")]

        # Timeframe with numbered menu
        timeframes = list(TimeFrame)
        tf_labels = {
            "1m": "1 Minute", "5m": "5 Minutes", "15m": "15 Minutes",
            "30m": "30 Minutes", "1h": "1 Hour", "4h": "4 Hours",
            "1d": "1 Day", "1wk": "1 Week", "1mo": "1 Month",
        }
        console.print("\n  Timeframes:")
        for i, tf in enumerate(timeframes, 1):
            label = tf_labels.get(tf.value, tf.value)
            default_marker = " [green](default)[/green]" if tf == TimeFrame.D1 else ""
            console.print(f"    [bold]{i}.[/bold] {label}{default_marker}")

        tf_choice = Prompt.ask("  Pick timeframe", default="7")
        try:
            tf_idx = int(tf_choice) - 1
            timeframe = timeframes[tf_idx] if 0 <= tf_idx < len(timeframes) else TimeFrame.D1
        except (ValueError, IndexError):
            timeframe = TimeFrame.D1

        start_str = Prompt.ask("\nStart date (YYYY-MM-DD)", default="2023-01-01")
        end_str = Prompt.ask("End date (YYYY-MM-DD)", default="2024-01-01")
        start_date = datetime.strptime(start_str, "%Y-%m-%d")
        end_date = datetime.strptime(end_str, "%Y-%m-%d")

        initial_capital = FloatPrompt.ask(
            "\nInitial capital ($)", default=10000.0
        )
        position_size_pct = FloatPrompt.ask(
            "Position size (% of capital per trade)", default=100.0
        )

        stop_loss_pct: float | None = None
        if Confirm.ask("\nSet a stop-loss?", default=False):
            stop_loss_pct = FloatPrompt.ask("  Stop-loss (%)", default=5.0)

        take_profit_pct: float | None = None
        if Confirm.ask("Set a take-profit?", default=False):
            take_profit_pct = FloatPrompt.ask("  Take-profit (%)", default=10.0)

        config = BacktestConfig(
            symbols=symbols,
            timeframe=timeframe,
            start_date=start_date,
            end_date=end_date,
            initial_capital=initial_capital,
            position_size_pct=position_size_pct,
            stop_loss_pct=stop_loss_pct,
            take_profit_pct=take_profit_pct,
            strategy=strategy_def,
        )

        return self._finalize(strategy_def, config)

    def _finalize(self, strategy_def: StrategyDefinition, config: BacktestConfig) -> tuple[StrategyDefinition, BacktestConfig]:
        """Show final summary, confirm, save config, and return."""
        tf_labels = {
            "1m": "1 Minute", "5m": "5 Minutes", "15m": "15 Minutes",
            "30m": "30 Minutes", "1h": "1 Hour", "4h": "4 Hours",
            "1d": "1 Day", "1wk": "1 Week", "1mo": "1 Month",
        }

        console.print(
            "\n[bold green]========================================[/bold green]"
        )
        console.print("[bold green]   Final Configuration[/bold green]")
        console.print(
            "[bold green]========================================[/bold green]"
        )

        summary = Table(
            title="Backtest Summary",
            show_header=True,
            header_style="bold blue",
        )
        summary.add_column("Setting", style="bold")
        summary.add_column("Value")

        summary.add_row("Strategy", strategy_def.name)
        summary.add_row("Symbols", ", ".join(config.symbols))
        summary.add_row("Timeframe", tf_labels.get(config.timeframe.value, config.timeframe.value))
        summary.add_row("Period", f"{config.start_date.strftime('%Y-%m-%d')} to {config.end_date.strftime('%Y-%m-%d')}")
        summary.add_row("Capital", f"${config.initial_capital:,.2f}")
        summary.add_row("Position Size", f"{config.position_size_pct}%")
        summary.add_row("Stop-Loss", f"{config.stop_loss_pct}%" if config.stop_loss_pct else "None")
        summary.add_row("Take-Profit", f"{config.take_profit_pct}%" if config.take_profit_pct else "None")
        summary.add_row("Indicators", ", ".join(strategy_def.indicators_needed) or "None")

        console.print(summary)

        self._display_conditions("Entry (BUY when...)", strategy_def.entry_conditions, strategy_def.entry_logic)
        self._display_conditions("Exit (SELL when...)", strategy_def.exit_conditions, strategy_def.exit_logic)

        if not Confirm.ask(
            "\n[bold]Proceed with this configuration?[/bold]", default=True
        ):
            console.print("[red]Aborted by user.[/red]")
            raise SystemExit(1)

        # Save for next time
        self._save_last_config(strategy_def, config)

        console.print("[bold green]Configuration confirmed![/bold green]\n")
        return strategy_def, config
