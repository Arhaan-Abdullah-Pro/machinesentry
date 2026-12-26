# MachineSentry health report

Source: `sensors.csv`

## Assets by risk

| Asset | Risk | Status | Top reason |
|---|---:|---|---|
| pump-2 | 98/100 | inspect | vibration_mm_s is rising (14.0 robust standard deviations from its healthy baseline). |
| pump-1 | 2/100 | healthy | bearing_temp_c is stable (0.1 robust standard deviations from its healthy baseline). |

## Data quality

- No issues detected.

_Risk is baseline drift, not a failure probability. Inspect high-risk assets and record what you find — that feedback is what makes the next report smarter._
