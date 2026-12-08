import postgres from "npm:postgres@3.4.7";

const allowed = new Set(["M15", "H1", "H4"]);
const json = (status: number, body: Record<string, unknown>) =>
  new Response(JSON.stringify(body), {
    status,
    headers: { "content-type": "application/json; charset=utf-8", "cache-control": "no-store" },
  });

function safeEqual(a: string, b: string): boolean {
  if (a.length !== b.length) return false;
  let diff = 0;
  for (let i = 0; i < a.length; i++) diff |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return diff === 0;
}

Deno.serve(async (req: Request) => {
  if (req.method !== "GET") return json(405, { error: "method_not_allowed" });
  const expected = Deno.env.get("GOMEZ_INGEST_TOKEN") ?? "";
  const supplied = req.headers.get("x-gomez-history-token") ?? "";
  if (!expected) return json(503, { error: "history_not_configured" });
  if (!safeEqual(supplied, expected)) return json(401, { error: "unauthorized" });

  const url = new URL(req.url);
  const timeframe = (url.searchParams.get("timeframe") ?? "M15").toUpperCase();
  const rawLimit = url.searchParams.get("limit") ?? "100";
  const before = url.searchParams.get("before");
  const provider = (url.searchParams.get("provider") ?? "twelve_data").toLowerCase();
  if (!new Set(["twelve_data", "dukascopy"]).has(provider)) return json(400, { error: "unsupported_provider" });
  if (!allowed.has(timeframe)) return json(400, { error: "unsupported_timeframe" });
  const limit = Number(rawLimit);
  if (!Number.isInteger(limit) || limit < 1 || limit > 500) {
    return json(400, { error: "limit_out_of_range", maximum: 500 });
  }
  let beforeDate: Date | null = null;
  if (before !== null) {
    beforeDate = new Date(before);
    if (!Number.isFinite(beforeDate.getTime())) return json(400, { error: "invalid_before_timestamp" });
  }

  const dbUrl = Deno.env.get("SUPABASE_DB_URL");
  if (!dbUrl) return json(503, { error: "history_storage_not_configured" });
  const sql = postgres(dbUrl, { max: 1, idle_timeout: 10, connect_timeout: 10, ssl: "require", prepare: false });
  try {
    const rows = provider === "dukascopy"
      ? (beforeDate
          ? await sql`
              select candle_time, open, high, low, close, provider, is_closed
              from market_data.historical_candles
              where instrument = 'EUR/USD' and timeframe = ${timeframe}
                and provider = 'dukascopy'
                and candle_time < ${beforeDate.toISOString()}::timestamptz
              order by candle_time desc limit ${limit}
            `
          : await sql`
              select candle_time, open, high, low, close, provider, is_closed
              from market_data.historical_candles
              where instrument = 'EUR/USD' and timeframe = ${timeframe}
                and provider = 'dukascopy'
              order by candle_time desc limit ${limit}
            `)
      : (beforeDate
          ? await sql`
              select candle_time, open, high, low, close, provider, is_closed
              from market_data.candles
              where instrument = 'EUR/USD' and timeframe = ${timeframe}
                and candle_time < ${beforeDate.toISOString()}::timestamptz
              order by candle_time desc limit ${limit}
            `
          : await sql`
              select candle_time, open, high, low, close, provider, is_closed
              from market_data.candles
              where instrument = 'EUR/USD' and timeframe = ${timeframe}
              order by candle_time desc limit ${limit}
            `);
    const ordered = [...rows].reverse().map((row) => ({
      timestamp_utc: new Date(row.candle_time).toISOString(),
      open: Number(row.open), high: Number(row.high), low: Number(row.low), close: Number(row.close),
      provider: row.provider, is_closed: row.is_closed === true,
    }));
    return json(200, {
      status: "ok", instrument: "EURUSD", timeframe, provider, count: ordered.length,
      has_more: ordered.length === limit,
      oldest_timestamp_utc: ordered[0]?.timestamp_utc ?? null,
      newest_timestamp_utc: ordered.at(-1)?.timestamp_utc ?? null,
      candles: ordered,
    });
  } catch {
    return json(503, { error: "history_unavailable" });
  } finally {
    await sql.end({ timeout: 5 });
  }
});
