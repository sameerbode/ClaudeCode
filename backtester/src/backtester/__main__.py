"""Allow running the backtester as a module: python -m backtester."""

from backtester.cli.app import app

if __name__ == "__main__":
    app()
