import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import Mock, patch

from city import research_labs
from intelligence_hub import generate_system_health_report


class IntelligenceHealthTests(unittest.TestCase):
    def test_counts_each_registry_entry_without_connections(self):
        registry = {
            "active": {"inputs": ["sample"], "outputs": ["result"]},
            "inactive": {},
            "also_inactive": {"inputs": [], "outputs": []},
        }
        output = io.StringIO()
        with patch("intelligence_hub.PROJECT_REGISTRY", registry), redirect_stdout(output):
            generate_system_health_report()

        self.assertIn("Most Connected Engine: active", output.getvalue())
        self.assertIn("Connected Engines: 1", output.getvalue())
        self.assertIn("Isolated Engines: 2", output.getvalue())


class ScapsReviewTests(unittest.TestCase):
    def test_cancel_does_not_read(self):
        with patch.object(research_labs.filedialog, "askopenfilename", return_value=""), patch.object(
            research_labs, "inspect_scaps_iv"
        ) as inspect:
            research_labs.review_saved_scaps(Mock())
        inspect.assert_not_called()

    def test_rejected_input_reports_error_without_opening_a_review(self):
        parent = Mock()
        with patch.object(research_labs.filedialog, "askopenfilename", return_value="fixture.iv"), patch.object(
            research_labs, "inspect_scaps_iv", side_effect=ValueError("Invalid I–V data")
        ), patch.object(research_labs.messagebox, "showerror") as error, patch.object(
            research_labs.tk, "Toplevel"
        ) as window:
            research_labs.review_saved_scaps(parent)
        error.assert_called_once_with("SCAPS I–V review | مراجعة SCAPS", "Invalid I–V data", parent=parent)
        window.assert_not_called()

    def test_rendered_summary_is_read_only(self):
        parent = Mock()
        report = {"status": "IMPORTED_FOR_REVIEW_ONLY"}
        with patch.object(research_labs.filedialog, "askopenfilename", return_value="fixture.iv"), patch.object(
            research_labs, "inspect_scaps_iv", return_value=report
        ) as inspect, patch.object(
            research_labs, "format_scaps_iv_summary", return_value="Saved simulated I–V"
        ) as summary, patch.object(research_labs.tk, "Toplevel"), patch.object(
            research_labs.tk, "Text"
        ) as text, patch.object(research_labs.ttk, "Scrollbar"):
            research_labs.review_saved_scaps(parent)
        inspect.assert_called_once_with("fixture.iv")
        summary.assert_called_once_with(report)
        text.return_value.insert.assert_called_once_with("1.0", "Saved simulated I–V")
        text.return_value.configure.assert_any_call(state="disabled")
