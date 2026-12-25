"""Command-line interface: `machinesentry check sensors.csv --report report.html`."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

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
    args = parser.parse_args(argv)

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
        print(f"Report written to {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
