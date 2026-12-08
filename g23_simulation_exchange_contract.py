"""G23 simulation exchange contract, inventory and explicit SCAPS GUI invocation.

Standard-library-only validation of a transport envelope. Passing this
contract does not validate the underlying physics or provenance claims.
External processes require explicit SCAPS GUI invocation or a MATLAB benchmark request.
"""
import math
import hashlib
import platform
import subprocess
from decimal import Decimal, localcontext

SUPPORTED = frozenset({"python", "matlab", "scaps-1d", "comsol", "zemax", "lumerical"})
REQUIRED = ("simulator", "simulator_version", "model_id", "run_id",
            "inputs", "outputs", "conditions", "provenance")


def validate_simulation_envelope(envelope):
    errors = {}
    if not isinstance(envelope, dict):
        return {"valid": False, "errors": {"envelope": "Expected dictionary"},
                "status": "CONTRACT_ONLY"}
    for key in REQUIRED:
        if key not in envelope:
            errors[key] = "Missing required field"
    if errors:
        return {"valid": False, "errors": errors, "status": "CONTRACT_ONLY"}
    if (not isinstance(envelope["simulator"], str)
            or envelope["simulator"] not in SUPPORTED):
        errors["simulator"] = "Unknown simulator identifier"
    for key in ("simulator_version", "model_id", "run_id"):
        if not isinstance(envelope[key], str) or not envelope[key].strip():
            errors[key] = "Required nonempty string"
    for key in ("inputs", "outputs"):
        items = envelope[key]
        if not isinstance(items, dict) or not items:
            errors[key] = "Expected nonempty mapping"
            continue
        for name, datum in items.items():
            if not isinstance(name, str) or not name.strip():
                errors[key] = "Variable names must be nonempty strings"
                continue
            if not isinstance(datum, dict):
                errors[f"{key}.{name}"] = "Expected value/unit record"
                continue
            value, unit = datum.get("value"), datum.get("unit")
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                errors[f"{key}.{name}.value"] = "Expected finite numeric scalar"
            else:
                try:
                    finite = math.isfinite(value)
                except (ValueError, TypeError, OverflowError):
                    finite = False
                if not finite:
                    errors[f"{key}.{name}.value"] = "Expected finite numeric scalar"
            if not isinstance(unit, str) or not unit.strip():
                errors[f"{key}.{name}.unit"] = "Explicit unit required (use '1' if dimensionless)"
    for key in ("conditions", "provenance"):
        if not isinstance(envelope[key], dict) or not envelope[key]:
            errors[key] = "Expected nonempty mapping"
    return {"valid": not errors, "errors": errors, "status": "CONTRACT_ONLY"}


def inspect_simulator_runtimes(executable_paths=None):
    """Read-only availability check; never launch a simulator or claim readiness.

    Explicit paths are useful for Windows installations absent from PATH.
    Finding an executable does not verify its version, license, model or connector.
    SUPPORTED names describe envelope identifiers, not implemented adapters.
    """
    import os
    import platform
    import shutil
    import sys
    from pathlib import Path

    configured = {} if executable_paths is None else executable_paths
    if not isinstance(configured, dict):
        raise ValueError("Executable configuration must be a dictionary")
    if any(name not in SUPPORTED or name == "python" for name in configured):
        raise ValueError("Configure only recognized external simulator identifiers")
    for path in configured.values():
        if not isinstance(path, (str, os.PathLike)) or not os.fspath(path).strip():
            raise ValueError("Executable paths must be nonempty paths")

    commands = {"matlab": ("matlab",), "scaps-1d": ("scaps", "scaps1d"),
                "comsol": ("comsol",), "zemax": ("OpticStudio",),
                "lumerical": ("fdtd-solutions", "mode-solutions")}
    records = {"python": {
        "availability": "RUNNING_INTERPRETER", "executable": sys.executable,
        "runtime_version": platform.python_version(),
        "integration_status": "NOT_VERIFIED", "simulation_execution": "NOT_TESTED"}}
    for name, candidates in sorted(commands.items()):
        if name in configured:
            requested = Path(configured[name]).expanduser()
            found = str(requested.resolve()) if requested.is_file() else None
            availability = "EXPLICIT_FILE_FOUND" if found else "EXPLICIT_PATH_MISSING"
        else:
            found = next((result for command in candidates
                          if (result := shutil.which(command))), None)
            availability = "PATH_FOUND" if found else "NOT_FOUND_ON_PATH"
        records[name] = {"availability": availability, "executable": found,
                         "runtime_version": "NOT_VERIFIED",
                         "integration_status": "NOT_VERIFIED",
                         "simulation_execution": "NOT_TESTED"}
    return {"status": "INVENTORY_ONLY", "active_root": str(Path(__file__).resolve().parent),
            "all_simulators_ready": False, "simulators": records,
            "note": "Executable discovery does not prove integration or physical validation."}


# File exchange is a synthetic benchmark, not a scientific readiness certificate.
import json
import re
import uuid
from pathlib import Path

MODEL_ID = 'vacuum-frequency-benchmark-v1'


def _finite_positive(value):
    try:
        return not isinstance(value, bool) and isinstance(value, (int, float)) and math.isfinite(value) and value > 0 and math.isfinite(299792458 / value)
    except (OverflowError, ZeroDivisionError):
        return False


def validate_matlab_request(request):
    if not isinstance(request, dict):
        raise ValueError('Request must be an object')
    for key, expected in [('schema', 'G23_REQUEST_V1'), ('simulator', 'matlab'), ('model_id', MODEL_ID)]:
        if request.get(key) != expected:
            raise ValueError('Invalid request ' + key)
    if not isinstance(request.get('run_id'), str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,79}', request['run_id']):
        raise ValueError('Unsafe run_id')
    if not isinstance(request.get('request_token'), str) or not re.fullmatch(r'[a-f0-9]{32}', request['request_token']):
        raise ValueError('Invalid request token')
    inputs = request.get('inputs')
    if not isinstance(inputs, dict) or set(inputs) != {'wavelength'}:
        raise ValueError('Expected wavelength input')
    datum = inputs['wavelength']
    if not isinstance(datum, dict) or set(datum) != {'value', 'unit'} or datum['unit'] != 'm' or not _finite_positive(datum['value']):
        raise ValueError('Wavelength must be positive finite metres')
    if request.get('conditions') != {'medium': 'vacuum'}:
        raise ValueError('Expected vacuum conditions')
    return request


MATLAB_SCRIPT = """function run_g23_matlab
% Synthetic benchmark only. Keep this file next to request.json.
root = fileparts(mfilename('fullpath'));
r = jsondecode(fileread(fullfile(root, 'request.json')));
assert(strcmp(r.schema, 'G23_REQUEST_V1') && strcmp(r.simulator, 'matlab'));
assert(strcmp(r.model_id, 'vacuum-frequency-benchmark-v1'));
assert(~isempty(regexp(r.run_id, '^[A-Za-z0-9][A-Za-z0-9_-]{0,79}$', 'once')));
assert(~isempty(regexp(r.request_token, '^[a-f0-9]{32}$', 'once')));
w = r.inputs.wavelength;
assert(isnumeric(w.value) && isscalar(w.value) && isfinite(w.value) && w.value > 0);
assert(strcmp(w.unit, 'm') && strcmp(r.conditions.medium, 'vacuum'));
f = 299792458 / w.value;
assert(isfinite(f) && f > 0);
result = struct('simulator', 'matlab', 'simulator_version', version, ...
    'model_id', r.model_id, 'run_id', r.run_id, 'request_token', r.request_token, ...
    'inputs', r.inputs, 'conditions', r.conditions);
result.outputs = struct('frequency', struct('value', f, 'unit', 'Hz'));
result.provenance = struct('origin', 'synthetic exchange test', ...
    'environment', 'MATLAB file exchange', 'equation', 'frequency = c / wavelength');
output = fullfile(root, 'g23_result.json');
assert(~isfile(output) && ~isfolder(output), 'Result already exists; use a new run.');
fid = fopen(output, 'w');
assert(fid ~= -1, 'Cannot create result file');
cleanup = onCleanup(@() fclose(fid));
fprintf(fid, '%s', jsonencode(result));
disp(output);
end
"""


def _write_json(path, value):
    with Path(path).open('x', encoding='utf-8') as stream:
        json.dump(value, stream, indent=2, allow_nan=False)
        stream.write('\n')


def export_matlab_request(output_root=None, run_id=None, wavelength_nm=620):
    if not _finite_positive(wavelength_nm):
        raise ValueError('Invalid wavelength_nm')
    request = {'schema': 'G23_REQUEST_V1', 'simulator': 'matlab', 'model_id': MODEL_ID,
               'run_id': run_id or 'G23-MATLAB-' + uuid.uuid4().hex,
               'request_token': uuid.uuid4().hex,
               'inputs': {'wavelength': {'value': wavelength_nm * 1e-9, 'unit': 'm'}},
               'conditions': {'medium': 'vacuum'},
               'provenance': {'origin': 'synthetic exchange test'}}
    validate_matlab_request(request)
    root = Path(output_root) if output_root is not None else Path(__file__).resolve().parent / 'simulation_exchange'
    root.mkdir(parents=True, exist_ok=True)
    folder = root / request['run_id']
    folder.mkdir()  # Collision is an error; previous runs are preserved.
    _write_json(folder / 'request.json', request)
    with (folder / 'run_g23_matlab.m').open('x', encoding='utf-8') as stream:
        stream.write(MATLAB_SCRIPT)
    return {'status': 'REQUEST_EXPORTED', 'run_id': request['run_id'],
            'request': str((folder / 'request.json').resolve()),
            'matlab_script': str((folder / 'run_g23_matlab.m').resolve()),
            'expected_result': str((folder / 'g23_result.json').resolve())}


def _read_json(path, *, with_digest=False):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError('Duplicate JSON key: ' + key)
            result[key] = value
        return result
    def invalid(value):
        raise ValueError('Nonfinite JSON constant: ' + value)
    with Path(path).open('rb') as stream:
        data = stream.read(1048577)
    if len(data) > 1048576:
        raise ValueError('JSON exceeds 1 MiB')
    value = json.loads(data.decode('utf-8-sig'), object_pairs_hook=pairs, parse_constant=invalid)
    return (value, hashlib.sha256(data).hexdigest()) if with_digest else value


def verify_matlab_result(request, result):
    validate_matlab_request(request)
    contract = validate_simulation_envelope(result)
    errors = dict(contract['errors'])
    if contract['valid']:
        for key in ('simulator', 'model_id', 'run_id', 'request_token', 'inputs', 'conditions'):
            if result.get(key) != request[key]:
                errors[key] = 'Result does not match request'
        expected = 299792458 / request['inputs']['wavelength']['value']
        outputs = result['outputs']
        datum = outputs.get('frequency', {})
        if set(outputs) != {'frequency'} or datum.get('unit') != 'Hz':
            errors['outputs'] = 'Expected frequency in Hz'
        elif not math.isclose(datum['value'], expected, rel_tol=1e-12, abs_tol=0):
            errors['frequency'] = 'Reference mismatch'
    return {'valid': not errors, 'errors': errors,
            'status': 'BENCHMARK_MATCH_ONLY' if not errors else 'BLOCKED',
            'scope': 'SYNTHETIC_BENCHMARK_ONLY', 'run_id': request['run_id'],
            'physical_validation': 'NOT_ESTABLISHED', 'execution_authenticity': 'NOT_VERIFIED'}


def review_matlab_exchange(request_path, result_path):
    """Verify saved inputs with digests while leaving their directories untouched."""
    request_path, result_path = Path(request_path).resolve(), Path(result_path).resolve()
    request, request_sha256 = _read_json(request_path, with_digest=True)
    result, result_sha256 = _read_json(result_path, with_digest=True)
    report = verify_matlab_result(request, result)
    report['sources'] = {
        'request': {'path': str(request_path), 'sha256': request_sha256},
        'result': {'path': str(result_path), 'sha256': result_sha256},
    }
    return report


def import_matlab_result(request_path, result_path):
    report = review_matlab_exchange(request_path, result_path)
    request_path = Path(report['sources']['request']['path'])
    output = request_path.parent / ('verification_' + uuid.uuid4().hex + '.json')
    _write_json(output, report)
    report['report_path'] = str(output)
    return report


def run_matlab_benchmark(executable, output_root=None, run_id=None, wavelength_nm=620):
    """Run only the existing synthetic vacuum benchmark in a fresh run folder."""
    path = Path(executable).expanduser()
    if not path.is_absolute() or path.name.casefold() not in {'matlab.exe', 'matlab'}:
        raise ValueError('Expected an explicit absolute MATLAB executable path')
    path = path.resolve(strict=True)
    if not path.is_file():
        raise ValueError('MATLAB executable is not a file')

    exchange = export_matlab_request(output_root, run_id, wavelength_nm)
    folder = Path(exchange['request']).parent
    escaped_folder = str(folder).replace("'", "''")
    statement = f"cd('{escaped_folder}'); run_g23_matlab"
    flags = ['-wait'] if platform.system() == 'Windows' else []
    process = subprocess.run([str(path), *flags, '-sd', str(folder), '-batch', statement],
                             cwd=folder, capture_output=True, check=False, timeout=180)
    observation = {'scope': 'LOCAL_MATLAB_PROCESS', 'exit_code': process.returncode,
                   'physical_validation': 'NOT_ESTABLISHED', 'exchange': exchange}
    expected = Path(exchange['expected_result'])
    if process.returncode or not expected.is_file():
        return dict(observation, status='PROCESS_OR_OUTPUT_FAILED', valid=False)
    verification = import_matlab_result(exchange['request'], expected)
    return dict(observation, status='PROCESS_RESULT_VERIFIED' if verification['valid'] else 'BLOCKED',
                valid=verification['valid'], verification=verification)



# Parsing an export does not certify its numerical convergence or physics.
_SCAPS_NUMBER = r'[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eEdD][+-]?\d+)?'


def parse_scaps_iv(text):
    """Parse illuminated SCAPS single-shot I-V exports without changing values.

    Supports concatenated runs and explicit units. Reject incomplete/ambiguous
    exports instead of silently skipping a run. Parameters remain SCAPS-derived;
    curve points remain simulated, never measured. No model is selected here.
    """
    import datetime
    import hashlib

    if not isinstance(text, str) or not text.lstrip('\ufeff').startswith('SCAPS '):
        raise ValueError('Expected a SCAPS I-V export header')
    text = text.lstrip('\ufeff').replace('\r\n', '\n')
    script_header = 'SCAPS output generated by a script'
    version_pattern = (
        r'^SCAPS[ \t]+(?:version (?P<legacy>\S+), \d{1,2}-\d{1,2}-\d{4}, ELIS - UGent:'
        r'|(?P<modern>\S+)[ \t]+ELIS-UGent:)[^\n]*$'
    )
    starts = list(re.finditer(version_pattern, text, re.MULTILINE))
    if not starts:
        raise ValueError('Expected a SCAPS version header')
    boundaries = []
    preambles = []
    for start in starts:
        prefix = re.search(
            rf'(?m)^{script_header}\nfilename[ \t]+[^\n]+\n'
            r'(?:script file date[ \t]+[^\n]+\n)?script command[ \t]+[^\n]+\n\Z',
            text[:start.start()],
        )
        boundaries.append(prefix.start() if prefix else start.start())
        preambles.append(prefix[0].rstrip('\n') if prefix else None)
    if boundaries[0] != 0:
        raise ValueError('Unexpected content before SCAPS version header')
    blocks = [
        text[start:end]
        for start, end in zip(boundaries, boundaries[1:] + [len(text)])
    ]
    runs = []
    fingerprints = set()

    def exactly(pattern, block, label, flags=re.MULTILINE):
        matches = list(re.finditer(pattern, block, flags))
        if len(matches) != 1:
            raise ValueError(f'Expected exactly one {label}')
        return matches[0]

    def finite(value):
        result = float(value.replace('D', 'e').replace('d', 'e'))
        if not math.isfinite(result):
            raise ValueError('Nonfinite SCAPS value')
        return result

    def quantity(label, block, unit, origin, alternatives=()):
        match = exactly(r'^\s*' + re.escape(label) + r'\s*=?\s+(' + _SCAPS_NUMBER + r')\s+(\S+)\s*$', block, label)
        raw_unit = match[2]
        if raw_unit not in (unit, *alternatives):
            raise ValueError(f'{label}: unsupported unit {raw_unit}')
        return {'value': finite(match[1]), 'unit': unit,
                'reported_unit': raw_unit, 'reported_value_text': match[1], 'value_origin': origin}

    for block, preamble in zip(blocks, preambles):
        if not block.strip():
            continue
        if preamble is not None:
            block = block[len(preamble):].lstrip('\n')
        if len(re.findall(r'(?m)^SCAPS ', block)) != 1:
            raise ValueError('Unexpected SCAPS header in run')
        digest = hashlib.sha256(block.strip().encode('utf-8')).hexdigest()
        if digest in fingerprints:
            raise ValueError('Duplicate SCAPS run block; no duplicate import performed')
        fingerprints.add(digest)
        version_header = exactly(version_pattern, block, 'version')
        legacy = version_header['legacy'] is not None
        version = version_header['legacy'] or version_header['modern']
        exactly(r'^Simulation of I-V curves\s*$', block, 'I-V calculation')
        number = int(exactly(r'^Single shot simulation #\s+(\d+)\s*$', block, 'shot number')[1])
        if number < 1:
            raise ValueError('Invalid SCAPS shot number')
        started = exactly(r'^Calculation started\s*:\s*(\d{1,2}-\d{1,2}-\d{4} at \d{1,2}:\d{2}:\d{2})\s*$', block, 'calculation time')[1]
        datetime.datetime.strptime(started, '%d-%m-%Y at %H:%M:%S')
        definition = exactly(r'^problem definition file[ \t]*:[ \t]*([^\n]+)$', block, 'reported problem definition')[1].strip()
        exactly(r'^Calculation under illumination\s*$', block, 'illumination')
        spectrum = exactly(r'^spectrum file[ \t]*:[ \t]*\n([^\n]+)$', block, 'spectrum')[1]
        spectrum = re.split(r'\s+last saved:', spectrum, maxsplit=1)[0].strip()
        if not definition or not spectrum:
            raise ValueError('Missing source definition or spectrum')
        conditions = {
            'illumination': 'LIGHT', 'spectrum_file_reported': spectrum,
            'temperature': quantity('Temperature', block, 'K', 'SIMULATION_SETTING'),
            'incident_power': quantity('Incident power on solar cell structure', block, 'mW/cm2', 'SIMULATION_SETTING'),
            'workpoint_bias': quantity('Workpoint bias voltage', block, 'V', 'SIMULATION_SETTING', ('Volt',)),
            'frequency': quantity('Frequency', block, 'Hz', 'SIMULATION_SETTING'),
        }
        # ND transmission is a unitless field in this SCAPS format.
        transmission = exactly(r'^Transmission of ND filter:\s*(' + _SCAPS_NUMBER + r')\s*$', block, 'ND transmission')
        conditions['nd_transmission'] = {'value': finite(transmission[1]), 'unit': '1', 'value_origin': 'SIMULATION_SETTING'}
        if (conditions['temperature']['value'] <= 0 or conditions['incident_power']['value'] <= 0
                or not math.isfinite(conditions['incident_power']['value'] * 10)):
            raise ValueError('Illuminated export requires positive temperature and power')
        conditions['incident_power_si'] = {
            'value': conditions['incident_power']['value'] * 10, 'unit': 'W/m2',
            'value_origin': 'DERIVED_UNIT_CONVERSION', 'conversion': '1 mW/cm2 = 10 W/m2',
        }
        conventions = {}
        for key, label in (
            ('current', 'Current reference convention'),
            ('voltage', 'Voltage reference convention'),
            ('power', 'Power generated by the cell'),
        ):
            pattern = rf'^{label}:[ \t]*(.+)$'
            if legacy and not re.search(rf'^{label}:', block, re.MULTILINE):
                conventions[key] = 'NOT_RECORDED_IN_EXPORT'
            else:
                conventions[key] = exactly(pattern, block, label)[1].strip()
                if not conventions[key]:
                    raise ValueError(f'Empty SCAPS convention: {label}')
        header = exactly(r'^\s*v\(V\)\s+jtot\(mA/cm2\)[^\n]*$', block, 'curve table')
        summary = exactly(r'^solar cell parameters deduced from calculated IV-curve:\s*$', block, 'solar parameter summary')
        if summary.start() <= header.end():
            raise ValueError('SCAPS summary precedes curve table')
        columns = []
        for item in header[0].split():
            match = re.fullmatch(r'([^()\s]+)\(([^()\s]+)\)', item)
            if not match or match[2] not in ('V', 'mA/cm2'):
                raise ValueError('Unsupported curve column or unit')
            if match[2] != ('V' if not columns else 'mA/cm2'):
                raise ValueError('Current curve columns require mA/cm2')
            columns.append({'name': match[1], 'unit': match[2]})
        names = [c['name'] for c in columns]
        if len(set(names)) != len(names):
            raise ValueError('Duplicate curve column')
        rows = []
        for line in block[header.end():summary.start()].splitlines():
            if not line.strip():
                continue
            parts = line.split()
            if len(parts) != len(columns):
                raise ValueError('Malformed or truncated SCAPS curve row')
            try:
                rows.append([finite(value) for value in parts])
            except (ValueError, OverflowError) as exc:
                raise ValueError('Invalid numeric SCAPS curve row') from exc
        if len(rows) < 2:
            raise ValueError('SCAPS curve requires at least two points')
        outputs = {}
        for label, key, unit, aliases in (
            ('Voc', 'voc', 'V', ('Volt',)), ('Jsc', 'jsc', 'mA/cm2', ()),
            ('FF', 'ff', '%', ()), ('eta', 'efficiency', '%', ()),
            ('V_MPP', 'v_mpp', 'V', ('Volt',)), ('J_MPP', 'j_mpp', 'mA/cm2', ())):
            outputs[key] = quantity(label, block[summary.end():], unit, 'SCAPS_DERIVED_FROM_SIMULATED_IV', aliases)
        voltages = [row[0] for row in rows]
        warnings = []
        if 'NOT_RECORDED_IN_EXPORT' in conventions.values():
            warnings.append('SCAPS sign conventions missing; review before interpreting power')
        if not all(a < b for a, b in zip(voltages, voltages[1:])):
            warnings.append('Voltage grid is not strictly increasing; review scan direction/order')
        if re.search(r'convergence\s+(failure|failed)|not\s+converged', block, re.IGNORECASE):
            warnings.append('Export contains a convergence failure message')
        runs.append({
            'run_index': len(runs) + 1, 'single_shot_number': number,
            'simulator': 'scaps-1d', 'simulator_version_reported': version,
            'calculation_started_reported': started, 'timezone': 'NOT_RECORDED_IN_EXPORT',
            'definition_file_reported': definition, 'definition_file_verified': False,
            'conditions': conditions, 'outputs': outputs,
            'curve': {'columns': columns, 'rows': rows, 'point_count': len(rows), 'value_origin': 'SIMULATED'},
            'conventions': conventions,
            'run_fingerprint': digest, 'warnings': warnings,
            'solver_convergence': 'NOT_ESTABLISHED_FROM_IV_EXPORT',
            'numerical_settings': 'NOT_RECORDED_IN_IV_EXPORT',
            'physical_validation': 'NOT_ESTABLISHED',
            'status': 'REVIEW_REQUIRED' if warnings else 'PARSED_UNVALIDATED',
        })
        if legacy or preamble is not None:
            runs[-1]['script_preamble_reported'] = preamble
    if not runs:
        raise ValueError('No SCAPS I-V runs found')
    return runs


def inspect_scaps_iv(result_path):
    """Read one explicit source under the active root; never write or calculate."""
    import hashlib
    active_root = Path(__file__).resolve().parent
    if Path.cwd().resolve() != active_root:
        raise ValueError('Run SCAPS I-V inspection from the active project root')
    path = Path(result_path).resolve(strict=True)
    relative = path.relative_to(active_root)
    if any(part.lower() in ('backup', 'backups', 'alpha', 'historical', '.git') for part in relative.parts):
        raise ValueError('Historical or backup sources are excluded')
    if path.suffix.lower() != '.iv' or not path.is_file():
        raise ValueError('Expected one explicit .iv source file inside the active root')
    with path.open('rb') as stream:
        data = stream.read(2 * 1024 * 1024 + 1)
    if len(data) > 2 * 1024 * 1024:
        raise ValueError('SCAPS I-V export exceeds the supported 2 MiB size')
    try:
        text = data.decode('utf-8-sig')
        encoding = 'utf-8-sig'
    except UnicodeDecodeError:
        text = data.decode('cp1252')
        encoding = 'cp1252'
    runs = parse_scaps_iv(text)
    sha = hashlib.sha256(data).hexdigest()
    for run in runs:
        run['run_id'] = 'SCAPS-IV-' + sha[:16] + '-' + str(run['run_index'])
    return {'schema': 'G23_SCAPS_IV_REVIEW_V1', 'status': 'IMPORTED_FOR_REVIEW_ONLY', 'scope': 'SCAPS_SAVED_IV_IMPORT',
            'source': {'path': str(path), 'sha256': sha, 'size_bytes': len(data), 'encoding': encoding},
            'run_count': len(runs), 'runs': runs, 'new_simulation_executed': False,
            'physical_validation': 'NOT_ESTABLISHED', 'source_modified': False,
            'note': 'This reads saved simulated results; it does not certify convergence or physical validity.'}




def format_scaps_iv_summary(report):
    """Human-readable review of imported values; never a readiness certificate."""
    source = report['source']
    lines = ['SCAPS SAVED I-V REVIEW', f"Source: {source['path']}",
             f"SHA-256: {source['sha256']}", f"Runs: {report['run_count']}",
             'Curve points: simulated. Solar parameters: SCAPS-derived.',
             'Physical validation and solver convergence are not established by this import.', '']
    for run in report['runs']:
        lines.extend([f"Run {run['run_index']} | Shot {run['single_shot_number']} | SCAPS {run['simulator_version_reported']}",
                      f"Started (reported; timezone unknown): {run['calculation_started_reported']}",
                      f"Definition (reported, not verified): {run['definition_file_reported']}",
                      f"Curve points: {run['curve']['point_count']}"])
        for name in ('temperature', 'incident_power', 'incident_power_si'):
            datum = run['conditions'][name]
            lines.append(f"{name}: {datum.get('reported_value_text', datum['value'])} {datum['unit']}")
        for name, datum in run['outputs'].items():
            lines.append(f"{name}: {datum.get('reported_value_text', datum['value'])} {datum['unit']}")
        lines.append(f"Review status: {run['status']}")
        lines.extend(run['warnings'])
        lines.append('')
    return '\n'.join(lines)


def _reported_interval(record, *, magnitude=False):
    value = Decimal(record['reported_value_text'].replace('D', 'E').replace('d', 'e'))
    half_unit = Decimal(5).scaleb(value.as_tuple().exponent - 1)
    low, high = value - half_unit, value + half_unit
    if not magnitude:
        return low, high
    return (Decimal(0) if low <= 0 <= high else min(abs(low), abs(high)), max(abs(low), abs(high)))


def check_scaps_summary(run):
    """Check FF and efficiency arithmetic to the resolution of the saved summary."""
    outputs = run['outputs']
    with localcontext() as ctx:
        ctx.prec = 50
        p_voltage = _reported_interval(outputs['v_mpp'], magnitude=True)
        p_current = _reported_interval(outputs['j_mpp'], magnitude=True)
        power = p_voltage[0] * p_current[0], p_voltage[1] * p_current[1]
        voc = _reported_interval(outputs['voc'], magnitude=True)
        jsc = _reported_interval(outputs['jsc'], magnitude=True)
        denominators = {
            'ff': (voc[0] * jsc[0], voc[1] * jsc[1]),
            'efficiency': _reported_interval(run['conditions']['incident_power']),
        }
        checks = {}
        for key, (minimum, maximum) in denominators.items():
            if minimum <= 0:
                checks[key] = 'UNDEFINED_AT_REPORTED_PRECISION'
                continue
            lower, upper = _reported_interval(outputs[key])
            overlaps = lower <= 100 * power[1] / minimum and upper >= 100 * power[0] / maximum
            checks[key] = 'ROUNDING_INTERVALS_OVERLAP' if overlaps else 'ARITHMETIC_MISMATCH'
    return checks


def audit_scaps_references(source_paths):
    """Compare explicit saved sources without emitting curves or source paths."""
    paths = [Path(path).resolve(strict=True) for path in source_paths]
    if not paths or len(set(paths)) != len(paths):
        raise ValueError('Select distinct saved SCAPS I-V files')
    traces = []
    curves = {}
    for index, path in enumerate(paths, start=1):
        report = inspect_scaps_iv(path)
        runs = []
        for run in report['runs']:
            curve_data = json.dumps(run['curve'], sort_keys=True, separators=(',', ':'), allow_nan=False)
            fingerprint = hashlib.sha256(curve_data.encode('utf-8')).hexdigest()
            curves.setdefault(fingerprint, []).append({'source': index, 'run': run['run_index']})
            runs.append({'index': run['run_index'], 'simulator_version_reported': run['simulator_version_reported'],
                         'point_count': run['curve']['point_count'], 'curve_sha256': fingerprint,
                         'warnings': run['warnings'],
                         'summary_arithmetic': check_scaps_summary(run)})
        traces.append({'source': index, 'sha256': report['source']['sha256'], 'runs': runs})
    return {'scope': 'SAVED_SIMULATED_RESULTS_ONLY', 'sources': traces,
            'duplicate_curve_groups': [occurrences for occurrences in curves.values() if len(occurrences) > 1],
            'unique_curves': len(curves), 'new_simulation_executed': False,
            'physical_validation': 'NOT_ESTABLISHED'}


def _scaps_bundled_exit_supported(code, binary_hash, curve_hash):
    # Corroborated locally on the unchanged 3.3.12 executable, including a quit-only control.
    return code == 0 or (
        code == 6
        and binary_hash == '7b61376cc4456ee6b567c3a727d91e504f883cee837b28c4b2b8a16a249387b7'
        and curve_hash == '2d576acc71bf044710a0ae59177a63f46d56b94b84028c76cc975073af485802'
    )


def run_scaps_bundled_reference(executable, output_root=None):
    """Execute the installed SCAPS CdTe example and keep results in the active project."""
    if platform.system() != 'Windows':
        raise ValueError('The installed SCAPS reference case requires Windows')
    root = Path(__file__).resolve().parent
    if Path.cwd().resolve() != root:
        raise ValueError('Run the SCAPS reference from the active project root')
    path = Path(executable).expanduser()
    if not path.is_absolute() or not re.fullmatch(r'scaps\d+\.exe', path.name, re.IGNORECASE):
        raise ValueError('Expected the absolute path of the installed versioned SCAPS executable')
    path = path.resolve(strict=True)
    if not path.is_file():
        raise ValueError('SCAPS executable is not a file')
    sources = {
        'executable': path,
        'definition': path.parent / 'def' / 'example CdTe.def',
        'action_list': path.parent / 'def' / 'actionlist CdTe.act',
        'spectrum': path.parent / 'spectrum' / 'AM1_5G 1 sun.spe',
        'absorption': path.parent / 'absorption' / 'CdTe.abs',
    }
    hashes = {name: hashlib.sha256(asset.read_bytes()).hexdigest() for name, asset in sources.items()}
    output = (Path(output_root) if output_root is not None else root / 'simulation_exchange').resolve()
    if not output.is_relative_to(root) or '.git' in {part.casefold() for part in output.relative_to(root).parts}:
        raise ValueError('Choose an SCAPS output directory inside the active project')
    folder = output / f'G23-SCAPS-CDTE-{uuid.uuid4().hex}'
    folder.mkdir(parents=True)
    script = folder / 'reference.script'
    result = folder / 'reference.iv'
    marker = folder / 'completed.txt'
    nonce = 10000 + uuid.uuid4().int % 90000
    with script.open('x', encoding='mbcs') as stream:
        stream.write('set quitscript.quitSCAPS\nset script_display_mode.fully_suppressed\n'
                     'set errorhandling.toscreen\nload definitionfile example CdTe.def\n'
                     'load actionlistfile actionlist CdTe.act\ncalculate singleshot\n'
                     f'save results.iv {result}\nset scriptvariable.avalue {nonce}\n'
                     f'save scriptvariables {marker}\n')
    observation = {'scope': 'BUNDLED_SIMULATED_CDTE_CASE', 'input_sha256': hashes,
                   'script_sha256': hashlib.sha256(script.read_bytes()).hexdigest(),
                   'run_directory': str(folder.relative_to(root)), 'physical_validation': 'NOT_ESTABLISHED'}
    try:
        process = subprocess.run([str(path), str(script)], cwd=folder,
                                 capture_output=True, check=False, timeout=120)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return dict(observation, status='PROCESS_UNAVAILABLE', valid=False,
                    process_error=type(exc).__name__, windows_error=getattr(exc, 'winerror', None))
    observation['exit_code'] = process.returncode
    try:
        with marker.open('rb') as stream:
            marker_bytes = stream.read(65_537)
    except FileNotFoundError:
        marker_bytes = b''
    matches = re.findall(rb'^avalue[ \t]+avalue[ \t]+([0-9]+\.[0-9]+e[+-][0-9]+)[ \t]*\r?$',
                         marker_bytes, re.MULTILINE | re.IGNORECASE)
    observation['completion_marker_verified'] = (
        0 < len(marker_bytes) <= 65_536 and len(matches) == 1 and float(matches[0]) == nonce)
    if observation['completion_marker_verified']:
        observation['completion_marker_sha256'] = hashlib.sha256(marker_bytes).hexdigest()
    if not result.is_file():
        return dict(observation, status='OUTPUT_MISSING', valid=False)
    try:
        observation['reference_audit'] = audit_scaps_references([result])
    except (ValueError, OSError) as exc:
        return dict(observation, status='OUTPUT_REJECTED', valid=False, output_error=str(exc))
    observation['input_files_unchanged'] = all(
        hashlib.sha256(asset.read_bytes()).hexdigest() == hashes[name] for name, asset in sources.items()
    )
    runs = observation['reference_audit']['sources'][0]['runs']
    verified = observation['completion_marker_verified'] and len(runs) == 1 and not runs[0]['warnings'] and all(
        value == 'ROUNDING_INTERVALS_OVERLAP' for value in runs[0]['summary_arithmetic'].values()
    ) and observation['input_files_unchanged']
    if process.returncode and not (verified and _scaps_bundled_exit_supported(
            process.returncode, hashes['executable'], runs[0]['curve_sha256'])):
        return dict(observation, status='RESULT_PARSED_PROCESS_EXIT_NONZERO', valid=False)
    status = 'RESULT_PARSED'
    if not verified:
        status = 'RESULT_REVIEW_REQUIRED'
    elif process.returncode:
        status = 'BUNDLED_NUMERICAL_RESULT_VERIFIED_NONZERO_EXIT'
    return dict(observation, status=status, valid=verified)


def launch_scaps_gui(executable):
    """Explicit GUI invocation only; no calculation or scientific import.

    Read a binary snapshot for traceability, check process names before launch,
    and keep simulator resources relative to its own installation directory.
    A PID is process evidence, not proof of a visible GUI or valid calculation.
    """
    import csv
    import hashlib
    import io
    import platform
    import subprocess

    active_root = Path(__file__).resolve().parent
    if Path.cwd().resolve() != active_root:
        raise ValueError("Run SCAPS invocation from the active project root")
    if platform.system() != "Windows":
        raise ValueError("SCAPS GUI invocation requires Windows")
    if not isinstance(executable, (str, Path)) or not str(executable).strip():
        raise ValueError("Explicit SCAPS executable path required")
    path = Path(executable).expanduser()
    if not path.is_absolute():
        raise ValueError("SCAPS executable path must be absolute")
    path = path.resolve(strict=True)
    if not re.fullmatch(r"scaps[0-9]+\.exe", path.name, re.IGNORECASE):
        raise ValueError("Expected a versioned SCAPS executable")
    if not path.is_file():
        raise ValueError("SCAPS executable is not a file")
    with path.open('rb') as stream:
        header = stream.read(2)
        if header != b'MZ':
            raise ValueError("Expected a Windows executable header")
        digest = hashlib.sha256()
        digest.update(header)
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
    snapshot = path.stat()
    process_list = subprocess.run(
        ['tasklist.exe', '/FI', f'IMAGENAME eq {path.name}', '/FO', 'CSV', '/NH'],
        capture_output=True, text=True, check=True, timeout=10,
    )
    matching = []
    for row in csv.reader(io.StringIO(process_list.stdout)):
        if row and row[0].casefold() == path.name.casefold():
            if len(row) < 2 or not row[1].isdigit():
                raise ValueError("Cannot verify existing SCAPS process listing")
            matching.append(int(row[1]))
    report = {
        'scope': 'GUI_INVOCATION_ONLY', 'active_root': str(active_root),
        'executable': str(path), 'sha256': digest.hexdigest(),
        'size_bytes': snapshot.st_size, 'simulator_version': 'NOT_VERIFIED',
        'gui_visibility': 'NOT_VERIFIED', 'simulation_execution': 'NOT_TESTED',
        'result_import': 'NOT_REQUESTED', 'physical_validation': 'NOT_ESTABLISHED',
    }
    if matching:
        report.update(status='IMAGE_NAME_ALREADY_RUNNING', process_ids=matching,
                      new_process_started=False, existing_process_path='NOT_VERIFIED')
        return report
    process = subprocess.Popen([str(path)], cwd=str(path.parent), shell=False)
    # This does not wait for simulation or manipulate the native application.
    exit_code = process.poll()
    report.update(status='PROCESS_STARTED' if exit_code is None else 'PROCESS_EXITED_EARLY',
                  process_ids=[process.pid], new_process_started=True, exit_code=exit_code)
    return report

def _main():
    import argparse
    parser = argparse.ArgumentParser(description='Simulator inventory, synthetic MATLAB benchmark and SCAPS exchange')
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument('--inventory', action='store_true')
    modes.add_argument('--launch-scaps', action='store_true')
    modes.add_argument('--inspect-scaps-iv', action='store_true')
    modes.add_argument('--check-scaps-reference', nargs='+', metavar='IV')
    modes.add_argument('--run-scaps-reference', action='store_true')
    modes.add_argument('--export-matlab', action='store_true')
    modes.add_argument('--verify-matlab', action='store_true')
    modes.add_argument('--run-matlab', action='store_true')
    parser.add_argument('--executable', action='append', default=[])
    parser.add_argument('--output-root')
    parser.add_argument('--run-id')
    parser.add_argument('--wavelength-nm', type=float)
    parser.add_argument('--request')
    parser.add_argument('--result')
    args = parser.parse_args()
    try:
        if args.inspect_scaps_iv:
            if (not args.result or args.executable or any(x is not None for x in
                    (args.output_root, args.run_id, args.wavelength_nm, args.request))):
                raise ValueError("SCAPS I-V inspection requires only --result PATH")
            result = inspect_scaps_iv(args.result)
            # Keep console output short; the API retains the complete curve.
            for run in result['runs']:
                run['curve'].pop('rows')
        elif args.check_scaps_reference:
            if args.executable or any(x is not None for x in
                    (args.output_root, args.run_id, args.wavelength_nm, args.request, args.result)):
                raise ValueError('SCAPS reference check accepts only one or more saved I-V paths')
            result = audit_scaps_references(args.check_scaps_reference)
        elif args.run_scaps_reference:
            if len(args.executable) != 1 or any(x is not None for x in
                    (args.run_id, args.wavelength_nm, args.request, args.result)):
                raise ValueError('SCAPS reference run requires --executable scaps-1d=ABSOLUTE_PATH')
            name, sep, path = args.executable[0].partition('=')
            if name != 'scaps-1d' or not sep or not path:
                raise ValueError('Use --executable scaps-1d=ABSOLUTE_PATH')
            result = run_scaps_bundled_reference(path, args.output_root)
        elif args.launch_scaps:
            if (len(args.executable) != 1 or any(x is not None for x in
                    (args.output_root, args.run_id, args.wavelength_nm, args.request, args.result))):
                raise ValueError("SCAPS invocation requires only --executable scaps-1d=ABSOLUTE_PATH")
            name, sep, path = args.executable[0].partition('=')
            if name != 'scaps-1d' or not sep or not path:
                raise ValueError("Use --executable scaps-1d=ABSOLUTE_PATH")
            result = launch_scaps_gui(path)
        elif args.inventory:
            if any(x is not None for x in (args.output_root, args.run_id, args.wavelength_nm, args.request, args.result)):
                raise ValueError('Exchange arguments require an exchange mode')
            paths = {}
            for item in args.executable:
                name, sep, path = item.partition('=')
                if not sep or name in paths:
                    raise ValueError('Use unique SIMULATOR=PATH entries')
                paths[name] = path
            result = inspect_simulator_runtimes(paths)
        elif args.export_matlab:
            if args.executable or args.request or args.result:
                raise ValueError('Unexpected arguments for export')
            result = export_matlab_request(args.output_root, args.run_id, 620 if args.wavelength_nm is None else args.wavelength_nm)
        elif args.run_matlab:
            if len(args.executable) != 1 or args.request or args.result:
                raise ValueError('MATLAB benchmark requires --executable matlab=ABSOLUTE_PATH')
            name, sep, path = args.executable[0].partition('=')
            if name != 'matlab' or not sep or not path:
                raise ValueError('Use --executable matlab=ABSOLUTE_PATH')
            result = run_matlab_benchmark(path, args.output_root, args.run_id,
                                          620 if args.wavelength_nm is None else args.wavelength_nm)
        else:
            if args.executable or args.output_root or args.run_id or args.wavelength_nm is not None or not args.request or not args.result:
                raise ValueError('Verification requires --request and --result only')
            result = import_matlab_result(args.request, args.result)
        print(json.dumps(result, indent=2, allow_nan=False))
        return 0 if result.get('valid', True) and result.get('status') != 'PROCESS_EXITED_EARLY' else 1
    except (ValueError, OSError, TypeError, OverflowError, UnicodeError, subprocess.SubprocessError) as exc:
        print(json.dumps({'status': 'ERROR', 'error': str(exc)}))
        return 1


if __name__ == '__main__':
    raise SystemExit(_main())
