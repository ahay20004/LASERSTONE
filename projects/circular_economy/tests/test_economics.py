import unittest
from projects.circular_economy.economics import information_value,profit
class EconomicsTests(unittest.TestCase):
    def calc(self,a,c=0): return information_value([.4,.6],[[500,-100],[200,100]],[[a,1-a],[1-a,a]],c)
    def test_perfect(self): self.assertAlmostEqual(self.calc(1)['evsi'],120)
    def test_uninformative(self): self.assertAlmostEqual(self.calc(.5)['evsi'],0)
    def test_demo(self): self.assertAlmostEqual(self.calc(.9,35)['nmv'],61)
    def test_bounds(self):
        for i in range(51):
            r=self.calc(.5+i/100); self.assertLessEqual(r['evsi'],r['evpi']+1e-9)
    def test_loss(self): self.assertEqual(profit([(10,.5,2)],[20]),-10)
    def test_invalid(self):
        with self.assertRaises(ValueError): self.calc(1.1)
    def test_no_decision_change(self): self.assertAlmostEqual(information_value([.4,.6],[[5,5],[1,2]],[[1,0],[0,1]])['evsi'],0)
