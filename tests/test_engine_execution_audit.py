import copy
import sys
import unittest

from engine_execution_audit import audit_batch
from plants_data import plants
from safe_dashboard_launcher import prepare_scientific_batch


class SharedScientificBatchTests(unittest.TestCase):
    def test_batch_preserves_sources_and_prepares_every_ranked_record(self):
        original = copy.deepcopy(plants)
        batch = prepare_scientific_batch(plants)
        self.assertEqual(plants, original)
        self.assertEqual(len(batch['ranked']), len(plants))
        self.assertEqual(len(batch['visualization']), len(plants))
        self.assertEqual(batch['operations']['health']['total_plants'], len(plants))
        self.assertIn('top_intelligence', batch['operations']['memory'])
        for result in batch['ranked']:
            self.assertEqual(result['evidence_decision']['decision'], 'HOLD')
            for key in ('laser_output', 'laser_architecture', 'mission_control', 'executive_summary'):
                self.assertTrue(result[key])

    def test_audit_observes_calls_and_does_not_certify_registry_declarations(self):
        previous = sys.getprofile()
        report = audit_batch()
        self.assertIs(sys.getprofile(), previous)
        self.assertTrue(report['complete'])
        self.assertIn('intelligence_hub', report['registered_with_observed_calls'])
        self.assertIn('system_memory_engine', report['registered_with_observed_calls'])
        self.assertIn('export_engine', report['registered_without_observed_calls'])
        self.assertEqual(report['registry_entries_without_root_module'], [])
        self.assertEqual(report['python_call_counts']['mission_control_engine'], len(plants))
        self.assertTrue(any(edge['caller'] == 'main' and edge['callee'] == 'intelligence_hub'
                            for edge in report['observed_cross_module_calls']))
        self.assertEqual(set(report['records']), {'supplied', 'ranked'})

    def test_empty_batch_is_not_complete(self):
        report = audit_batch([])
        self.assertFalse(report['complete'])
        self.assertEqual(report['records'], {'supplied': 0, 'ranked': 0})
