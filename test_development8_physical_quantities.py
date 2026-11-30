import unittest
from g23_physical_quantities import decay_rates, optical_power_ratio, legacy_heuristic_score

class PhysicalQuantitiesTests(unittest.TestCase):
    def test_decay_reference(self):
        r = decay_rates(0.6, 4e-9)
        self.assertAlmostEqual(r["k_r_s_inv"] / 1e8, 1.5)
        self.assertAlmostEqual(r["k_nr_s_inv"] / 1e8, 1.0)
        self.assertAlmostEqual((r["k_r_s_inv"] + r["k_nr_s_inv"]) * 4e-9, 1)
    def test_decay_endpoints(self):
        self.assertEqual(decay_rates(0, 1)["k_r_s_inv"], 0)
        self.assertEqual(decay_rates(1, 1)["k_nr_s_inv"], 0)
    def test_invalid_decay(self):
        for phi, tau in [(-1,1),(1.1,1),(0.5,0),(0.5,-1),(float("nan"),1),(True,1)]:
            with self.subTest(phi=phi,tau=tau), self.assertRaises(ValueError):
                decay_rates(phi,tau)
    def test_power_ratio(self):
        self.assertAlmostEqual(optical_power_ratio(2,10)["optical_power_ratio"],0.2)
        self.assertTrue(optical_power_ratio(11,10)["requires_energy_balance_review"])
    def test_invalid_power(self):
        for out,pump in [(-1,1),(1,0),(1,-1),(float("inf"),1)]:
            with self.subTest(out=out,pump=pump), self.assertRaises(ValueError):
                optical_power_ratio(out,pump)
    def test_score_separation(self):
        self.assertIsNone(legacy_heuristic_score(85)["physical_efficiency"])
        self.assertEqual(legacy_heuristic_score(85)["heuristic_score"],85)
        with self.assertRaises(ValueError):
            legacy_heuristic_score(101)

if __name__ == "__main__":
    unittest.main()
