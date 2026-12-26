"""Command-line interface: `machinesentry check sensors.csv --report report.html`."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

try:
    import tomllib
except ModuleNotFoundError:  # Python 3.10
    import tomli as tomllib

from .core import data_quality, infer_sensor_cols, score_assets
from .report import html_report, markdown_report


def _load(path: str) -> pd.DataFrame:
    if path.endswith(".parquet"):
        return pd.read_parquet(path)
    return pd.read_csv(path)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="machinesentry")
    sub = parser.add_subparsers(dest="command", required=True)
    check = sub.add_parser("check", help="Score asset health from a sensor CSV/Parquet file")
    check.add_argument("file")
    check.add_argument("--time-col", default="timestamp")
    check.add_argument("--asset-col", default=None)
    check.add_argument("--sensors", default=None, help="Comma-separated sensor columns")
    check.add_argument("--report", default=None, help="Write an HTML (.html) or Markdown (.md) report")
    check.add_argument("--json", action="store_true", help="Print results as JSON")
    check.add_argument("--config", default=None, help="TOML config: time_col, asset_col, sensors")
    args = parser.parse_args(argv)

    if args.config:
        cfg = tomllib.loads(Path(args.config).read_text(encoding="utf-8"))
        args.time_col = cfg.get("time_col", args.time_col)
        args.asset_col = cfg.get("asset_col", args.asset_col)
        if cfg.get("sensors") and not args.sensors:
            args.sensors = ",".join(cfg["sensors"])
    df = _load(args.file)
    sensors = (
        [s.strip() for s in args.sensors.split(",") if s.strip()]
        if args.sensors
        else infer_sensor_cols(df, args.time_col, args.asset_col)
    )
    if not sensors:
        print("No numeric sensor columns found. Use --sensors to name them.", file=sys.stderr)
        return 2

    assets = score_assets(df, sensors, asset_col=args.asset_col)
    issues = data_quality(df, args.time_col, sensors, asset_col=args.asset_col)

    if args.json:
        print(json.dumps({
            "assets": [{
                "asset": a.asset, "risk": a.risk, "status": a.status,
                "top_reason": a.top_reason, "rows": a.rows,
                "findings": [{
                    "sensor": f.sensor, "drift_z": round(f.drift_z, 3),
                    "direction": f.direction, "contribution": round(f.contribution, 3),
                } for f in a.findings],
            } for a in assets],
            "data_quality": [
                {"kind": i.kind, "detail": i.detail, "count": i.count} for i in issues
            ],
        }, indent=2))
    else:
        for a in assets:
            print(f"{a.asset}: risk {a.risk:.0f}/100 ({a.status}) — {a.top_reason}")
        for i in issues:
            print(f"data-quality: {i.kind} x{i.count} — {i.detail}")

    if args.report:
        out = Path(args.report)
        text = (
            html_report(assets, issues, args.file)
            if out.suffix.lower() in {".html", ".htm"}
            else markdown_report(assets, issues, args.file)
        )
        out.write_text(text, encoding="utf-8")
        if not args.json:
            print(f"Report written to {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
