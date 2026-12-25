import json
import tempfile
import unittest
from pathlib import Path

from forecast_bias_audit.audit import audit_csv, render_json, render_markdown
from forecast_bias_audit.cli import main

SAMPLE = Path(__file__).resolve().parents[1] / "examples" / "sample.csv"


def write_csv(text):
    handle = tempfile.NamedTemporaryFile(
        "w", suffix=".csv", delete=False, encoding="utf-8"
    )
    handle.write(text)
    handle.close()
    return handle.name


class TestAudit(unittest.TestCase):
    def test_sample_groups_all_skus(self):
        report = audit_csv(SAMPLE)
        self.assertEqual(
            [item.sku for item in report.skus],
            ["A-100", "B-200", "C-300", "D-400", "E-500"],
        )
        self.assertEqual(report.overall.periods, 31)

    def test_mape_fine_but_wape_poor_is_flagged(self):
        report = audit_csv(SAMPLE)
        findings = " ".join(report.findings)
        self.assertIn("B-200: MAPE looks fine", findings)

    def test_zero_actual_exclusion_is_flagged(self):
        report = audit_csv(SAMPLE)
        findings = " ".join(report.findings)
        self.assertIn("E-500: 2 of 6 period(s) had zero actual", findings)

    def test_consistent_over_forecasting_is_flagged(self):
        report = audit_csv(SAMPLE)
        findings = " ".join(report.findings)
        self.assertIn("C-300: forecast was too high in 6 of 6", findings)

    def test_small_sample_is_flagged(self):
        report = audit_csv(SAMPLE)
        findings = " ".join(report.findings)
        self.assertIn("D-400: only 3 period(s)", findings)

    def test_missing_column_raises(self):
        path = write_csv("sku,period,forecast\nA,2026-01,10\n")
        with self.assertRaises(ValueError):
            audit_csv(path)

    def test_non_numeric_value_raises(self):
        path = write_csv("sku,period,forecast,actual\nA,2026-01,ten,10\n")
        with self.assertRaises(ValueError):
            audit_csv(path)

    def test_markdown_report_has_denominators(self):
        text = render_markdown(audit_csv(SAMPLE))
        self.assertIn("# Forecast Bias Audit", text)
        self.assertIn("zero actual period(s) excluded", text)
        self.assertIn("| B-200 |", text)

    def test_json_report_is_valid(self):
        data = json.loads(render_json(audit_csv(SAMPLE)))
        self.assertEqual(data["overall"]["periods"], 31)
        self.assertEqual(len(data["skus"]), 5)

    def test_cli_writes_json_output_file(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / "report.json"
            code = main(
                ["audit", str(SAMPLE), "--format", "json",
                 "--output", str(output)]
            )
            self.assertEqual(code, 0)
            data = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(data["overall"]["periods"], 31)


if __name__ == "__main__":
    unittest.main()
