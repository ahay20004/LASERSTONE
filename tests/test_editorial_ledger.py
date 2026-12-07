import unittest
from editorial_ledger import Ledger

class LedgerTests(unittest.TestCase):
    def test_review_lifecycle(self):
        ledger=Ledger()
        self.assertFalse(ledger.ready_for_human_review())
        ledger.add("R1.1","Reviewer 1","  Original comment.  ")
        with self.assertRaises(ValueError):
            ledger.add("R1.1","Editor","Duplicate")
        with self.assertRaises(ValueError):
            ledger.respond("R1.1",response="Changed",evidence="",location="",disposition="REVISED")
        ledger.respond("R1.1",response="Changed",evidence="Synthetic evidence",location="Section 2",disposition="REVISED")
        with self.assertRaises(PermissionError):
            ledger.verify("R1.1")
        ledger.verify("R1.1",human_approved=True)
        self.assertTrue(ledger.ready_for_human_review())
        self.assertEqual(ledger.snapshot()[0].original,"  Original comment.  ")
        ledger.respond("R1.1",response="Pending",evidence="",location="",disposition="UNRESOLVED")
        self.assertFalse(ledger.ready_for_human_review())
        with self.assertRaises(ValueError):
            ledger.verify("R1.1",human_approved=True)
