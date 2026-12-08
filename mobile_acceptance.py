"""Prepare a local, synthetic Android browser acceptance package."""

from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from uuid import uuid4
from zipfile import ZIP_DEFLATED, ZipFile

from local_unified_view import ASSETS, ROOT, build, checkout_identity

OUTPUT = ROOT / 'workstation_acceptance'
FILES = (*ASSETS, 'welcome-language.js')
MANIFEST = 'acceptance.json'
SCOPE = 'SYNTHETIC_ANDROID_BROWSER_ACCEPTANCE'
MAX_BYTES = 2_000_000


def prepare():
    revision, state = checkout_identity()
    if state != 'CLEAN' or not re.fullmatch(r'[a-f0-9]{40}', revision):
        raise ValueError('Mobile acceptance requires a clean Git revision')
    if OUTPUT.resolve() != OUTPUT:
        raise ValueError('Acceptance output must remain in the active checkout')
    OUTPUT.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=OUTPUT) as scratch:
        site = Path(scratch) / 'site'
        build(output_dir=site, synthetic_only=True)
        files = {name: (site / name).read_bytes() for name in FILES}
    if checkout_identity() != (revision, state):
        raise ValueError('Git revision or worktree state changed while building')
    manifest = {'scope': SCOPE, 'source_revision': revision, 'physical_android_verified': False,
                'files': {name: sha256(data).hexdigest() for name, data in files.items()}}
    payload = BytesIO()
    with ZipFile(payload, 'w', ZIP_DEFLATED) as archive:
        for name, data in files.items():
            archive.writestr(name, data)
        archive.writestr(MANIFEST, json.dumps(manifest, indent=2))
    data = payload.getvalue()
    read_package(BytesIO(data))
    target = OUTPUT / f'android-synthetic-{revision[:12]}-{uuid4().hex}.zip'
    with target.open('xb') as stream:
        stream.write(data)
    return target


def read_package(source):
    with ZipFile(source) as archive:
        members = archive.infolist()
        if (sorted(member.filename for member in members) != sorted((*FILES, MANIFEST))
                or sum(member.file_size for member in members) > MAX_BYTES):
            raise ValueError('Unexpected acceptance package members')
        manifest = json.loads(archive.read(MANIFEST))
        files = {name: archive.read(name) for name in FILES}
    if (not isinstance(manifest, dict) or manifest.get('scope') != SCOPE
            or not re.fullmatch(r'[a-f0-9]{40}', str(manifest.get('source_revision')))
            or manifest.get('physical_android_verified') is not False
            or manifest.get('files') != {name: sha256(data).hexdigest() for name, data in files.items()}
            or manifest['source_revision'].encode('ascii') not in files['index.html']):
        raise ValueError('Invalid acceptance package manifest')
    return manifest, files


if __name__ == '__main__':
    print(prepare())
