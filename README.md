# Forecast Bias Audit

A small Python tool that audits forecast accuracy and keeps every
denominator visible. It reports WAPE, MAPE, mean error, bias percent
and a tracking signal, overall and by SKU, and flags the traps that
make a forecast look better than it is:

- Periods with zero actual demand are silently dropped from MAPE.
  The report counts them and says how many periods MAPE really covers.
- MAPE can look fine while WAPE is poor, when many small periods are
  accurate and the large volume periods carry most of the error.
- A forecast that is too high or too low in almost every period is
  biased, not unlucky. The report flags consistent direction.
- Accuracy percentages from only a few periods swing a lot. The
  report flags small samples.

## How a user runs it

1. Put your forecast history in a CSV file with four columns:
   `sku`, `period`, `forecast`, `actual`. One row per SKU per period.
   See `examples/sample.csv` for the shape. The sample data is
   synthetic and made up for demonstration.
2. Run one command:

   ```bash
   forecast-bias-audit audit your-file.csv
   ```

3. Read the report. It shows each percentage with its counts, for
   example total absolute error units over total actual units for
   WAPE, and how many periods MAPE covers after zero actual periods
   are excluded. Findings at the bottom name the SKUs to look at
   first.

For a JSON report instead of markdown:

```bash
forecast-bias-audit audit your-file.csv --format json --output report.json
```

No account and no sign up. Your CSV stays on your own machine.

## Install

This package is not on PyPI. Install it from a clone of this
repository:

```bash
git clone https://github.com/Rutvik12sj/forecast-bias-audit.git
cd forecast-bias-audit
pip install .
```

Or run it from the clone without installing:

```bash
PYTHONPATH=src python -m forecast_bias_audit.cli audit examples/sample.csv
```

Requires Python 3.9 or later. No third party dependencies.

## What the numbers mean

Error is forecast minus actual, so positive bias means the forecast
was too high in total.

- WAPE: total absolute error divided by total actual demand. Volume
  weighted, so big periods count more.
- MAPE: average of absolute error divided by actual, per period.
  Periods with zero actual cannot be included, which is exactly the
  trap this tool counts out loud.
- Mean error: average signed error in units per period.
- Bias percent: total signed error as a percentage of total actual
  demand.
- Tracking signal: cumulative error divided by mean absolute error.
  Values beyond plus or minus 4 usually mean the forecast is
  drifting in one direction.

Full definitions and limits are in `docs/definitions.md`.

## Tests

```bash
python -m unittest discover -s tests -v
```

## Licence

MIT. See `LICENSE`.
