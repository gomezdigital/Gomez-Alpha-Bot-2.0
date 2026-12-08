"""Validate a downloaded EUR/USD M15 CSV and run fixed walk-forward research."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

# Allow running directly from the v2 directory without installing the package.
V2_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(V2_ROOT / "backend"))

from gomez_alpha.historical_csv import import_m15_csv, assess_historical_quality
from gomez_alpha.walk_forward import evaluate_walk_forward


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
    batch = import_m15_csv(content, source=source, collected_at_utc=datetime.now(timezone.utc))
    quality = assess_historical_quality(batch)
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
    (args.output_dir / "dataset-metadata.json").write_text(
        json.dumps(metadata, indent=2), encoding="utf-8"
    )
    (args.output_dir / "quality-report.json").write_text(
        json.dumps(quality, indent=2), encoding="utf-8"
    )

    minimum_for_two_default_folds = args.initial_train_candles + 2 * args.test_window_candles
    if len(batch.candles) < minimum_for_two_default_folds:
        report = {
            "status": "INSUFFICIENT_HISTORY_FOR_WALK_FORWARD",
            "required_minimum_candles": minimum_for_two_default_folds,
            "actual_candles": len(batch.candles),
            "quality_report": "quality-report.json",
            "note": "No test windows or performance claims were generated.",
        }
    else:
        report = evaluate_walk_forward(
            batch,
            initial_train_candles=args.initial_train_candles,
            test_window_candles=args.test_window_candles,
            minimum_test_trades_per_fold=args.minimum_test_trades_per_fold,
        )
        report["status"] = "HISTORICAL_RESEARCH_COMPLETED"
        report["dataset"] = metadata
        report["quality_report"] = "quality-report.json"
        report["interpretation_warning"] = (
            "Source-specific historical research only. Do not infer future profitability. "
            "Bid-only data and provisional spread/slippage assumptions limit execution realism."
        )
    (args.output_dir / "walk-forward-report.json").write_text(
        json.dumps(report, indent=2), encoding="utf-8"
    )
    print(json.dumps({
        "status": report["status"],
        "candle_count": len(batch.candles),
        "quality_status": quality["status"],
        "potential_gap_count": quality["potential_gap_count"],
        "walk_forward_folds": report.get("fold_count", 0),
        "report_directory": str(args.output_dir),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
