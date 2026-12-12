"""Backtester — A Python backtesting framework for trading strategies."""

from pathlib import Path
from dotenv import load_dotenv

# Load .env from project root (git-ignored, contains API keys)
load_dotenv(Path(__file__).resolve().parents[2] / ".env")

__version__ = "0.1.0"
