# Definitions

Error in this tool is always forecast minus actual.

- Positive error: forecast was too high.
- Negative error: forecast was too low.

## WAPE

Weighted absolute percentage error.

```text
WAPE = sum of absolute errors / sum of actual demand
```

WAPE is volume weighted. A period with 1,000 units of actual demand
counts far more than a period with 10 units. That is usually what a
planner wants, because inventory and service impact follow units.

WAPE has no value when total actual demand is zero. The tool reports
it as not available instead of inventing a percentage.

## MAPE

Mean absolute percentage error.

```text
MAPE = average over periods of absolute error / actual demand
```

MAPE treats every period equally, large or small. A period with zero
actual demand cannot be included, because dividing by zero is not
defined. Most reports drop those periods without saying so. This tool
counts them and states how many periods MAPE actually covers.

MAPE also punishes over forecasting more than under forecasting,
because the percentage error for forecasting too high has no upper
limit while forecasting too low stops at 100 percent for a single
period with positive actual demand.

## Mean error and bias percent

```text
Mean error = average signed error, in units per period
Bias percent = 100 * total signed error / total actual demand
```

These keep the direction. A forecast can have a small WAPE and still
be biased, if it is a little too high in almost every period. Bias
builds excess stock or repeated shortages over time even when each
single period looks close.

## Tracking signal

```text
Tracking signal = cumulative signed error / mean absolute error
```

Mean absolute error is the average size of the error ignoring
direction, sometimes called MAD in this context. If errors scatter
around zero, cumulative error stays small and the tracking signal
stays near zero. If the forecast keeps landing on the same side,
cumulative error grows and the signal moves away from zero. Plus or
minus 4 is a common watch limit. It is a prompt to review, not proof
on its own.

## Flag thresholds used by the audit

These are starting points for review, not universal pass or fail
limits:

- MAPE at or below 10 percent with WAPE at or above 20 percent:
  MAPE looks fine but volume weighted error is poor.
- Forecast on the same side of actual in at least 80 percent of
  periods, with at least 4 periods: consistent over or under
  forecasting.
- Fewer than 6 periods for a SKU: small sample, percentages are a
  rough signal only.
- Tracking signal beyond plus or minus 4: cumulative drift.
- Bias of at least 10 percent of actual demand in either direction.

## Limits

- The tool audits the numbers it is given. It cannot tell whether
  actual demand was censored by a stockout, whether promotions or
  one off orders distorted a period, or whether the forecast was
  frozen at a fair lag.
- Periods are taken as given. Mixing weekly and monthly rows for one
  SKU will distort every metric.
- Returns or negative demand need a decision before the audit.
  Negative actual values will produce percentages that are hard to
  interpret, so clean or separate them first.
