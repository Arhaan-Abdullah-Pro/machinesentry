import unittest

import numpy as np
import pandas as pd

from machinesentry import data_quality, score_assets
from machinesentry.report import html_report, markdown_report


def make_frame(degrading: bool, n: int = 500, seed: int = 0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    drift = np.linspace(0, 3, n) if degrading else np.zeros(n)
    return pd.DataFrame(
        {
            "timestamp": pd.date_range("2026-01-01", periods=n, freq="h"),
            "asset_id": "pump-x",
            "vibration": 2.0 + drift + rng.normal(0, 0.1, n),
            "temp": 60 + 4 * drift + rng.normal(0, 1.0, n),
        }
    )


class TestScoring(unittest.TestCase):
    def test_degrading_asset_scores_high(self):
        [asset] = score_assets(make_frame(True), ["vibration", "temp"], asset_col="asset_id")
        self.assertGreater(asset.risk, 70)
        self.assertEqual(asset.status, "inspect")
        self.assertIn("rising", asset.top_reason)

    def test_healthy_asset_scores_low(self):
        [asset] = score_assets(make_frame(False), ["vibration", "temp"], asset_col="asset_id")
        self.assertLess(asset.risk, 40)
        self.assertEqual(asset.status, "healthy")

    def test_ranking_puts_worst_first(self):
        healthy = make_frame(False, seed=1).assign(asset_id="good")
        bad = make_frame(True, seed=2).assign(asset_id="bad")
        assets = score_assets(pd.concat([healthy, bad]), ["vibration", "temp"], asset_col="asset_id")
        self.assertEqual(assets[0].asset, "bad")

    def test_contributions_sum_to_one(self):
        [asset] = score_assets(make_frame(True), ["vibration", "temp"], asset_col="asset_id")
        self.assertAlmostEqual(sum(f.contribution for f in asset.findings), 1.0, places=6)


class TestQualityAndReports(unittest.TestCase):
    def test_flatlined_and_missing_detected(self):
        df = make_frame(False)
        df["stuck"] = 1.0
        df.loc[0, "vibration"] = np.nan
        kinds = {i.kind for i in data_quality(df, "timestamp", ["vibration", "temp", "stuck"])}
        self.assertIn("flatlined_sensor", kinds)
        self.assertIn("missing_values", kinds)

    def test_reports_render(self):
        assets = score_assets(make_frame(True), ["vibration", "temp"], asset_col="asset_id")
        self.assertIn("pump-x", markdown_report(assets, [], "sensors.csv"))
        self.assertIn("pump-x", html_report(assets, [], "sensors.csv"))


if __name__ == "__main__":
    unittest.main()


class TestCli(unittest.TestCase):
    def test_json_output(self):
        import io
        import json
        import tempfile
        from contextlib import redirect_stdout

        from machinesentry.cli import main

        with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False) as fh:
            make_frame(True).to_csv(fh.name, index=False)
            path = fh.name
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = main(["check", path, "--asset-col", "asset_id", "--json"])
        self.assertEqual(code, 0)
        payload = json.loads(buf.getvalue())
        self.assertEqual(payload["assets"][0]["status"], "inspect")
