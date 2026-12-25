"""CSV audit for forecast accuracy and denominator traps."""

from __future__ import annotations

import csv
import json
from collections import OrderedDict
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Union

from .metrics import ForecastMetrics, compute_metrics

REQUIRED_COLUMNS = ("sku", "period", "forecast", "actual")

# Flag thresholds. They are starting points for a planner to review,
# not universal pass or fail limits.
MAPE_FINE = 0.10
WAPE_POOR = 0.20
CONSISTENT_SHARE = 0.80
CONSISTENT_MIN_PERIODS = 4
SMALL_SAMPLE_PERIODS = 6
TRACKING_SIGNAL_LIMIT = 4.0
BIAS_LIMIT_PERCENT = 10.0


@dataclass
class SkuAudit:
    sku: str
    metrics: ForecastMetrics
    findings: List[str] = field(default_factory=list)


@dataclass
class AuditReport:
    overall: ForecastMetrics
    skus: List[SkuAudit]
    findings: List[str] = field(default_factory=list)


def _percent(value: Optional[float]) -> str:
    if value is None:
        return "not available"
    return f"{100.0 * value:.2f}%"


def _number(value: Optional[float]) -> str:
    if value is None:
        return "not available"
    return f"{value:.2f}"


def read_rows(path: Union[str, Path]) -> Dict[str, list]:
    """Read the CSV and group forecast and actual pairs by SKU."""
    grouped: "OrderedDict[str, list]" = OrderedDict()
    with open(path, newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise ValueError("The CSV file has no header row.")
        headers = [name.strip().lower() for name in reader.fieldnames]
        missing = [name for name in REQUIRED_COLUMNS if name not in headers]
        if missing:
            raise ValueError(
                "Missing required column(s): " + ", ".join(missing)
            )
        for line_number, raw in enumerate(reader, start=2):
            row = {
                (key or "").strip().lower(): (value or "").strip()
                for key, value in raw.items()
            }
            if not any(row.values()):
                continue
            sku = row["sku"]
            if not sku:
                raise ValueError(f"Line {line_number}: sku is empty.")
            try:
                forecast = float(row["forecast"])
                actual = float(row["actual"])
            except ValueError:
                raise ValueError(
                    f"Line {line_number}: forecast and actual must be numbers."
                ) from None
            grouped.setdefault(sku, []).append((forecast, actual))
    if not grouped:
        raise ValueError("The CSV file has no data rows.")
    return grouped


def sku_findings(sku: str, metrics: ForecastMetrics) -> List[str]:
    findings = []
    if metrics.zero_actual_periods:
        findings.append(
            f"{sku}: {metrics.zero_actual_periods} of {metrics.periods} "
            "period(s) had zero actual demand and were left out of MAPE. "
            f"MAPE covers {metrics.mape_periods} period(s), not all "
            f"{metrics.periods}. WAPE still counts the forecast made for "
            "those periods."
        )
    if (
        metrics.mape is not None
        and metrics.wape is not None
        and metrics.mape <= MAPE_FINE
        and metrics.wape >= WAPE_POOR
    ):
        findings.append(
            f"{sku}: MAPE looks fine at {_percent(metrics.mape)} but WAPE "
            f"is poor at {_percent(metrics.wape)}. Small periods are "
            "pulling the average down while the large volume periods "
            "carry most of the error. Judge this SKU on WAPE and units, "
            "not MAPE alone."
        )
    if metrics.periods >= CONSISTENT_MIN_PERIODS:
        over_share = metrics.over_periods / metrics.periods
        under_share = metrics.under_periods / metrics.periods
        if over_share >= CONSISTENT_SHARE:
            findings.append(
                f"{sku}: forecast was too high in {metrics.over_periods} "
                f"of {metrics.periods} periods. That is consistent over "
                "forecasting, not random scatter."
            )
        elif under_share >= CONSISTENT_SHARE:
            findings.append(
                f"{sku}: forecast was too low in {metrics.under_periods} "
                f"of {metrics.periods} periods. That is consistent under "
                "forecasting, not random scatter."
            )
    if metrics.periods < SMALL_SAMPLE_PERIODS:
        findings.append(
            f"{sku}: only {metrics.periods} period(s) in the file. "
            "Accuracy percentages on such a small sample swing a lot "
            "with one period, so treat them as a rough signal only."
        )
    if (
        metrics.tracking_signal is not None
        and abs(metrics.tracking_signal) > TRACKING_SIGNAL_LIMIT
    ):
        direction = "high" if metrics.tracking_signal > 0 else "low"
        findings.append(
            f"{sku}: tracking signal is {metrics.tracking_signal:.2f}, "
            f"beyond the usual plus or minus {TRACKING_SIGNAL_LIMIT:.0f} "
            f"watch limit. Cumulative error is drifting {direction}."
        )
    if (
        metrics.bias_percent is not None
        and abs(metrics.bias_percent) >= BIAS_LIMIT_PERCENT
    ):
        direction = "over" if metrics.bias_percent > 0 else "under"
        findings.append(
            f"{sku}: bias is {metrics.bias_percent:.2f}% of actual "
            f"demand, which is {direction} forecasting in total by "
            f"{abs(metrics.total_error):.2f} units."
        )
    if metrics.total_actual == 0:
        findings.append(
            f"{sku}: total actual demand is zero, so WAPE, MAPE and bias "
            "percent have no denominator. Report the forecast units "
            "instead of a percentage."
        )
    return findings


def audit_csv(path: Union[str, Path]) -> AuditReport:
    grouped = read_rows(path)
    skus = []
    all_pairs = []
    for sku, pairs in grouped.items():
        metrics = compute_metrics(pairs)
        skus.append(SkuAudit(sku=sku, metrics=metrics,
                             findings=sku_findings(sku, metrics)))
        all_pairs.extend(pairs)
    overall = compute_metrics(all_pairs)
    findings = []
    if overall.zero_actual_periods:
        findings.append(
            f"Overall: {overall.zero_actual_periods} of {overall.periods} "
            "period(s) had zero actual demand and are missing from MAPE. "
            "Compare WAPE before trusting the MAPE headline."
        )
    for sku_audit in skus:
        findings.extend(sku_audit.findings)
    return AuditReport(overall=overall, skus=skus, findings=findings)


def _metrics_dict(metrics: ForecastMetrics) -> dict:
    return asdict(metrics)


def report_to_dict(report: AuditReport) -> dict:
    return {
        "overall": _metrics_dict(report.overall),
        "skus": [
            {
                "sku": item.sku,
                "metrics": _metrics_dict(item.metrics),
                "findings": item.findings,
            }
            for item in report.skus
        ],
        "findings": report.findings,
    }


def render_json(report: AuditReport) -> str:
    return json.dumps(report_to_dict(report), indent=2) + "\n"


def render_markdown(report: AuditReport) -> str:
    overall = report.overall
    lines = [
        "# Forecast Bias Audit",
        "",
        "Error is forecast minus actual. Positive bias means the forecast "
        "was too high in total.",
        "",
        "## Overall",
        "",
        f"- Periods: {overall.periods}",
        f"- Total forecast: {overall.total_forecast:.2f} units",
        f"- Total actual: {overall.total_actual:.2f} units",
        f"- WAPE: {_percent(overall.wape)} "
        f"({overall.total_absolute_error:.2f} absolute error units / "
        f"{overall.total_actual:.2f} actual units)",
        f"- MAPE: {_percent(overall.mape)} over {overall.mape_periods} "
        f"period(s) with nonzero actual, "
        f"{overall.zero_actual_periods} zero actual period(s) excluded",
        f"- Mean error: {_number(overall.mean_error)} units per period",
        f"- Bias: {_number(overall.bias_percent)}% of actual demand",
        f"- Tracking signal: {_number(overall.tracking_signal)}",
        "",
        "## By SKU",
        "",
        "| SKU | Periods | Forecast | Actual | WAPE | MAPE | MAPE periods | "
        "Mean error | Bias % | Tracking signal |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for item in report.skus:
        m = item.metrics
        lines.append(
            f"| {item.sku} | {m.periods} | {m.total_forecast:.2f} | "
            f"{m.total_actual:.2f} | {_percent(m.wape)} | "
            f"{_percent(m.mape)} | {m.mape_periods} | "
            f"{_number(m.mean_error)} | {_number(m.bias_percent)} | "
            f"{_number(m.tracking_signal)} |"
        )
    lines.extend(["", "## Findings", ""])
    if report.findings:
        lines.extend(f"- {finding}" for finding in report.findings)
    else:
        lines.append("- No denominator traps or bias flags found.")
    lines.append("")
    return "\n".join(lines)
