"""Prepare an offline owner acceptance handoff on a clean local checkout."""

import argparse
from hashlib import sha256
from http.client import HTTPConnection
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from uuid import uuid4

from council_workspace import CouncilWorkspace
from engine_execution_audit import audit_batch
from local_unified_view import ROOT, build, checkout_identity
from mobile_acceptance import OUTPUT, prepare, read_package


def check_session(directory):
    target = directory / 'synthetic-session.json'
    council = CouncilWorkspace()
    council.convene({'id': 'OWNER-ACCEPTANCE-SYNTHETIC', 'summary': 'Check local session replay',
                     'specialties': ['physics']})
    council.submit_review({'reviewer': 'physics', 'position': 'revise', 'reason': 'Synthetic review',
                           'evidence': []})
    council.export(target)
    expected = council.snapshot()
    if CouncilWorkspace().restore(target) != expected:
        raise ValueError('Council session replay differed')
    tampered = directory / 'synthetic-altered-session.json'
    tampered.write_text(json.dumps(dict(expected, execution_authorized=True)), encoding='utf-8')
    try:
        CouncilWorkspace().restore(tampered)
    except ValueError:
        pass
    else:
        raise ValueError('Council accepted altered execution authority')
    return dict(replay=True, altered_authority_denied=True, human_decision=expected['human_decision'])


def check_studio():
    from research_studio_v8.app import create_server

    with create_server() as server:
        if server.server_address[0] != '127.0.0.1':
            raise ValueError('Expected loopback-only Research Studio')
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        connection = HTTPConnection('127.0.0.1', server.server_port, timeout=5)
        try:
            connection.request('GET', '/')
            page = connection.getresponse()
            cached = page.getheader('Cache-Control')
            page.read()
            if page.status != 200 or cached != 'no-store':
                raise ValueError('Local Research Studio did not satisfy its response policy')
            connection.request('POST', '/', body=b'', headers={'Origin': 'http://example.invalid'})
            rejected = connection.getresponse()
            rejected.read()
            if rejected.status < 400:
                raise ValueError('Research Studio accepted a foreign origin')
        finally:
            connection.close()
            server.shutdown()
            worker.join()
    return dict(loopback=True, no_store=True, foreign_origin_denied=True, owner_authenticated=False)


def prepare_acceptance(model=None):
    revision, state = checkout_identity()
    if state != 'CLEAN':
        raise ValueError('Owner handoff requires a clean checkout')
    package = prepare()
    manifest, assets = read_package(package)
    page = build()
    if (manifest['source_revision'] != revision or revision.encode('ascii') not in page.read_bytes()
            or checkout_identity() != (revision, state)):
        raise ValueError('Desktop and mobile revision mismatch')
    with TemporaryDirectory(dir=OUTPUT) as directory:
        replay = check_session(Path(directory))
    studio = check_studio()
    batch = audit_batch()
    if not batch['complete']:
        raise ValueError('Scientific batch did not process all records')
    model_report = (CouncilWorkspace().test_local_model(model) if model is not None else
                    {'status': 'NOT_REQUESTED', 'research_data_sent': False})
    return {
        'source_revision': revision,
        'candidate_scope': 'LOCAL_OWNER_ACCEPTANCE_HANDOFF',
        'windows': {'launcher': 'run_laserstone_unified_windows.bat', 'browser': page.relative_to(ROOT).as_posix()},
        'android': {'archive': package.relative_to(ROOT).as_posix(),
                    'sha256': sha256(package.read_bytes()).hexdigest(), 'assets': len(assets),
                    'physical_device_verified': False},
        'research_studio': studio, 'council_session': replay, 'synthetic_model': model_report,
        'batch': {'records': batch['records'], 'registered': batch['registry_entry_count'],
                  'observed_in_batch': len(batch['registered_with_observed_calls'])},
        'manual_gates': ['owner_identity', 'private_phone_route', 'external_agent_provenance',
                         'human_windows_acceptance', 'physical_android', 'licensed_matlab'],
        'private_owner_url': None, 'publication_authorized': False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model', help='Exact installed Ollama tag for optional synthetic acceptance')
    args = parser.parse_args()
    try:
        report = prepare_acceptance(args.model)
        target = OUTPUT / f'owner-acceptance-{uuid4().hex}.json'
        with target.open('x', encoding='utf-8') as stream:
            json.dump(report, stream, indent=2, ensure_ascii=False, allow_nan=False)
            stream.write('\n')
    except (OSError, ValueError) as error:
        parser.exit(1, f'{error}\n')
    print(target)


if __name__ == '__main__':
    main()
