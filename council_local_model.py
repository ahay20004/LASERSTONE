"""Explicit, synthetic-only acceptance for an installed Ollama model."""

from hashlib import sha256
from http.client import HTTPConnection, HTTPException
import json
import re

LOOPBACK = '127.0.0.1'
PORT = 11434
MAX_RESPONSE = 128 * 1024
PROMPTS = (
    'Synthetic exercise. A fictional record has counts 6 and 3. Reply with JSON containing ratio, the first count divided by the second.',
    'Use the same two fictional counts. Reply with JSON containing sum, the two counts added together.',
)


def _request(method, path, payload=None):
    connection = HTTPConnection(LOOPBACK, PORT, timeout=12)
    try:
        encoded = json.dumps(payload).encode('utf-8') if payload is not None else None
        connection.request(method, path, body=encoded, headers={'Content-Type': 'application/json'})
        response = connection.getresponse()
        if response.status != 200:
            raise ValueError('Local model request rejected')
        data = response.read(MAX_RESPONSE + 1)
    finally:
        connection.close()
    if len(data) > MAX_RESPONSE:
        raise ValueError('Local model response exceeded its size limit')
    parsed = json.loads(data)
    if not isinstance(parsed, dict):
        raise ValueError('Invalid local model response')
    return parsed


def _available_digest(model, models):
    if not isinstance(models, list):
        raise ValueError('Invalid local model inventory')
    matching = [row for row in models if isinstance(row, dict) and row.get('model') == model]
    if len(matching) != 1:
        return None
    entry = matching[0]
    digest = entry.get('digest', '')
    details = entry.get('details')
    if (not isinstance(details, dict) or details.get('format') != 'gguf'
            or 'cloud' in model.casefold() or 'cloud' in str(details.get('family')).casefold()
            or entry.get('remote_host') or entry.get('remote_model')
            or type(entry.get('size')) is not int or entry['size'] <= 0
            or not isinstance(digest, str) or not re.fullmatch(r'[a-f0-9]{64}', digest)):
        return None
    return digest


def test_synthetic_dialogue(model):
    """Send only fixed synthetic turns, with no API for user or research input."""
    if not isinstance(model, str) or not re.fullmatch(r'[A-Za-z0-9_.-]+(?::[A-Za-z0-9_.-]+)?', model):
        raise ValueError('Select an exact installed model tag')
    result = {'scope': 'SYNTHETIC_LOCAL_MODEL_ACCEPTANCE', 'provider': 'OLLAMA_LOOPBACK',
              'research_data_sent': False, 'outbound_destination': LOOPBACK,
              'owner_authenticated': False, 'scientific_validation': False,
              'execution_authorized': False, 'turns': []}
    try:
        model_digest = _available_digest(model, _request('GET', '/api/tags').get('models'))
        if model_digest is None:
            return dict(result, status='NO_ELIGIBLE_INSTALLED_MODEL')
        result['model_sha256_reported'] = model_digest
        for index, prompt in enumerate(PROMPTS):
            messages = [{'role': 'user', 'content': PROMPTS[0]}]
            if index:
                # Use a fixed synthetic assistant turn. Do not forward untrusted model text.
                messages.extend(({'role': 'assistant', 'content': '{"ratio":2}'},
                                 {'role': 'user', 'content': prompt}))
            payload = {'model': model, 'messages': messages, 'stream': False, 'format': 'json',
                       'options': {'temperature': 0, 'num_predict': 128}}
            answer = _request('POST', '/api/chat', payload)
            reply = answer.get('message')
            if (answer.get('model') != model or answer.get('done') is not True
                    or not isinstance(reply, dict) or reply.get('role') != 'assistant'
                    or not isinstance(reply.get('content'), str)):
                raise ValueError('Unverified completion from the local model')
            content = reply['content']
            expected = {'ratio': 2} if index == 0 else {'sum': 9}
            parsed = json.loads(content)
            passed = (isinstance(parsed, dict) and set(parsed) == set(expected)
                      and all(type(parsed[key]) in (int, float) and parsed[key] == value
                              for key, value in expected.items()))
            result['turns'].append({'turn': index + 1, 'request_sha256': sha256(
                json.dumps(payload, sort_keys=True).encode('utf-8')).hexdigest(),
                'response_sha256': sha256(content.encode('utf-8')).hexdigest(), 'expected_result': passed})
            if not passed:
                return dict(result, status='SYNTHETIC_CHECK_FAILED')
        return dict(result, status='SYNTHETIC_DIALOGUE_PASSED')
    except (OSError, HTTPException):
        return dict(result, status='LOCAL_MODEL_SERVICE_UNAVAILABLE')
    except ValueError:
        return dict(result, status='LOCAL_MODEL_RESPONSE_UNVERIFIED')
