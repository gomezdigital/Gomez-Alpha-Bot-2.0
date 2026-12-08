import postgres from "npm:postgres@3.4.7";

const allowedTimeframes = new Set(["M15", "H1", "H4"]);
const intervals: Record<string, number> = { M15: 15, H1: 60, H4: 240 };
const json = (status: number, body: Record<string, unknown>) =>
  new Response(JSON.stringify(body), { status, headers: {
    "content-type": "application/json; charset=utf-8", "cache-control": "no-store",
  } });

function safeEqual(a: string, b: string): boolean {
  if (a.length !== b.length) return false;
  let diff = 0;
  for (let i = 0; i < a.length; i++) diff |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return diff === 0;
}

Deno.serve(async (req: Request) => {
  if (req.method !== "POST") return json(405, { error: "method_not_allowed" });
  const expected = Deno.env.get("GOMEZ_INGEST_TOKEN") ?? "";
  const supplied = req.headers.get("x-gomez-ingest-token") ?? "";
  if (!expected) return json(503, { error: "ingestion_not_configured" });
  if (!safeEqual(supplied, expected)) return json(401, { error: "unauthorized" });

  let body: any;
  try { body = await req.json(); } catch { return json(400, { error: "invalid_json" }); }
  if (!body || body.instrument !== "EURUSD" || body.source !== "Dukascopy" ||
      !allowedTimeframes.has(body.timeframe) || !Array.isArray(body.candles) ||
      body.candles.length < 1 || body.candles.length > 100) {
    return json(400, { error: "invalid_batch" });
  }

  const interval = intervals[body.timeframe] * 60_000;
  const rows: { candleTime: string; open: number; high: number; low: number; close: number }[] = [];
  let previous = 0;
  for (const c of body.candles) {
    const timestamp = Date.parse(c?.timestamp_utc);
    const prices = [c?.open, c?.high, c?.low, c?.close].map(Number);
    const aligned = Number.isFinite(timestamp) && timestamp % interval === 0 &&
      (body.timeframe !== "H4" || new Date(timestamp).getUTCHours() % 4 === 0);
    if (!aligned || timestamp > Date.now() || c?.is_closed !== true ||
        prices.some((p) => !Number.isFinite(p) || p <= 0) ||
        prices[1] < Math.max(prices[0], prices[2], prices[3]) ||
        prices[2] > Math.min(prices[0], prices[1], prices[3]) || timestamp <= previous) {
      return json(400, { error: "invalid_candle" });
    }
    previous = timestamp;
    rows.push({ candleTime: new Date(timestamp).toISOString(),
      open: prices[0], high: prices[1], low: prices[2], close: prices[3] });
  }

  const dbUrl = Deno.env.get("SUPABASE_DB_URL");
  if (!dbUrl) return json(503, { error: "storage_not_configured" });
  const sql = postgres(dbUrl, { max: 1, idle_timeout: 10, connect_timeout: 10, ssl: "require" });
  try {
    const result = await sql.begin(async (tx) => {
      let inserted = 0;
      for (const row of rows) {
        const saved = await tx`
          insert into market_data.historical_candles
            (instrument, timeframe, candle_time, open, high, low, close, provider, is_closed)
          values ('EUR/USD', ${body.timeframe}, ${row.candleTime}::timestamptz,
            ${row.open}, ${row.high}, ${row.low}, ${row.close}, 'dukascopy', true)
          on conflict (instrument, timeframe, candle_time, provider) do nothing
          returning candle_time
        `;
        inserted += saved.length;
      }
      return inserted;
    });
    return json(200, { status: "stored", instrument: "EURUSD", timeframe: body.timeframe,
      provider: "dukascopy", received_count: rows.length, inserted_count: result,
      duplicate_count: rows.length - result });
  } catch {
    return json(503, { error: "storage_unavailable" });
  } finally {
    await sql.end({ timeout: 5 });
  }
});
