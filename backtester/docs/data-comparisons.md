# Intraday Data Provider Comparison

yfinance only provides ~60 days of 1H data. This document compares alternatives for 5-10 years of historical intraday bars.

## Summary

| Provider | 1H Stock Depth | 1H Crypto Depth | Free Intraday? | Free Rate Limit | Data Quality |
|----------|---------------|-----------------|-----------------|-----------------|-------------|
| **Alpaca** | ~10 years (since ~2016) | ~7 years | Yes (IEX only) | 200/min | Good (IEX) |
| **Polygon** | ~10 years | Years | No (EOD only on free) | 5/min | Excellent (SIP) |
| **Twelve Data** | ~3 years | Multiple years | Yes | 800/day | Good |
| **Alpha Vantage** | 2 years | N/A | Yes | 25/day | Fair |
| **EODHD** | Since Oct 2020 | Since Oct 2020 | No | N/A | Good |
| **Databento** | Years | Years | $125 credit | Usage-based | Excellent |
| **FirstRate Data** | 20+ years | N/A | No (one-time $300-400) | N/A | Excellent |

## Recommendation: Alpaca Markets API

Alpaca is the best free option for backtesting intraday data.

- ~10 years of historical bars (1-min through daily), completely free
- No funding required — paper trading account is sufficient
- 200 calls/minute is generous enough for bulk downloading
- Python SDK (`alpaca-py`) makes integration straightforward
- Crypto data doesn't even need API keys
- Price correlation with SIP consolidated data: **0.999618** (near-perfect)
- Volume can differ ~2.7% since it's single-exchange (IEX)

**Trade-off**: Free tier uses IEX exchange data (~2.5% of market volume). OHLC prices come from one exchange, not the consolidated tape. This is more than accurate enough for strategy backtesting.

**Paid plan** ($99/mo "Algo Trader Plus"): SIP data (all exchanges), 10,000 calls/min.

---

## Detailed Breakdown

### 1. Alpaca Markets API

- **Stocks**: ~10 years of 1H bars
- **Crypto**: ~7 years, no API key required
- **Free tier**: 200 API calls/min, no funding required (paper account)
- **API**: REST + WebSocket, Python SDK (`alpaca-py`)
- **Quality**: IEX-sourced on free tier (single exchange). 0.999618 price correlation with Polygon SIP data
- **Gotchas**:
  - IEX data reflects one exchange, not national best bid/offer
  - Most recent 15 minutes excluded (irrelevant for backtesting)
  - Some reports of occasional gaps in free-tier history

### 2. Polygon.io

- **Stocks**: 10+ years of intraday on paid plans
- **Free tier**: 5 calls/min, 2 years history, **EOD only** (no intraday)
- **Paid**: Stocks Developer $79/mo for intraday + 10 years
- **API**: REST + WebSocket, Python client available
- **Quality**: Excellent — SIP consolidated data
- **Gotchas**:
  - Free plan useless for intraday backtesting
  - Rebranded/merged with Massive — docs in flux
  - Crypto/forex may need separate subscriptions

### 3. Twelve Data

- **Stocks**: Intraday from ~Dec 2022 (~3 years)
- **Crypto/Forex**: Multiple years (deeper than stocks)
- **Free tier**: 800 calls/day, 8 credits/min, 3 markets
- **API**: REST + WebSocket, Python SDK
- **Quality**: Good, sourced from major exchanges. 50+ server-side indicators
- **Gotchas**:
  - 800 calls/day restrictive for bulk downloads
  - Only ~3 years of stock intraday — not enough for 5-10 year backtests
  - Credit system is confusing (credits != calls)

### 4. Alpha Vantage

- **Stocks**: 2 years trailing intraday
- **Free tier**: 25 calls/day (essentially unusable for bulk downloads)
- **Paid**: $49.99-$249.99/mo (75-1200 requests/min)
- **API**: REST, returns JSON or CSV
- **Quality**: Acceptable but not institutional-grade, occasional missing bars
- **Gotchas**:
  - 25 calls/day = downloading 2 years of 1H data for one ticker takes days
  - Month-by-month querying is tedious
  - Only 2 years depth — insufficient

### 5. Other Options

**EODHD**: 1H bars from Oct 2020 (~5.5 years). Paid only for intraday ($19.99+/mo). Each intraday request costs 5 API calls.

**Databento**: Institutional-grade, nanosecond precision. $125 free credit for new users (usage-based). Good for one-time bulk downloads.

**FirstRate Data**: 15-20 years of intraday CSVs (1-min to 1H). Not an API — bulk download. One-time purchase $299-$400. Best for offline backtesting.

**Finnhub**: Free tier with limited intraday depth. Better for real-time than historical.

**MarketStack**: 100 requests/month on free plan (very limited). Intraday on paid only.

---

## Implementation Plan

1. Create free Alpaca paper trading account at alpaca.markets
2. Get API key + secret
3. Add `AlpacaDataSource` alongside existing `YahooDataSource`
4. Auto-select: Alpaca for intraday (1H and below), yfinance for daily+
5. Cache Alpaca data in same Parquet cache system

## References

- [Alpaca Market Data API](https://docs.alpaca.markets/docs/about-market-data-api)
- [Alpaca Historical Stock Data](https://docs.alpaca.markets/docs/historical-stock-data-1)
- [Polygon.io Pricing](https://polygon.io/pricing)
- [Twelve Data Pricing](https://twelvedata.com/pricing)
- [Alpha Vantage Documentation](https://www.alphavantage.co/documentation/)
- [EODHD Intraday API](https://eodhd.com/financial-apis/intraday-historical-data-api)
- [Databento Stocks](https://databento.com/stocks)
- [FirstRate Data](https://firstratedata.com/)
