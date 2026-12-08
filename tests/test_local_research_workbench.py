from io import BytesIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from docx import Document

from g23_simulation_exchange_contract import _read_json, _write_json, export_matlab_request
from council_workspace import CouncilWorkspace
from local_research_workbench import list_memory, open_case, process_case, review_matlab, review_scaps
from research_studio_v8.docx_input import read_docx_snapshot
import test_g23_simulation_exchange_contract as fixtures


class WorkbenchTests(unittest.TestCase):
    def test_review_export_preserves_source_and_receipts_store_no_document_text(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / 'manuscript.docx'
            doc = Document()
            doc.add_paragraph('Synthetic manuscript phrase to be confirmed')
            doc.save(source)
            original = source.read_bytes()
            case = open_case(source)
            with patch('tempfile.mkdtemp', side_effect=AssertionError('Unexpected disk scratch')):
                report, audited = process_case(case)
            self.assertEqual(report['review_flags'], 1)
            self.assertNotIn('Synthetic manuscript phrase', json.dumps(report))
            audit_reference = audited.record(root / 'receipts')
            self.assertEqual(audit_reference, audited.record(root / 'receipts'))
            changes = [{'index': 0, 'original': 'Synthetic manuscript phrase to be confirmed',
                        'replacement': 'Reviewed synthetic example', 'approved': True}]
            target = root / 'draft.zip'
            with patch('tempfile.mkdtemp', side_effect=AssertionError('Unexpected disk scratch')):
                _, draft = process_case(case, destination=target, edits=changes)
            self.assertEqual(source.read_bytes(), original)
            with ZipFile(target) as output:
                updated = Document(BytesIO(output.read('manuscript.docx')))
                self.assertEqual(updated.paragraphs[0].text, 'Reviewed synthetic example')
            with self.assertRaises(FileExistsError):
                process_case(case, destination=target, edits=changes)
            draft.record(root / 'receipts')
            self.assertEqual(len(list_memory(root / 'receipts')), 2)
            for receipt in (root / 'receipts').iterdir():
                self.assertNotIn('manuscript.docx', receipt.read_text())
                self.assertNotIn('Synthetic manuscript phrase', receipt.read_text())

    def test_rejects_changed_source_and_non_docx_content(self):
        with TemporaryDirectory() as directory:
            source = Path(directory) / 'case.docx'
            doc = Document()
            doc.add_paragraph('Original synthetic record')
            doc.save(source)
            with patch('research_studio_v8.docx_input.MAX_EXPANDED_DOCUMENT', 1), self.assertRaises(ValueError):
                read_docx_snapshot(source)
            case = open_case(source)
            doc.add_paragraph('Updated externally')
            doc.save(source)
            with self.assertRaisesRegex(ValueError, 'Source changed'):
                process_case(case)
            source.write_bytes(b'Invalid DOCX')
            with self.assertRaisesRegex(ValueError, 'Invalid DOCX'):
                process_case(open_case(source))

    def test_archived_simulator_receipts_keep_only_provenance(self):
        with TemporaryDirectory(dir=Path.cwd()) as directory:
            root = Path(directory)
            scaps = root / 'fixture.iv'
            scaps.write_text(fixtures.SavedScapsIvTests.sample, encoding='utf-8')
            before = scaps.read_bytes()
            _, scaps_receipt = review_scaps(scaps)
            self.assertEqual(scaps.read_bytes(), before)
            scaps_receipt.record(root / 'receipts')
            warned = root / 'warning.iv'
            warned.write_text(fixtures.SavedScapsIvTests.sample + '\nConvergence failure\n', encoding='utf-8')
            self.assertEqual(review_scaps(warned)[1].status, 'REVIEW_REQUIRED')
            files = export_matlab_request(root, 'local-fixture')
            request = _read_json(files['request'])
            response = dict(request, simulator_version='fixture', provenance={'fixture': True}, outputs={
                'frequency': {'value': 299792458 / request['inputs']['wavelength']['value'], 'unit': 'Hz'}})
            _write_json(files['expected_result'], response)
            result, matlab_receipt = review_matlab(files['request'], files['expected_result'])
            self.assertTrue(result['numerical_match'])
            reference = matlab_receipt.record(root / 'receipts')
            self.assertFalse(list(Path(files['request']).parent.glob('verification*')))
            memory = list_memory(root / 'receipts')
            self.assertEqual({item['kind'] for item in memory}, {'SCAPS_SAVED', 'MATLAB_SAVED'})
            council = CouncilWorkspace()
            council.convene({'id': 'LS-RAMAN-01', 'summary': 'Review local numerical evidence', 'specialties': ['physics']})
            entry = {'reviewer': 'physics', 'position': 'revise', 'reason': 'Measurement evidence is pending',
                     'evidence': [reference]}
            with patch('local_research_workbench.list_memory', return_value=[]), self.assertRaises(ValueError):
                council.submit_review(entry)
            with patch('local_research_workbench.list_memory', return_value=memory):
                review = council.submit_review(entry)
            self.assertEqual(review['reviews'][0]['evidence'], [reference])
