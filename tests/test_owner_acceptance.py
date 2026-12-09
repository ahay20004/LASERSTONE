import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import unittest
from unittest.mock import patch

import council_local_model as model
from council_workspace import CouncilWorkspace
from owner_acceptance import check_session, check_studio


class OwnerAcceptanceTests(unittest.TestCase):
    def test_local_replay_and_live_studio_boundary(self):
        with TemporaryDirectory() as tmp:
            self.assertTrue(check_session(Path(tmp))['altered_authority_denied'])
        studio = check_studio()
        self.assertTrue(studio['foreign_origin_denied'])
        self.assertTrue(studio['no_store'])
        self.assertFalse(studio['owner_authenticated'])

    def test_synthetic_dialogue_never_includes_council_context(self):
        name = 'fixture:local'
        inventory = {'models': [{'model': name, 'digest': '1' * 64, 'size': 1,
                                'details': {'format': 'gguf'}}]}
        answers = [{'model': name, 'done': True, 'message': {'role': 'assistant', 'content': content}}
                   for content in ('{"ratio":2}', '{"sum":9}')]
        council = CouncilWorkspace()
        council.convene({'id': 'LOCAL', 'summary': 'Research marker text', 'specialties': ['physics']})
        with patch.object(model, '_request', side_effect=[inventory, *answers]) as transport:
            passed = council.test_local_model(name)
        self.assertEqual(passed['status'], 'SYNTHETIC_DIALOGUE_PASSED')
        self.assertEqual(len(passed['turns']), 2)
        self.assertNotIn('Research marker text', str(transport.call_args_list))
        self.assertIn('fictional', json.dumps(transport.call_args_list[1].args[2]))
        self.assertFalse(passed['execution_authorized'])
        self.assertEqual(council.snapshot()['reviews'], [])

    def test_rejects_remote_inventory_without_posting(self):
        entry = {'model': 'fixture:local', 'digest': '1' * 64, 'size': 1,
                 'details': {'format': 'gguf'}, 'remote_host': 'example.invalid'}
        with patch.object(model, '_request', return_value={'models': [entry]}) as transport:
            report = model.test_synthetic_dialogue('fixture:local')
        self.assertEqual(report['status'], 'NO_ELIGIBLE_INSTALLED_MODEL')
        transport.assert_called_once_with('GET', '/api/tags')
        with patch.object(model, '_request', side_effect=ConnectionRefusedError):
            unavailable = model.test_synthetic_dialogue('fixture:local')
        self.assertEqual(unavailable['status'], 'LOCAL_MODEL_SERVICE_UNAVAILABLE')

    def test_transport_uses_loopback_without_following_redirects(self):
        seen = []

        class Stub(BaseHTTPRequestHandler):
            def do_GET(self):
                seen.append(self.path)
                self.send_response(302)
                self.send_header('Location', '/must-not-be-requested')
                self.end_headers()

            def log_message(self, format, *args):
                pass

        with HTTPServer(('127.0.0.1', 0), Stub) as server:
            running = Thread(target=server.serve_forever, daemon=True)
            running.start()
            try:
                with patch.object(model, 'PORT', server.server_port):
                    report = model.test_synthetic_dialogue('fixture:local')
            finally:
                server.shutdown()
                running.join()
        self.assertEqual(report['status'], 'LOCAL_MODEL_RESPONSE_UNVERIFIED')
        self.assertEqual(seen, ['/api/tags'])
