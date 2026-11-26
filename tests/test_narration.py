import json
from pathlib import Path

import pytest
from google.genai.errors import ClientError

import pipeline.core as core
import pipeline.narration as narration
from pipeline.core import (
    GEMINI_MAX_ATTEMPTS,
    GEMINI_RETRY_FALLBACK_SECONDS,
    GEMINI_RETRY_MAX_SECONDS,
    gemini_request_interval_seconds,
    gemini_retry_delay_seconds,
    is_gemini_rate_limit,
    is_permanent_gemini_error,
    log,
    reset_gemini_request_clock,
)

SECRET = 'super-secret-gemini-key'
PCM = b'\x00\x00' * 32
STYLE = narration.DEFAULT_TTS_STYLE

def _fake_tts_bytes(model, voice, params):
    return PCM, 'audio/L16;codec=pcm;rate=24000'


class Pace:
    def __init__(self):
        self.sleeps = []
        self.clock = 0.0


@pytest.fixture
def pace(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv('GEMINI_API_KEY', SECRET)
    monkeypatch.setenv('GEMINI_TTS_MODEL', 'gemini-2.5-flash-preview-tts')
    monkeypatch.setenv('GEMINI_VOICE', 'Kore')
    monkeypatch.delenv('GEMINI_REQUEST_INTERVAL_SECONDS', raising=False)
    reset_gemini_request_clock()
    state = Pace()

    def monotonic():
        return state.clock

    def sleep(seconds):
        seconds = float(seconds)
        state.sleeps.append(seconds)
        state.clock += seconds

    monkeypatch.setattr(core.time, 'monotonic', monotonic)
    monkeypatch.setattr(core.time, 'sleep', sleep)
    yield state
    log_path = Path('runs.jsonl')
    if log_path.exists():
        assert SECRET not in log_path.read_text()
    reset_gemini_request_clock()


def shot(sid, text):
    return {'id': sid, 'narration': text}


def rows():
    path = Path('runs.jsonl')
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def quota_error(delay=None, message=None, retry_after=None):
    body = {'error': {'code': 429, 'status': 'RESOURCE_EXHAUSTED', 'message': message or 'You exceeded your current quota.'}}
    if delay is not None:
        body['error']['details'] = [{'@type': 'type.googleapis.com/google.rpc.RetryInfo', 'retryDelay': delay}]
    response = None
    if retry_after is not None:
        response = type('Response', (), {'headers': {'Retry-After': retry_after}})()
    return ClientError(429, body, response)


def test_interval_defaults_to_22_seconds(pace):
    assert gemini_request_interval_seconds() == 22
    assert GEMINI_RETRY_FALLBACK_SECONDS == 65
    assert GEMINI_MAX_ATTEMPTS == 5


def test_invalid_interval_falls_back_to_default(pace, monkeypatch):
    monkeypatch.setenv('GEMINI_REQUEST_INTERVAL_SECONDS', 'fast')
    assert gemini_request_interval_seconds() == 22
    monkeypatch.setenv('GEMINI_REQUEST_INTERVAL_SECONDS', '-3')
    assert gemini_request_interval_seconds() == 22
    monkeypatch.setenv('GEMINI_REQUEST_INTERVAL_SECONDS', '   ')
    assert gemini_request_interval_seconds() == 22


def test_requests_are_spaced_by_configured_interval(pace, monkeypatch):
    monkeypatch.setenv('GEMINI_REQUEST_INTERVAL_SECONDS', '9')
    times = []

    def fake(model, voice, params):
        times.append(pace.clock)
        return PCM, 'audio/L16;codec=pcm;rate=24000'

    monkeypatch.setattr(narration, 'gemini_tts', fake)
    narration.generate(shot('S01', 'one'))
    narration.generate(shot('S02', 'two'))
    narration.generate(shot('S03', 'three'))
    assert times == [0, 9, 18]
    assert pace.sleeps == [9, 9]
    assert [row['status'] for row in rows()] == ['ok', 'ok', 'ok']
    assert [row['attempt'] for row in rows()] == [1, 1, 1]


def test_cache_hit_does_not_call_api_or_wait(pace, monkeypatch):
    monkeypatch.setenv('GEMINI_REQUEST_INTERVAL_SECONDS', '22')
    calls = []

    def fake(model, voice, params):
        calls.append(params['text'])
        return PCM, 'audio/L16;codec=pcm;rate=24000'

    monkeypatch.setattr(narration, 'gemini_tts', fake)
    first = narration.generate(shot('S01', 'same'))
    original = first.read_bytes()
    meta = Path('outputs/audio/S01.wav.json').read_text()
    pace.sleeps.clear()
    monkeypatch.setenv('GEMINI_REQUEST_INTERVAL_SECONDS', '40')
    second = narration.generate(shot('S01', 'same'))
    assert calls == ['same']
    assert pace.sleeps == []
    assert second.read_bytes() == original
    assert Path('outputs/audio/S01.wav.json').read_text() == meta
    narration.generate(shot('S02', 'next'))
    assert calls == ['same', 'next']
    assert pace.sleeps == [40]


def test_corrupt_cached_audio_is_regenerated(pace, monkeypatch):
    calls = []

    def fake(model, voice, params):
        calls.append(1)
        return PCM, 'audio/L16;codec=pcm;rate=24000'

    monkeypatch.setattr(narration, 'gemini_tts', fake)
    path = narration.generate(shot('S01', 'same'))
    path.write_bytes(b'corrupt-audio-bytes')
    narration.generate(shot('S01', 'same'))
    assert calls == [1, 1]
    assert path.read_bytes() != b'corrupt-audio-bytes'


def test_provider_retry_delay_is_honored_and_then_request_succeeds(pace, monkeypatch):
    monkeypatch.setenv('GEMINI_REQUEST_INTERVAL_SECONDS', '22')
    calls = []

    def fake(model, voice, params):
        calls.append(pace.clock)
        if len(calls) == 1:
            raise quota_error(delay='59s', message='Please retry in 59.2s.')
        return PCM, 'audio/L16;codec=pcm;rate=24000'

    monkeypatch.setattr(narration, 'gemini_tts', fake)
    path = narration.generate(shot('S07', 'line'))
    assert calls == [0, 59]
    assert pace.sleeps == [59]
    assert path.exists() and path.stat().st_size > 0
    logged = rows()
    assert logged[0]['status'] == 'rate_limited'
    assert logged[0]['error'] == 'RESOURCE_EXHAUSTED'
    assert logged[0]['http_status'] == 429
    assert logged[0]['attempt'] == 1
    assert logged[0]['retry_delay_s'] == 59
    assert logged[1]['status'] == 'ok'
    assert logged[1]['attempt'] == 2
    assert 'api_key' not in logged[0]['parameters']
    assert logged[1]['parameters']['text'] == 'line'


def test_missing_retry_delay_uses_65_second_fallback(pace, monkeypatch):
    monkeypatch.setenv('GEMINI_REQUEST_INTERVAL_SECONDS', '0')
    calls = []

    def fake(model, voice, params):
        calls.append(1)
        if len(calls) == 1:
            raise quota_error()
        return PCM, 'audio/L16;codec=pcm;rate=24000'

    monkeypatch.setattr(narration, 'gemini_tts', fake)
    narration.generate(shot('S08', 'line'))
    assert calls == [1, 1]
    assert pace.sleeps == [65]
    assert rows()[0]['retry_delay_s'] == 65


def test_absurd_provider_retry_delay_is_capped():
    assert gemini_retry_delay_seconds(quota_error(delay='72830s')) == GEMINI_RETRY_MAX_SECONDS
    assert GEMINI_RETRY_MAX_SECONDS == 120


def test_retry_after_header_and_duration_object():
    response = type('Response', (), {'headers': {'Retry-After': '58'}})()
    header = ClientError(429, {'error': {'code': 429, 'status': 'RESOURCE_EXHAUSTED', 'message': 'quota'}}, response)
    assert gemini_retry_delay_seconds(header) == 58

    class DurationError(Exception):
        code = 429
        status = 'RESOURCE_EXHAUSTED'
        message = 'quota'
        details = {'retryDelay': {'seconds': 59, 'nanos': 200_000_000}}

    assert gemini_retry_delay_seconds(DurationError()) == pytest.approx(59.2)
    message_only = ClientError(429, {'error': {'code': 429, 'status': 'RESOURCE_EXHAUSTED', 'message': 'Please retry in 59.2s.'}})
    assert gemini_retry_delay_seconds(message_only) == 59.2
    structured = quota_error(delay='59s', message='Please retry in 59.2s.')
    assert gemini_retry_delay_seconds(structured) == 59
    assert is_gemini_rate_limit(structured)
    assert not is_permanent_gemini_error(structured)


def test_rate_limit_retries_are_bounded(pace, monkeypatch):
    monkeypatch.setenv('GEMINI_REQUEST_INTERVAL_SECONDS', '0')
    calls = []

    def fake(model, voice, params):
        calls.append(pace.clock)
        raise quota_error()

    monkeypatch.setattr(narration, 'gemini_tts', fake)
    with pytest.raises(ClientError):
        narration.generate(shot('S08', 'line'))
    assert len(calls) == GEMINI_MAX_ATTEMPTS
    assert pace.sleeps == [65] * (GEMINI_MAX_ATTEMPTS - 1)
    assert calls == [65 * index for index in range(GEMINI_MAX_ATTEMPTS)]
    logged = rows()
    assert [row['attempt'] for row in logged] == [1, 2, 3, 4, 5]
    assert all(row['status'] == 'rate_limited' for row in logged)
    assert logged[-1]['retries_exhausted'] is True
    assert not Path('outputs/audio/S08.wav').exists()


def test_authentication_and_invalid_model_are_not_retried(pace, monkeypatch):
    monkeypatch.setenv('GEMINI_REQUEST_INTERVAL_SECONDS', '0')
    auth = ClientError(401, {'error': {'code': 401, 'message': f'API key not valid {SECRET}', 'status': 'UNAUTHENTICATED'}})
    invalid_key = ClientError(400, {'error': {'code': 400, 'message': 'API key not valid. Please pass a valid API key.', 'status': 'INVALID_ARGUMENT'}})
    missing_model = ClientError(404, {'error': {'code': 404, 'message': 'models/gemini-2.5-flash-preview-tts is not found', 'status': 'NOT_FOUND'}})
    bad_model = ClientError(400, {'error': {'code': 400, 'message': 'model is not found or not supported', 'status': 'INVALID_ARGUMENT'}})
    server = ClientError(500, {'error': {'code': 500, 'message': 'internal', 'status': 'INTERNAL'}})
    for error in (auth, invalid_key, missing_model, bad_model):
        assert is_permanent_gemini_error(error)
        assert not is_gemini_rate_limit(error)
    assert not is_permanent_gemini_error(server)
    assert not is_gemini_rate_limit(server)

    calls = []

    def fake(model, voice, params):
        calls.append(params['text'])
        mapping = {
            'auth': auth,
            'key': invalid_key,
            'missing-model': missing_model,
            'bad-model': bad_model,
            'server': server,
            'runtime': RuntimeError('connection reset'),
        }
        raise mapping[params['text']]

    monkeypatch.setattr(narration, 'gemini_tts', fake)
    for text, error_type in (
        ('auth', ClientError),
        ('key', ClientError),
        ('missing-model', ClientError),
        ('bad-model', ClientError),
        ('server', ClientError),
        ('runtime', RuntimeError),
    ):
        with pytest.raises(error_type):
            narration.generate(shot(text, text))
    assert calls == ['auth', 'key', 'missing-model', 'bad-model', 'server', 'runtime']
    assert pace.sleeps == []
    assert not any(row['status'] == 'rate_limited' for row in rows())


def test_failed_shot_preserves_existing_audio(pace, monkeypatch):
    monkeypatch.setenv('GEMINI_REQUEST_INTERVAL_SECONDS', '0')
    calls = []

    def fake(model, voice, params):
        calls.append(params['text'])
        return PCM, 'audio/L16;codec=pcm;rate=24000'

    monkeypatch.setattr(narration, 'gemini_tts', fake)
    kept = narration.generate(shot('S01', 'finished'))
    original = kept.read_bytes()
    target = Path('outputs/audio/S08.wav')
    target.write_bytes(b'already-generated-audio')

    def limited(model, voice, params):
        calls.append(params['text'])
        raise quota_error(delay='59s')

    monkeypatch.setattr(narration, 'gemini_tts', limited)
    with pytest.raises(ClientError):
        narration.generate(shot('S08', 'missing'))
    assert kept.read_bytes() == original
    assert target.read_bytes() == b'already-generated-audio'
    assert not Path('outputs/audio/S08.tmp.wav').exists()
    assert calls[0] == 'finished'
    assert calls[1:] == ['missing'] * GEMINI_MAX_ATTEMPTS


def test_prompt_voice_and_model_defaults_are_unchanged(pace, monkeypatch):
    monkeypatch.delenv('GEMINI_TTS_MODEL', raising=False)
    monkeypatch.delenv('GEMINI_VOICE', raising=False)
    monkeypatch.delenv('GEMINI_TTS_STYLE', raising=False)
    seen = {}

    def fake(model, voice, params):
        seen['model'] = model
        seen['voice'] = voice
        seen['params'] = params
        return PCM, 'audio/L16;codec=pcm;rate=24000'

    monkeypatch.setattr(narration, 'gemini_tts', fake)
    narration.generate(shot('S01', 'በኛ ቤት'))
    assert seen['model'] == 'gemini-3.8-flash-tts'
    assert seen['voice'] == 'Despina'
    assert seen['params'] == {'text': 'በኛ ቤት', 'voice': 'Despina', 'style': STYLE}
    assert 'Amharic pronunciation' in STYLE
    assert 'warm' in STYLE.lower()


def test_log_redacts_credentials(pace):
    log(stage='narration', parameters={'text': 'hello', 'api_key': SECRET}, error=f'prefix {SECRET} suffix')
    text = Path('runs.jsonl').read_text()
    assert SECRET not in text
    assert '[redacted]' in text
    assert 'hello' in text


def test_missing_api_key_is_not_retried(pace, monkeypatch):
    monkeypatch.delenv('GEMINI_API_KEY', raising=False)
    assert 'GEMINI_API_KEY' not in __import__('os').environ
    with pytest.raises(KeyError):
        narration.generate(shot('S01', 'line'))
    logged = rows()
    assert len(logged) == 1
    assert logged[0]['status'] == 'error'
    assert logged[0]['error'] == 'KeyError'
    assert logged[0]['attempt'] == 1
    assert pace.sleeps == []


def test_demo_does_not_call_gemini(pace, monkeypatch):
    called = []
    monkeypatch.setattr(narration, 'gemini_tts', lambda *args, **kwargs: called.append(1))

    def fake_ff(*args):
        Path(args[-1]).write_bytes(b'RIFF-demo-silence')

    monkeypatch.setattr(narration, 'ff', fake_ff)
    narration.generate(shot('S01', 'demo line'), demo=True)
    assert called == []
    assert pace.sleeps == []
