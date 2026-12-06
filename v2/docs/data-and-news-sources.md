# Data and News Source Plan

## Market prices

Preferred first integration to investigate: the user's MetaTrader 5 terminal and broker feed, because the initial strategy is intended for MT5 and execution (if ever approved) must use broker-specific bid/ask and symbol specifications.

Before accepting a feed, validate:
- EURUSD symbol mapping and suffix/prefix.
- Bid/ask and spread.
- UTC conversion and broker-server timezone.
- Tick/candle timestamps.
- OHLC consistency.
- Missing/duplicate bars.
- Historical depth and data quality.
- Rate limits and permitted use.

Do not use an unrelated chart's mid-price as the execution price.

## Economic calendar and primary releases

Priority sources:
- MT5 economic calendar: https://www.mql5.com/en/docs/calendar
- Federal Reserve: https://www.federalreserve.gov/
- European Central Bank: https://www.ecb.europa.eu/
- US Bureau of Labor Statistics: https://www.bls.gov/
- US Bureau of Economic Analysis: https://www.bea.gov/
- Eurostat: https://ec.europa.eu/eurostat

Forex Factory calendar may be used as a human research reference: https://www.forexfactory.com/calendar/
Do not assume a public API exists or scrape it without checking terms and permission.

## News ingestion rules

- Store source URL, publisher, published_at_utc, collected_at_utc and event time.
- Keep original headline/body where licence permits; otherwise store permitted metadata and a short derived summary.
- Deduplicate syndicated stories.
- Separate facts, forecasts, opinions and rumours.
- Map each event to EUR, USD or both.
- Record forecast, previous and actual values separately.
- Preserve the information-availability timestamp to prevent look-ahead bias.
- Flag source outages as unavailable, never as no news.
- High-impact event risk rules must be deterministic and tested.

## Cost and licence policy

Use official/free sources first, but free to view does not necessarily mean free for automated collection, redistribution or commercial use. Check rate limits, terms and data licensing before implementation. No paid subscription is required for the foundation milestone.
