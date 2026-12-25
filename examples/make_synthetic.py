"""Generate a synthetic two-pump dataset: one healthy, one degrading.

Usage: python examples/make_synthetic.py [output.csv]
"""

import sys

import numpy as np
import pandas as pd

rng = np.random.default_rng(42)
hours = 24 * 60  # 60 days, hourly
time = pd.date_range("2026-01-01", periods=hours, freq="h")
frames = []
for asset, degrading in [("pump-1", False), ("pump-2", True)]:
    t = np.arange(hours)
    drift = np.clip((t - hours * 0.55) / (hours * 0.45), 0, 1) if degrading else 0
    frames.append(
        pd.DataFrame(
            {
                "timestamp": time,
                "asset_id": asset,
                "vibration_mm_s": 2.1 + 2.6 * drift + rng.normal(0, 0.15, hours),
                "bearing_temp_c": 58 + 14 * drift + rng.normal(0, 1.2, hours),
                "motor_current_a": 11.5 + 1.8 * drift + rng.normal(0, 0.3, hours),
                "pressure_bar": 6.2 - 0.7 * drift + rng.normal(0, 0.08, hours),
            }
        )
    )
out = sys.argv[1] if len(sys.argv) > 1 else "sensors.csv"
pd.concat(frames).to_csv(out, index=False)
print(f"Wrote {out}")
