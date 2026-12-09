"""Explicit desktop research operations with a metadata-only evidence memory."""

from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import re

from editorial_case import intake
from g23_simulation_exchange_contract import audit_scaps_references, review_matlab_exchange
from research_studio_v8.docx_input import MAX_DOCUMENT, read_docx_snapshot

ROOT = Path(__file__).resolve().parent
MEMORY = ROOT / 'research_workbench' / 'receipts'
PROJECT_IDS = ('LS-RAMAN-01',)
EVIDENCE_STATES = {
    'MANUSCRIPT_AUDIT': ('REVIEW_REQUIRED',),
    'MANUSCRIPT_DRAFT': ('DRAFT_EXPORTED',),
    'SCAPS_SAVED': ('NUMERICAL_MATCH', 'REVIEW_REQUIRED'),
    'MATLAB_SAVED': ('BENCHMARK_MATCH_ONLY', 'BLOCKED'),
    'RAMAN_REFERENCE': ('SAMPLED_PEAK_COMPARED',),
    'RAMAN_PAIR': ('DESCRIPTIVE_COMPARISON',),
}


@dataclass(frozen=True)
class Evidence:
    kind: str
    status: str
    hashes: tuple[str, ...]
    project_id: str | None = None

    def record(self, folder=MEMORY):
        if (self.status not in EVIDENCE_STATES.get(self.kind, ()) or not self.hashes
                or any(not re.fullmatch(r'[a-f0-9]{64}', digest) for digest in self.hashes)
                or self.project_id not in (None, *PROJECT_IDS)):
            raise ValueError('Invalid evidence declaration')
        payload = json.dumps({'kind': self.kind, 'status': self.status, 'sha256': self.hashes,
                              'project_id': self.project_id,
                              'independent_physical_validation': False}, sort_keys=True).encode('ascii')
        digest = sha256(payload).hexdigest()
        folder = Path(folder)
        folder.mkdir(parents=True, exist_ok=True)
        file = folder / f'{digest}.json'
        try:
            with file.open('xb') as stream:
                stream.write(payload)
        except FileExistsError:
            if file.is_symlink():
                raise ValueError('Existing evidence receipt is redirected')
            with file.open('rb') as stream:
                if stream.read(len(payload) + 1) != payload:
                    raise ValueError('Existing evidence receipt does not match its digest')
        return f'local-evidence:{digest}'


def open_case(source):
    path = Path(source).resolve(strict=True)
    if path.suffix.casefold() != '.docx' or path.stat().st_size > MAX_DOCUMENT:
        raise ValueError('Select a supported local DOCX')
    return intake(path, 'author_revision', 'CONFIDENTIAL')


def process_case(case, *, destination=None, edits=None):
    """Audit an integrity-checked copy or explicitly export an approved ZIP draft."""
    from research_studio_v8.workflow import inspect, package

    data = read_docx_snapshot(case.source)
    digest = sha256(data).hexdigest()
    if digest != case.source_sha256:
        raise ValueError('Source changed since intake. Open it again for review')
    if destination is None:
        manuscript = inspect(data)['manuscript']
        summary = {key: manuscript[key] for key in ('paragraphs', 'tables', 'images', 'equations')}
        summary['review_flags'] = len(manuscript['flags'])
        return summary, Evidence('MANUSCRIPT_AUDIT', 'REVIEW_REQUIRED', (digest,))
    destination = Path(destination)
    if destination.suffix.casefold() != '.zip' or not isinstance(edits, list) or not edits:
        raise ValueError('Select a new ZIP destination and a nonempty approved edit list')
    if any(not isinstance(item, dict) or not all(isinstance(item.get(key), str)
           for key in ('original', 'replacement')) for item in edits):
        raise ValueError('Each edit needs original and replacement text')
    draft = package(data, None, edits)
    with destination.open('xb') as stream:
        stream.write(draft)
    return {'approved_edit_count': len(edits)}, Evidence(
        'MANUSCRIPT_DRAFT', 'DRAFT_EXPORTED', (digest, sha256(draft).hexdigest()))


def review_scaps(source):
    report = audit_scaps_references([source])
    runs = report['sources'][0]['runs']
    checks = [status for run in runs for status in run['summary_arithmetic'].values()]
    coherent = all(status == 'ROUNDING_INTERVALS_OVERLAP' for status in checks)
    state = 'NUMERICAL_MATCH' if coherent and not any(run['warnings'] for run in runs) else 'REVIEW_REQUIRED'
    return {'runs': len(runs), 'unique_curves': report['unique_curves']}, Evidence(
        'SCAPS_SAVED', state, (report['sources'][0]['sha256'],))


def review_matlab(request, result):
    report = review_matlab_exchange(request, result)
    hashes = tuple(report['sources'][name]['sha256'] for name in ('request', 'result'))
    return {'numerical_match': report['valid']}, Evidence('MATLAB_SAVED', report['status'], hashes)


def review_raman(source, input_kind):
    from projects.raman.reference_check import inspect_spectrum

    outcome = inspect_spectrum(source, input_kind=input_kind)
    return outcome, Evidence('RAMAN_REFERENCE', 'SAMPLED_PEAK_COMPARED', (outcome['sha256'],))


def _raman_pair_bytes(result):
    return json.dumps(result, sort_keys=True, separators=(',', ':'), allow_nan=False).encode('ascii')


def review_raman_pair(reference, subject, **options):
    """Bind both inputs and the exact comparison to a local evidence receipt."""
    from projects.raman.compare import compare_spectra

    result = compare_spectra(reference, subject, **options)
    encoded = _raman_pair_bytes(result)
    hashes = tuple(result['source'][name]['sha256'] for name in ('reference', 'subject'))
    return result, Evidence('RAMAN_PAIR', 'DESCRIPTIVE_COMPARISON', (*hashes, sha256(encoded).hexdigest()))


def save_raman_pair_result(result, receipt, destination):
    """Write the reviewed result to a new, explicitly selected JSON file."""
    destination = Path(destination)
    if destination.suffix.casefold() != '.json':
        raise ValueError('Select a new JSON destination')
    data = _raman_pair_bytes(result)
    if (receipt.kind != 'RAMAN_PAIR' or receipt.status != 'DESCRIPTIVE_COMPARISON'
            or len(receipt.hashes) != 3 or sha256(data).hexdigest() != receipt.hashes[2]):
        raise ValueError('Comparison differs from its reviewed result')
    with destination.open('xb') as stream:
        stream.write(data)


def list_memory(folder=MEMORY):
    """Return only digest-shaped receipt identifiers and their allowed metadata."""
    records = []
    for file in sorted(Path(folder).glob('*.json')):
        if file.is_symlink() or not re.fullmatch(r'[a-f0-9]{64}', file.stem):
            continue
        with file.open('rb') as stream:
            data = stream.read(2049)
        if len(data) > 2048 or sha256(data).hexdigest() != file.stem:
            continue
        try:
            payload = json.loads(data)
        except ValueError:
            continue
        if not isinstance(payload, dict):
            continue
        kind, status, project = payload.get('kind'), payload.get('status'), payload.get('project_id')
        if not isinstance(kind, str) or status not in EVIDENCE_STATES.get(kind, ()):
            continue
        if project not in (None, *PROJECT_IDS):
            continue
        records.append({'reference': f'local-evidence:{file.stem}', 'kind': kind, 'status': status,
                        'project_id': project})
    return records
