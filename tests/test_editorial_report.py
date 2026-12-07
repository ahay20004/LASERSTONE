import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from editorial_case import intake
from editorial_ledger import Ledger
from editorial_report import export_draft

class EditorialTests(unittest.TestCase):
    def test_local_draft(self):
        with TemporaryDirectory() as tmp:
            source=Path(tmp)/"synthetic.txt"
            source.write_text("Synthetic manuscript",encoding="utf-8")
            with self.assertRaises(ValueError):
                intake(source,"peer_review","PUBLIC")
            case=intake(source,"author_revision")
            self.assertFalse(case.external_processing_authorized)
            self.assertFalse(case.submission_authorized)
            ledger=Ledger()
            ledger.add("R1.1","Reviewer","Original comment")
            target=Path(tmp)/"response.txt"
            export_draft(case,ledger,target)
            self.assertIn("[Pending]",target.read_text(encoding="utf-8"))
            with self.assertRaises(FileExistsError):
                export_draft(case,ledger,target)
            self.assertEqual(source.read_text(encoding="utf-8"),"Synthetic manuscript")
