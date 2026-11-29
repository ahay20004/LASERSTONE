"""Stage and test an explicitly approved pinned release before selection."""
import os
import re
import subprocess
from pathlib import Path
from release_staging import stage_release
from release_checkpoint import inspect_checkpoint
from release_selection import selection_lock, _select_release

def is_windows():
    return os.name == "nt"

def prepare_update(repository, releases_root, commit, *, approved=False, fetch=False):
    if approved is not True:
        raise PermissionError("Explicit release approval required")
    if not is_windows():
        raise OSError("Windows acceptance requires Windows")
    if not isinstance(commit, str) or not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("Full approved commit SHA required")
    repository = Path(repository).resolve(strict=True)
    root = Path(releases_root).resolve()
    if root == repository or repository in root.parents or root in repository.parents:
        raise ValueError("Release root must be separate from source")
    if fetch is True:
        subprocess.run(["git", "-C", str(repository), "fetch", "--no-tags",
                        "https://github.com/ahay20004/LASERSTONE.git", commit],
                       check=True, timeout=180)
    root.mkdir(parents=True, exist_ok=True)
    with selection_lock(root):
        target = root / commit
        if target.is_symlink():
            raise ValueError("Symlink release forbidden")
        if not target.exists():
            stage_release(repository, root, commit)
        if not inspect_checkpoint(target, commit)["checkpoint_match"]:
            raise ValueError("Candidate integrity mismatch")
        launcher = target / "run_laserstone_unified_windows.bat"
        if not launcher.is_file() or launcher.is_symlink():
            raise ValueError("Missing candidate launcher")
        subprocess.run(["cmd.exe", "/d", "/c", str(launcher), "--release-check"],
                       cwd=target, check=True, timeout=600)
        if not inspect_checkpoint(target, commit)["checkpoint_match"]:
            raise ValueError("Candidate changed during acceptance")
        selection = _select_release(root, commit, approved=True)
        return {"selection": selection, "engineering_checks": "PASS",
                "physical_gui_acceptance": False, "publication_authorized": False}

if __name__ == "__main__":
    import argparse
    import json
    parser = argparse.ArgumentParser()
    parser.add_argument("repository")
    parser.add_argument("releases_root")
    parser.add_argument("commit")
    parser.add_argument("--approve", action="store_true")
    parser.add_argument("--fetch", action="store_true")
    args = parser.parse_args()
    print(json.dumps(prepare_update(args.repository, args.releases_root,
                                    args.commit, approved=args.approve, fetch=args.fetch)))
