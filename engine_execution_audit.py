"""Observe actual calls in the shared scientific batch without reporting records."""

from collections import Counter
from contextlib import redirect_stdout
import io
import json
from os.path import normcase
from pathlib import Path
import sys

from project_registry import PROJECT_REGISTRY

ROOT = Path(__file__).resolve().parent


def audit_batch(records=None):
    with redirect_stdout(io.StringIO()):
        from safe_dashboard_launcher import load_plants, prepare_scientific_batch

        records = load_plants() if records is None else records
        registered = set(PROJECT_REGISTRY)
        candidates = registered | {
            p.stem for suffix in ('*_engine.py', '*_hub.py') for p in ROOT.glob(suffix)
            if not p.name.startswith('test_')
        }
        root_modules = {normcase(str(path)): path.stem for path in ROOT.glob('*.py')}
        modules = {filename: name for filename, name in root_modules.items() if name in candidates}
        called = Counter()
        connections = Counter()

        def observe(frame, event, arg):
            if event == 'call' and frame.f_code.co_name != '<module>':
                name = modules.get(normcase(frame.f_code.co_filename))
                if name:
                    called[name] += 1
                    caller = root_modules.get(normcase(frame.f_back.f_code.co_filename)) if frame.f_back else None
                    if caller and caller != name:
                        connections[caller, name] += 1

        previous = sys.getprofile()
        sys.setprofile(observe)
        try:
            batch = prepare_scientific_batch(records)
        finally:
            sys.setprofile(previous)

    ranked = batch['ranked']
    return {
        'schema': 1,
        'scope': 'SHARED_SCIENTIFIC_BATCH',
        'records': {'supplied': len(records), 'ranked': len(ranked)},
        'complete': bool(records) and len(records) == len(ranked),
        'registry_entry_count': len(registered),
        'registry_entries_without_root_module': sorted(registered - set(modules.values())),
        'registered_with_observed_calls': sorted(registered.intersection(called)),
        'registered_without_observed_calls': sorted(registered - called.keys()),
        'invoked_outside_registry': sorted(called.keys() - registered),
        'present_outside_registry_not_observed': sorted(set(modules.values()) - registered - called.keys()),
        'python_call_counts': dict(sorted(called.items())),
        'observed_cross_module_calls': [
            {'caller': caller, 'callee': callee, 'count': count}
            for (caller, callee), count in sorted(connections.items())
        ],
        'batch_counts': {key: len(value) for key, value in batch.items() if key != 'ranked'},
        'scientific_validation': 'NOT_ESTABLISHED_BY_THIS_RUN',
        'release_authorized': False,
    }


if __name__ == '__main__':
    result = audit_batch()
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result['complete'] else 1)
