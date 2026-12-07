import unittest
from .gates import *
class Gates(unittest.TestCase):
 def test_fe(self): self.assertTrue(ratio_check('7.11','2.06','3.45',True)['pass'])
 def test_zn(self): self.assertTrue(ratio_check('15.87','1.41','11.25',True)['pass'])
 def test_rounding(self): self.assertFalse(ratio_check('7.11','1.06','6.71',True)['pass'])
 def test_zero(self):
  with self.assertRaises(ValueError): ratio_check(1,0,1)
 def test_units(self): self.assertEqual(unit_gate('mg','g'),'BLOCKED')
 def test_unknown(self): self.assertEqual(unit_gate(None,'g'),'REVIEW_REQUIRED')
 def test_citations(self): self.assertEqual(citation_gate('[1, 3–5]',[1,2,3,4])['missing'],[5])
 def test_uncited(self): self.assertEqual(citation_gate('[1]',[1,2])['uncited'],[2])
 def test_requirements(self): self.assertEqual(requirement_gate(['M1','M2'],{'M1':'response'}),{'M1':'REVIEW_REQUIRED','M2':'MISSING'})
 def test_limits(self): self.assertEqual(journal_gate({'words':300,'refs':26},{'words':300,'refs':25,'figures':5}),{'words':'PASS','refs':'BLOCKED','figures':'UNKNOWN'})
