import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from hashlib import sha256
from governance_catalog import DOCUMENTS, read_document

class GovernanceTests(unittest.TestCase):
    def test_catalogue_sources(self):
        root=Path(__file__).resolve().parents[1]
        self.assertEqual(len(DOCUMENTS),len(set(DOCUMENTS)))
        for name in DOCUMENTS:
            with self.subTest(name=name):
                record=read_document(root,name)
                self.assertEqual(record["sha256"],sha256((root/name).read_bytes()).hexdigest())
                self.assertEqual(record["approval_status"],"NOT_VERIFIED")
                self.assertTrue(record["text"])
    def test_unlisted_and_missing(self):
        with TemporaryDirectory() as tmp:
            for name in ("../private.txt","private.txt",DOCUMENTS[0]):
                with self.assertRaises(ValueError):
                    read_document(tmp,name)

    def test_empty_document_rejected(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            path=root/DOCUMENTS[0]
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_text("  ",encoding="utf-8")
            with self.assertRaises(ValueError):
                read_document(root,DOCUMENTS[0])
