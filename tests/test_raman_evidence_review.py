from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from docx import Document

from council_workspace import CouncilWorkspace
from projects.raman.evidence_review import assess_claims, coverage_screen, ratio_error_bounds, score_resolution
from scientific_intelligence_workspace import IntelligenceWorkspace


def write_fixture(root):
    project = root / "LS-RAMAN-01"
    (project / "final").mkdir(parents=True)
    document = Document()
    table = document.add_table(rows=1, cols=2)
    table.cell(0, 0).text = "Oil Sample"
    table.cell(0, 1).text = "Similarity Score (%)"
    for value in ("100.0", "100.0", "100.0", "100.0", "16.7", "66.7"):
        table.add_row().cells[1].text = value
    document.save(project / "final" / "LS-RAMAN-01.docx")
    (project / "raman-figure-2-digitized.csv").write_text(
        "plot_series,image_x_pixel,approx_raman_shift_cm_inverse,strict_color_support\n"
        "test,1,1400,True\n"
        "test,2,1406.4892,True\n"
        "test,3,1412.9784,False\n", encoding="utf-8")


class EvidenceReviewTests(unittest.TestCase):
    def test_scores_and_conditional_error_bounds(self):
        result = score_resolution(["100.0"] * 4 + ["16.7", "66.7"])
        self.assertEqual((result["ties"], result["pairs"]), (6, 15))
        self.assertEqual(result["compatible_reference_counts"], list(range(6, 121, 6)))
        self.assertFalse(result["actual_reference_count_verified"])
        self.assertEqual([round(value, 2) for value in ratio_error_bounds(0.05)], [-9.52, 10.53])
        with self.assertRaises(ValueError):
            ratio_error_bounds(1)

    def test_complete_windows_and_strict_subset(self):
        points = [(index, x, x < 60) for index, x in enumerate(range(0, 101))]
        result = coverage_screen([points], (20, 80), pixel_step=1, windows=(7,))
        self.assertEqual(result["passed"], {"all": 3})
        self.assertEqual(result["rejected"], {"coverage": 3})
        self.assertEqual(assess_claims({"flags": "true"}, {"claim": ("flags",)})["claim"]["status"], "HOLD")

    def test_registered_project_operation_uses_approval_and_records_hold(self):
        with TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            write_fixture(root)
            workspace = IntelligenceWorkspace(synthetic=False, root=root, revision="fixture")
            council = CouncilWorkspace()
            def send(action, *, project="LS-RAMAN-01", **data):
                return workspace.dispatch("intelligence_" + action, {"project": project, **data}, council)
            with self.assertRaises(PermissionError):
                send("request", project="general", operation="raman_evidence", purpose="Fixture")
            send("request", operation="raman_evidence", purpose="Fixture")
            job = next(iter(send("read")["jobs"]))
            with self.assertRaises(PermissionError):
                send("run", job=job)
            send("approve", job=job, decision="approve", rationale="Local fixture")
            receipt = send("run", job=job)
            self.assertTrue(receipt["result"]["verified"])
            self.assertEqual(receipt["result"]["scientific_status"], "HOLD")
            self.assertFalse(receipt["independent_physical_validation"])
