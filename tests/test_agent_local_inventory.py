import pathlib
import os
import tempfile
import unittest
from agent_local_inventory import inventory

class InventoryTests(unittest.TestCase):
    def test_empty(self):
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d)
            r = inventory(p, p)
            self.assertEqual(r["inventory"], [])
            self.assertFalse(r["active_agents_verified"])

    def test_file_names_only(self):
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d)
            a = p / ".github" / "agents"
            a.mkdir(parents=True)
            (a / "physics.md").write_text("SECRET_TEST_STRING", encoding="utf-8")
            r = inventory(p, p)
            self.assertIn("physics.md", str(r))
            self.assertNotIn("SECRET_TEST_STRING", str(r))
            self.assertFalse(r["agent_execution_attempted"])

    def test_parent_redirection_skipped_without_link_privilege(self):
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d)
            root = p / "root"
            root.mkdir()
            outside = p / "outside"
            (outside / "agents").mkdir(parents=True)
            (outside / "agents" / "private.md").write_text("secret")
            link = root / '.github'
            if os.name == 'nt':
                import _winapi

                _winapi.CreateJunction(str(outside), str(link))
                self.assertTrue(link.is_junction())
            else:
                link.symlink_to(outside, target_is_directory=True)
            result = inventory(root, root)
            self.assertNotIn("private.md", str(result))
            self.assertIn("symlink_skipped", str(result))

            real_directory = root / 'agents'
            real_directory.mkdir()
            asset = real_directory / 'public.md'
            asset.write_text('synthetic')
            self.assertIn('public.md', str(inventory(root, root)))

if __name__ == "__main__":
    unittest.main()
