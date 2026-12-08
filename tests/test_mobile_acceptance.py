from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from zipfile import ZipFile

import mobile_acceptance


class MobileAcceptanceTests(unittest.TestCase):
    def test_bundle_excludes_registered_inputs_and_pins_the_revision(self):
        identity = ('1' * 40, 'CLEAN')
        with TemporaryDirectory() as scratch:
            output = Path(scratch).resolve()
            with (patch.object(mobile_acceptance, 'OUTPUT', output),
                  patch.object(mobile_acceptance, 'checkout_identity', return_value=identity),
                  patch('local_unified_view.checkout_identity', return_value=identity),
                  patch('local_unified_view.evaluate_registered_records', side_effect=AssertionError)):
                archive = mobile_acceptance.prepare()
            manifest, files = mobile_acceptance.read_package(archive)
            self.assertEqual(manifest['source_revision'], identity[0])
            self.assertFalse(manifest['physical_android_verified'])
            self.assertEqual(manifest['files']['index.html'], sha256(files['index.html']).hexdigest())
            for excluded in (b'127.0.0.1', b'registered-pipeline-summary', b'local-scientific-memory'):
                self.assertNotIn(excluded, files['index.html'])
            with ZipFile(archive, 'a') as tampered:
                tampered.writestr('unlisted.txt', 'test')
            with self.assertRaises(ValueError):
                mobile_acceptance.read_package(archive)

    def test_refuses_dirty_source(self):
        with patch.object(mobile_acceptance, 'checkout_identity', return_value=('1' * 40, 'MODIFIED')):
            with self.assertRaisesRegex(ValueError, 'clean Git revision'):
                mobile_acceptance.prepare()
