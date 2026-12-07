import unittest
from .advanced import *
class Advanced(unittest.TestCase):
 def test_parenthetical(self): self.assertEqual(author_year('(Smith et al., 2020; Doe, 2021)',['Smith, A. (2020). X','Doe, B. (2021). Y'])['missing_candidates'],[])
 def test_narrative(self): self.assertEqual(author_year('Smith and Doe (2020)',['Smith, A. (2020). X'])['matched'],[('smith','2020')])
 def test_missing(self): self.assertEqual(author_year('(Doe, 2021)',['Smith, A. (2020). X'])['missing_candidates'],[('doe','2021')])
 def test_ambiguous(self): self.assertEqual(author_year('', ['Smith, A. (2020). X','Smith, B. (2020). Y'])['ambiguous_keys'],[('smith','2020')])
 def test_doi(self): self.assertEqual(metadata(['10.1234/abc'])['doi_candidates'],1)
 def test_duplicate(self): self.assertEqual(metadata(['10.1234/abc','10.1234/ABC'])['duplicate_dois'],['10.1234/abc'])
 def test_placeholder(self): self.assertEqual(metadata(['insert version'])['placeholder_count'],1)
 def test_libs(self): self.assertEqual(evidence_gate('LIBS',{})['decision'],'BLOCKED_PHYSICAL_CLAIM')
 def test_complete(self): self.assertFalse(evidence_gate('LIBS',dict.fromkeys(['raw_spectra','calibration','units','provenance'],True))['physical_validation'])
 def test_pv(self): self.assertIn('iv_data',evidence_gate('photovoltaics',{})['missing'])
 def test_unknown(self): self.assertEqual(evidence_gate('other',{})['decision'],'UNSUPPORTED_DOMAIN')
 def test_trace(self): self.assertEqual(trace('a',['s'],'CALCULATION_ONLY'),trace('a',['s'],'CALCULATION_ONLY'))
 def test_no_source(self):
  with self.assertRaises(ValueError): trace('a',[],'REVIEW_REQUIRED')
 def test_no_approval(self):
  with self.assertRaises(ValueError): trace('a',['s'],'APPROVED')
