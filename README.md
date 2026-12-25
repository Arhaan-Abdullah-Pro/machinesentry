# MachineSentry

[![CI](https://github.com/Arhaan-Abdullah-Pro/machinesentry/actions/workflows/ci.yml/badge.svg)](https://github.com/Arhaan-Abdullah-Pro/machinesentry/actions/workflows/ci.yml)
[![Licence: MIT](https://img.shields.io/badge/licence-MIT-green.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](pyproject.toml)

**From sensor CSV to a maintenance decision in two minutes.**

MachineSentry turns raw equipment telemetry into a ranked list of assets to
inspect, with plain-language reasons a maintenance manager can act on. It is
built for teams who have sensor data but no data-science department.

```bash
pip install machinesentry
machinesentry check sensors.csv --asset-col asset_id --report report.html
```

```
pump-2: risk 98/100 (inspect) — vibration_mm_s is rising (14.0 robust standard deviations from its healthy baseline).
pump-1: risk 2/100 (healthy) — bearing_temp_c is stable (0.1 robust standard deviations from its healthy baseline).
```

## Why not just an anomaly detector?

Libraries like PyOD, ADTK, and River compete on detectors. MachineSentry owns
the workflow around the score:

1. **Ingest** messy CSV/Parquet telemetry exports.
2. **Validate** data quality first — missing readings, flatlined sensors,
   duplicate timestamps, and sampling gaps that silently ruin models.
3. **Score** per-asset health (0–100 risk) from baseline drift.
4. **Explain** every alert: which sensors moved, which direction, by how much.
5. **Report** as a single HTML or Markdown file you can send to a manager.
6. **Learn** from confirmed/false alerts (roadmap) so thresholds improve.

## How scoring works

Each sensor is compared against its own behaviour during an initial healthy
baseline period (first 20% of rows by default) using robust statistics
(median/MAD). Recent behaviour that drifts many robust standard deviations
from baseline raises the asset's risk. No labels, no training, no black box —
and every number in the report can be traced to a sensor.

Risk is **baseline drift, not a failure probability**. Treat a high score as
"inspect this first", then record what you found.

## Library use

```python
import pandas as pd
from machinesentry import score_assets, data_quality

df = pd.read_csv("sensors.csv", parse_dates=["timestamp"])
sensors = ["vibration_mm_s", "bearing_temp_c", "motor_current_a"]
for asset in score_assets(df, sensors, asset_col="asset_id"):
    print(asset.asset, asset.risk, asset.status, asset.top_reason)
print(data_quality(df, "timestamp", sensors))
```

## Try the synthetic example

```bash
python examples/make_synthetic.py sensors.csv
machinesentry check sensors.csv --asset-col asset_id --report report.html
```

One pump is healthy; the other degrades over 60 days. MachineSentry should
rank the degrading pump first with vibration/temperature as top reasons.

## Worked example: NASA C-MAPSS turbofan

`examples/cmapss_example.py` scores every engine in the C-MAPSS FD001
turbofan degradation dataset and ranks the engines closest to failure first.
See the script header for the download link and usage.

## Roadmap

- Remaining-useful-life estimation with an evaluation harness
- Alert feedback loop (confirmed/false) and threshold tuning
- Config files, fleet scheduling examples, MQTT ingestion
- Plugin detectors (bring your own model)

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Issues and worked examples from real
maintenance workflows are especially welcome — please never paste proprietary
plant data.

## Licence

MIT — see [LICENSE](LICENSE).
