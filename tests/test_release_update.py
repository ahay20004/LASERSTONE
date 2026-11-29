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

    @unittest.skipUnless(__import__("os").name == "nt", "Windows transaction")
    def test_real_local_update_and_rollback(self):
        from release_selection import rollback
        from release_launch import resolve_release
        with TemporaryDirectory(prefix="LASERSTONE update ") as tmp:
            repo=Path(tmp)/"source"
            repo.mkdir()
            root=Path(tmp)/"releases"
            def git(*args):
                return subprocess.check_output(["git","-C",str(repo),*args],text=True).strip()
            git("init")
            git("config","user.email","test@example.invalid")
            git("config","user.name","Test")
            launcher=repo/"run_laserstone_unified_windows.bat"
            commits=[]
            for code in (0,0,1):
                launcher.write_text("@echo off\nexit /b "+str(code)+"\n")
                git("add",".")
                git("commit","--allow-empty","-m","candidate "+str(len(commits)))
                commits.append(git("rev-parse","HEAD"))
            try:
                for sha in commits[:2]:
                    receipt=prepare_update(repo,root,sha,approved=True)
                    self.assertEqual(receipt["selection"]["active"],sha)
                    self.assertFalse(receipt["physical_gui_acceptance"])
                with self.assertRaises(subprocess.CalledProcessError):
                    prepare_update(repo,root,commits[2],approved=True)
                self.assertEqual(resolve_release(root).parent.name,commits[1])
                rollback(root,approved=True)
                self.assertEqual(resolve_release(root).parent.name,commits[0])
            finally:
                for sha in commits:
                    if (root/sha).exists():
                        git("worktree","remove",str(root/sha))
