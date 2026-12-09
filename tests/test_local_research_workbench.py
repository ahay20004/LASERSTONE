from io import BytesIO
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from docx import Document

from g23_simulation_exchange_contract import _read_json, _write_json, export_matlab_request
from council_workspace import CouncilWorkspace
from local_research_workbench import (
    list_memory, open_case, process_case, review_matlab, review_raman_pair, review_scaps,
    save_raman_pair_result,
)
from research_studio_v8.docx_input import read_docx_snapshot
import test_g23_simulation_exchange_contract as fixtures


class WorkbenchTests(unittest.TestCase):
    def test_raman_pair_receipt_binds_settings_and_resolves_in_council(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            left, right = root / 'reference-private-name.txt', root / 'subject-private-name.txt'
            left.write_text('100 0\n101 3\n102 0\n103 0\n104 0\n', encoding='utf-8')
            right.write_text('100 0\n101 3\n102 0\n103 2\n104 0\n', encoding='utf-8')
            settings = dict(reference_kind='SYNTHETIC', subject_kind='SYNTHETIC', minimum_height='1')
            result, evidence = review_raman_pair(left, right, tolerance='1', **settings)
            self.assertEqual(result['directional_fraction'], 1)
            self.assertEqual(result['matched_union_fraction'], .5)
            self.assertEqual(result['project_independent_physical_validation'], 'NOT_ESTABLISHED')
            _, other = review_raman_pair(left, right, tolerance='2', **settings)
            self.assertEqual(evidence.hashes[:2], other.hashes[:2])
            self.assertNotEqual(evidence.hashes[2], other.hashes[2])
            folder = root / 'receipts'
            ref = replace(evidence, project_id='LS-RAMAN-01').record(folder)
            saved, = folder.iterdir()
            self.assertNotIn('private-name', saved.read_text())
            self.assertNotIn('matched_union_fraction', saved.read_text())
            exported = root / 'comparison.json'
            save_raman_pair_result(result, evidence, exported)
            self.assertEqual(json.loads(exported.read_bytes()), result)
            self.assertEqual(sha256(exported.read_bytes()).hexdigest(), evidence.hashes[2])
            with self.assertRaises(FileExistsError):
                save_raman_pair_result(result, evidence, exported)
            with self.assertRaises(ValueError):
                save_raman_pair_result(dict(result, matched_peak_count=99), evidence, root / 'changed.json')
            council = CouncilWorkspace()
            council.convene({'id': 'LS-RAMAN-01', 'summary': 'Compare synthetic spectra', 'specialties': ['physics']})
            with patch('local_research_workbench.list_memory', return_value=list_memory(folder)):
                state = council.submit_review(
                    {'reviewer': 'physics', 'position': 'revise', 'reason': 'Synthetic only', 'evidence': [ref]})
            self.assertFalse(state['execution_authorized'])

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
