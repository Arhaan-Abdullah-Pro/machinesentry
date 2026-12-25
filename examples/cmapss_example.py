"""Worked example: NASA C-MAPSS turbofan degradation (FD001).

Download the C-MAPSS dataset from NASA's Prognostics Center of Excellence
(https://www.nasa.gov/intelligent-systems-division/discovery-and-systems-health/pcoe/pcoe-data-set-repository/)
and place train_FD001.txt next to this script, then:

    python examples/cmapss_example.py train_FD001.txt

Each engine is an asset; operating cycles are the time axis. MachineSentry
should rank engines closest to failure (fewest remaining cycles) as highest
risk, driven by the sensors that drift most over an engine's life.
"""

import sys

import pandas as pd

from machinesentry import data_quality, score_assets

COLUMNS = (
    ["engine", "cycle", "op_setting_1", "op_setting_2", "op_setting_3"]
    + [f"sensor_{i}" for i in range(1, 22)]
)


def load(path: str) -> pd.DataFrame:
    df = pd.read_csv(path, sep=r"\s+", header=None, names=COLUMNS, engine="python")
    df["asset_id"] = "engine-" + df["engine"].astype(str)
    df["timestamp"] = pd.to_datetime("2026-01-01") + pd.to_timedelta(df["cycle"], unit="h")
    return df


def main() -> int:
    path = sys.argv[1] if len(sys.argv) > 1 else "train_FD001.txt"
    df = load(path)
    sensors = [c for c in df.columns if c.startswith("sensor_")]
    # Drop sensors that never vary in FD001 (known constant channels).
    sensors = [s for s in sensors if df[s].nunique() > 1]
    assets = score_assets(df, sensors, asset_col="asset_id")
    for a in assets[:10]:
        print(f"{a.asset}: risk {a.risk:.0f}/100 ({a.status}) — {a.top_reason}")
    print(f"... {len(assets)} engines scored")
    for issue in data_quality(df, "timestamp", sensors, asset_col="asset_id"):
        print(f"data-quality: {issue.kind} x{issue.count} — {issue.detail}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
