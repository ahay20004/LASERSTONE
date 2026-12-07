import unittest
from .ls_sei import parse,bound,audit
class Test(unittest.TestCase):
 def test_fe(self): self.assertEqual(audit(['>7.11']*2,['1.10','1.06','2.06'])['DAC']['Q']['bound'],'3.45')
 def test_zn(self): self.assertEqual(audit(['>15.87']*2,['<1.41']*3)['DAC']['Q']['bound'],'11.25')
 def test_truncation(self): self.assertEqual(bound(parse('>7.11'),parse('1.06'))['bound'],'6.70')
 def test_cu(self): self.assertEqual(bound(parse('>1.37'),parse('<0.08'))['bound'],'17.12')
 def test_zero(self): self.assertIsNone(bound(parse('>1'),parse('0')))
 def test_incompatible(self): self.assertIsNone(bound(parse('>1'),parse('<2'),'incompatible'))
 def test_uncertain(self): self.assertIsNone(bound(parse('uncertain'),parse('2')))
 def test_upper_numerator(self): self.assertIsNone(bound(parse('<1'),parse('2')))
 def test_negative(self): self.assertRaises(ValueError,parse,'-1')
 def test_exact(self): self.assertFalse(bound(parse('2'),parse('1'))['strict'])
 def test_no_physical(self): self.assertFalse(audit(['>2'],['<1'])['physical_claim_allowed'])
 def test_empty(self): self.assertIsNone(audit([],['1'])['DAC']['Q'])
 def test_partial(self): self.assertIsNone(audit(['>2','<1'],['<1'])['DAC']['Q'])
 def test_positive(self): self.assertTrue(bound(parse('>2'),parse('<1'))['requires_positive_denominator'])
 def test_ca(self): self.assertEqual(bound(parse('0.077'),parse('<0.06'))['bound'],'1.28')
if __name__=='__main__': unittest.main()
