"""Run the connected EURUSD M15 historical research engine chain."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

# Allow running directly from the v2 directory without installing the package.
V2_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(V2_ROOT / "backend"))

from gomez_alpha.historical_csv import import_m15_csv
from gomez_alpha.research_pipeline import run_research_pipeline


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--initial-train-candles", type=int, default=500)
    parser.add_argument("--test-window-candles", type=int, default=100)
    parser.add_argument("--minimum-test-trades-per-fold", type=int, default=10)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if not args.csv.is_file():
        raise SystemExit(f"CSV file not found: {args.csv}")
    raw = args.csv.read_bytes()
    try:
        content = raw.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise SystemExit("CSV must be UTF-8 encoded") from exc

    source = "Dukascopy historical feed via dukascopy-node; bid OHLC; EURUSD M15"
    batch = import_m15_csv(
        content, source=source, collected_at_utc=datetime.now(timezone.utc)
    )
    args.output_dir.mkdir(parents=True, exist_ok=True)

    metadata = {
        "provider": "Dukascopy public historical feed",
        "downloader": "dukascopy-node",
        "instrument": "EURUSD",
        "timeframe": "M15",
        "price_side": "bid",
        "source_file": args.csv.name,
        "source_file_sha256": hashlib.sha256(raw).hexdigest(),
        "source_file_bytes": len(raw),
        "candle_count": len(batch.candles),
        "first_timestamp_utc": batch.candles[0].timestamp_utc.isoformat(),
        "last_timestamp_utc": batch.candles[-1].timestamp_utc.isoformat(),
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "source_limitations": [
            "Bid-only OHLC is not executable ask/bid spread data.",
            "Dukascopy feed is not a broker-specific execution history.",
            "Historical performance does not establish future profitability.",
        ],
    }

    report = run_research_pipeline(
        batch,
        initial_train_candles=args.initial_train_candles,
        test_window_candles=args.test_window_candles,
        minimum_test_trades_per_fold=args.minimum_test_trades_per_fold,
    )
    report["dataset_metadata"] = metadata
    detailed_walk_forward = report.pop("walk_forward_detail", None)

    (args.output_dir / "dataset-metadata.json").write_text(
        json.dumps(metadata, indent=2), encoding="utf-8"
    )
    (args.output_dir / "quality-report.json").write_text(
        json.dumps(report["data_quality"], indent=2), encoding="utf-8"
    )
    if detailed_walk_forward is not None:
        detailed_walk_forward["status"] = "HISTORICAL_RESEARCH_COMPLETED"
        detailed_walk_forward["dataset"] = metadata
        detailed_walk_forward["interpretation_warning"] = (
            "Source-specific historical research only. Do not infer future profitability. "
            "Bid-only data and provisional spread/slippage assumptions limit execution realism."
        )
    else:
        detailed_walk_forward = {
            "status": "INSUFFICIENT_HISTORY_FOR_WALK_FORWARD",
            "actual_candles": len(batch.candles),
            "note": "No walk-forward folds or performance claims were generated.",
        }
    (args.output_dir / "walk-forward-report.json").write_text(
        json.dumps(detailed_walk_forward, indent=2), encoding="utf-8"
    )
    (args.output_dir / "integrated-intelligence-report.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )

    print(json.dumps({
        "status": report["status"],
        "candle_count": len(batch.candles),
        "quality_status": report["data_quality"]["status"],
        "potential_gap_count": report["data_quality"]["potential_gap_count"],
        "backtest_trade_count": report["baseline_backtest"]["metrics"]["trade_count"],
        "chronological_validation": report["chronological_validation"]["status"],
        "walk_forward_status": report["walk_forward"]["status"],
        "walk_forward_folds": report["walk_forward"].get("fold_count", 0),
        "report_directory": str(args.output_dir),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
