import ast
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class SmokeContractTests(unittest.TestCase):
    def test_python_sources_parse(self):
        for name in ["process_lop_analysis.py", "advanced_analysis.py", "platform_api.py", "tests/test_analytics.py"]:
            ast.parse((ROOT / name).read_text(encoding="utf-8"), filename=name)

    def test_phase3_contract_strings(self):
        api = (ROOT / "platform_api.py").read_text(encoding="utf-8")
        for token in [
            "def _snapshot_active_dir()",
            "def _release_active_dir()",
            "_active_readers = max(0, _active_readers - 1)",
            "except HTTPException:",
            "gpa_bins",
            "normalized_gpa_bins",
            "tci_bins",
            "_clear_csv_cache()",
            "Run the pipeline synchronously for this local prototype.",
        ]:
            self.assertIn(token, api)
        self.assertNotIn("Không đọc được {name}: {exc}", api)
        self.assertNotIn("completed.stderr or completed.stdout", api)

        pipeline = (ROOT / "process_lop_analysis.py").read_text(encoding="utf-8")
        self.assertIn("make_adjusted_scores(\n        prediction_dataset, class_anomalies\n    )", pipeline)
        self.assertNotIn("pd.read_csv(path, usecols=[col])", pipeline)

        advanced = (ROOT / "advanced_analysis.py").read_text(encoding="utf-8")
        self.assertIn("def make_adjusted_scores(prediction_dataset, class_anomalies):", advanced)
        self.assertEqual(advanced.count("from sklearn.ensemble import IsolationForest"), 1)

    def test_dashboard_wiring(self):
        html = (ROOT / "static/index.html").read_text(encoding="utf-8")
        for token in [
            'id="class-search"',
            'id="class-filter"',
            'id="student-search"',
            'id="student-filter"',
            'id="classes-more"',
            'id="students-more"',
            "Đã hết dữ liệu",
            "Không có lớp phù hợp bộ lọc.",
            "Không có sinh viên phù hợp bộ lọc.",
            "distribution.gpa_bins",
            "distribution.normalized_gpa_bins",
        ]:
            self.assertIn(token, html)


if __name__ == "__main__":
    unittest.main()
