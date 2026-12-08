-- Milestone 25: provider-isolated historical candles.
-- Non-destructive: the existing market_data.candles table is intentionally untouched.
create table if not exists market_data.historical_candles (
    instrument text not null check (instrument = 'EUR/USD'),
    timeframe text not null check (timeframe in ('M15', 'H1', 'H4')),
    candle_time timestamptz not null,
    open numeric not null check (open > 0),
    high numeric not null check (high > 0),
    low numeric not null check (low > 0),
    close numeric not null check (close > 0),
    volume numeric check (volume is null or volume >= 0),
    provider text not null check (provider in ('dukascopy')),
    collected_at timestamptz not null default now(),
    is_closed boolean not null default true check (is_closed = true),
    primary key (instrument, timeframe, candle_time, provider),
    check (high >= greatest(open, low, close)),
    check (low <= least(open, high, close))
);
create index if not exists historical_candles_provider_window_idx
    on market_data.historical_candles (instrument, provider, timeframe, candle_time desc);
alter table market_data.historical_candles enable row level security;
-- service_role needs schema visibility plus table-specific privileges; anon/authenticated remain blocked.
grant usage on schema market_data to service_role;
revoke all on market_data.historical_candles from anon, authenticated;
grant select, insert on market_data.historical_candles to service_role;
