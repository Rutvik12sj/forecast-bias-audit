"""Forecast accuracy metrics with visible numerators and denominators.

Error is always forecast minus actual, so a positive error means the
forecast was too high and a negative error means it was too low.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Optional, Sequence, Tuple

Pair = Tuple[float, float]


@dataclass(frozen=True)
class ForecastMetrics:
    periods: int
    total_forecast: float
    total_actual: float
    total_error: float
    total_absolute_error: float
    mean_error: Optional[float]
    mean_absolute_error: Optional[float]
    bias_percent: Optional[float]
    wape: Optional[float]
    mape: Optional[float]
    mape_periods: int
    zero_actual_periods: int
    tracking_signal: Optional[float]
    over_periods: int
    under_periods: int
    exact_periods: int


def _pairs(values: Iterable[Pair]) -> list:
    return [(float(forecast), float(actual)) for forecast, actual in values]


def wape(pairs: Sequence[Pair]) -> Optional[float]:
    """Weighted absolute percentage error as a fraction.

    Total absolute error divided by total actual demand. Returns None
    when total actual demand is zero, because the denominator is missing.
    """
    total_actual = sum(actual for _, actual in pairs)
    if total_actual == 0:
        return None
    return sum(abs(forecast - actual) for forecast, actual in pairs) / total_actual


def mape(pairs: Sequence[Pair]) -> Tuple[Optional[float], int, int]:
    """Mean absolute percentage error over periods with nonzero actual.

    Returns the MAPE fraction, the number of periods used, and the number
    of zero actual periods that had to be left out.
    """
    usable = [(f, a) for f, a in pairs if a != 0]
    excluded = len(pairs) - len(usable)
    if not usable:
        return None, 0, excluded
    value = sum(abs(f - a) / abs(a) for f, a in usable) / len(usable)
    return value, len(usable), excluded


def bias_percent(pairs: Sequence[Pair]) -> Optional[float]:
    """Signed bias as a percentage of total actual demand.

    Positive means over forecasting in total, negative means under
    forecasting in total. Returns None when total actual demand is zero.
    """
    total_actual = sum(actual for _, actual in pairs)
    if total_actual == 0:
        return None
    total_error = sum(forecast - actual for forecast, actual in pairs)
    return 100.0 * total_error / total_actual


def tracking_signal(pairs: Sequence[Pair]) -> Optional[float]:
    """Cumulative error divided by mean absolute deviation of error.

    Values far from zero, commonly beyond plus or minus 4, suggest the
    forecast is drifting in one direction instead of scattering around
    the actuals. Returns None when there is no error variation to divide
    by and cumulative error is also zero.
    """
    if not pairs:
        return None
    errors = [forecast - actual for forecast, actual in pairs]
    mad = sum(abs(error) for error in errors) / len(errors)
    cumulative = sum(errors)
    if mad == 0:
        return None
    return cumulative / mad


def compute_metrics(values: Iterable[Pair]) -> ForecastMetrics:
    pairs = _pairs(values)
    periods = len(pairs)
    errors = [forecast - actual for forecast, actual in pairs]
    mape_value, mape_periods, zero_periods = mape(pairs)
    mean_absolute = (
        sum(abs(error) for error in errors) / periods if periods else None
    )
    return ForecastMetrics(
        periods=periods,
        total_forecast=sum(forecast for forecast, _ in pairs),
        total_actual=sum(actual for _, actual in pairs),
        total_error=sum(errors),
        total_absolute_error=sum(abs(error) for error in errors),
        mean_error=(sum(errors) / periods if periods else None),
        mean_absolute_error=mean_absolute,
        bias_percent=bias_percent(pairs),
        wape=wape(pairs),
        mape=mape_value,
        mape_periods=mape_periods,
        zero_actual_periods=zero_periods,
        tracking_signal=tracking_signal(pairs),
        over_periods=sum(1 for error in errors if error > 0),
        under_periods=sum(1 for error in errors if error < 0),
        exact_periods=sum(1 for error in errors if error == 0),
    )
