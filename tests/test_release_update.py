import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import subprocess
from release_update import prepare_update

class UpdateTests(unittest.TestCase):
    def test_requires_approval(self):
        with self.assertRaises(PermissionError):
            prepare_update(".", ".", "a"*40)

    def test_failed_checks_do_not_select(self):
        with TemporaryDirectory() as tmp:
            repo=Path(tmp)/"source"
            repo.mkdir()
            root=Path(tmp)/"releases"
            target=root/("a"*40)
            target.mkdir(parents=True)
            (target/"run_laserstone_unified_windows.bat").write_text("@echo off")
            with patch("release_update.is_windows",return_value=True), patch("release_update.selection_lock"), patch("release_update.inspect_checkpoint",return_value={"checkpoint_match":True}), patch("release_update.subprocess.run",side_effect=subprocess.CalledProcessError(1,"check")), patch("release_update._select_release") as select:
                with self.assertRaises(subprocess.CalledProcessError):
                    prepare_update(repo,root,"a"*40,approved=True)
                select.assert_not_called()
