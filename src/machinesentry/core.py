"""Core health-scoring logic for MachineSentry.

Dependency-light by design: pandas + numpy only. The scoring model is an
explainable baseline-drift method — each sensor is compared against its own
behaviour during an initial healthy baseline period using robust statistics
(median / MAD), so every alert can name the sensors that drove it.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd


@dataclass
class SensorFinding:
    sensor: str
    drift_z: float  # robust z-score of recent median vs baseline
    direction: str  # "rising", "falling", or "stable"
    contribution: float  # share of the asset's risk, 0..1


@dataclass
class AssetHealth:
    asset: str
    risk: float  # 0 (healthy) .. 100 (inspect now)
    status: str  # "healthy" | "watch" | "inspect"
    findings: list[SensorFinding] = field(default_factory=list)
    rows: int = 0

    @property
    def top_reason(self) -> str:
        if not self.findings:
            return "No significant sensor drift detected."
        f = self.findings[0]
        return (
            f"{f.sensor} is {f.direction} "
            f"({abs(f.drift_z):.1f} robust standard deviations from its healthy baseline)."
        )


@dataclass
class QualityIssue:
    kind: str
    detail: str
    count: int


def _robust_z(baseline: pd.Series, recent: pd.Series) -> float:
    med = baseline.median()
    mad = (baseline - med).abs().median()
    scale = 1.4826 * mad
    if not np.isfinite(scale) or scale == 0:
        std = baseline.std()
        scale = std if std and np.isfinite(std) and std > 0 else 1.0
    return float((recent.median() - med) / scale)


def data_quality(
    df: pd.DataFrame,
    time_col: str,
    sensor_cols: list[str],
    asset_col: str | None = None,
) -> list[QualityIssue]:
    """Flag the data problems that silently ruin predictive maintenance."""
    issues: list[QualityIssue] = []
    missing = int(df[sensor_cols].isna().sum().sum())
    if missing:
        issues.append(QualityIssue("missing_values", "Missing sensor readings", missing))
    subset = [c for c in (asset_col, time_col) if c and c in df]
    dupes = int(df.duplicated(subset=subset).sum()) if time_col in df else 0
    if dupes:
        issues.append(QualityIssue("duplicate_timestamps", "Duplicate timestamps", dupes))
    for col in sensor_cols:
        series = df[col].dropna()
        if len(series) > 10 and series.nunique() == 1:
            issues.append(
                QualityIssue("flatlined_sensor", f"{col} never changes (stuck sensor?)", len(series))
            )
    if time_col in df:
        times = pd.to_datetime(df[time_col], errors="coerce").dropna().sort_values()
        if len(times) > 10:
            gaps = times.diff().dropna()
            typical = gaps.median()
            if typical and typical.total_seconds() > 0:
                big = int((gaps > typical * 5).sum())
                if big:
                    issues.append(
                        QualityIssue("time_gaps", "Gaps >5x the typical sampling interval", big)
                    )
    return issues


def score_assets(
    df: pd.DataFrame,
    sensor_cols: list[str],
    asset_col: str | None = None,
    baseline_fraction: float = 0.2,
    recent_fraction: float = 0.2,
) -> list[AssetHealth]:
    """Score each asset's health from baseline drift. Highest risk first."""
    if not sensor_cols:
        raise ValueError("sensor_cols must name at least one numeric sensor column")
    if asset_col and asset_col in df:
        groups = df.groupby(asset_col, sort=False)
    else:
        groups = [("asset-1", df)]

    results: list[AssetHealth] = []
    for asset, frame in groups:
        frame = frame.reset_index(drop=True)
        n = len(frame)
        base_n = max(5, int(n * baseline_fraction))
        recent_n = max(5, int(n * recent_fraction))
        baseline = frame.iloc[:base_n]
        recent = frame.iloc[-recent_n:]

        findings: list[SensorFinding] = []
        for col in sensor_cols:
            b = pd.to_numeric(baseline[col], errors="coerce").dropna()
            r = pd.to_numeric(recent[col], errors="coerce").dropna()
            if len(b) < 5 or len(r) < 3:
                continue
            z = _robust_z(b, r)
            direction = "rising" if z > 0.5 else "falling" if z < -0.5 else "stable"
            findings.append(SensorFinding(col, z, direction, 0.0))

        if findings:
            weights = np.array([abs(f.drift_z) for f in findings], dtype=float)
            total = weights.sum() or 1.0
            for f, w in zip(findings, weights):
                f.contribution = float(w / total)
            findings.sort(key=lambda f: abs(f.drift_z), reverse=True)
            # Risk saturates: a 6-sigma drift on the worst sensor => ~95.
            worst = max(abs(f.drift_z) for f in findings)
            mean_top3 = float(np.mean(sorted((abs(f.drift_z) for f in findings), reverse=True)[:3]))
            risk = 100.0 * (1.0 - np.exp(-(0.6 * worst + 0.4 * mean_top3) / 3.0))
        else:
            risk = 0.0

        status = "inspect" if risk >= 70 else "watch" if risk >= 40 else "healthy"
        results.append(
            AssetHealth(str(asset), round(float(risk), 1), status, findings, rows=n)
        )

    return sorted(results, key=lambda a: a.risk, reverse=True)


def infer_sensor_cols(
    df: pd.DataFrame, time_col: str, asset_col: str | None = None
) -> list[str]:
    exclude = {time_col, asset_col}
    return [
        c
        for c in df.columns
        if c not in exclude and pd.api.types.is_numeric_dtype(df[c])
    ]
