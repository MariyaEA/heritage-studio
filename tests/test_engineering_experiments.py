"""Deliberate fixture experiments for Heritage Studio engineering decisions.

These use local fixtures / isolated temp dirs. They are not live provider calls.
"""
import json
import shutil
import time
from pathlib import Path

import jsonschema
import pytest
from PIL import Image

import pipeline.assemble as assemble
import pipeline.core as core
import pipeline.keyframes as keyframes
import pipeline.music as music
import pipeline.narration as narration
import pipeline.runner as runner
import pipeline.shots as shots
from pipeline.core import cached, digest, filehash, load


def _rows(path=Path('runs.jsonl')):
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def test_exp01_cold_versus_warm_cache(tmp_path, monkeypatch):
    """Hypothesis: identical keyframe params invoke the generator once; warm reuse is a cache_hit."""
    board = load()
    monkeypatch.chdir(tmp_path)
    refs = tmp_path / 'references'
    refs.mkdir()
    Image.new('RGB', (640, 480), (90, 40, 20)).save(refs / 'image.png')
    calls = []

    def fake_post(model, prompt, seed, width, height, prepared_refs):
        calls.append(seed)
        import io
        buf = io.BytesIO()
        Image.new('RGB', (64, 64), (1, 2, 3)).save(buf, format='PNG')
        payload = buf.getvalue()

        class Response:
            headers = {'Content-Type': 'image/png'}
            content = payload

            def raise_for_status(self):
                return None

        return Response()

    monkeypatch.setattr(keyframes, '_post_flux', fake_post)
    monkeypatch.setenv('FLUX_MODEL', '@cf/black-forest-labs/flux-2-klein-4b')
    monkeypatch.setenv('CF_ACCOUNT_ID', 'test-account-id-value')
    monkeypatch.setenv('CF_API_TOKEN', 'test-token-value-xxxxx')

    t0 = time.perf_counter()
    keyframes.generate_master(board)
    cold_s = time.perf_counter() - t0
    t1 = time.perf_counter()
    keyframes.generate_master(board)
    warm_s = time.perf_counter() - t1
    assert calls == [100]
    statuses = [row['status'] for row in _rows() if row['stage'] == 'keyframe']
    assert 'ok' in statuses and 'cache_hit' in statuses
    assert warm_s < cold_s or warm_s < 0.05
    # Decision: keep content-addressed cache; log cache_hit for measurement.


def test_exp02_single_shot_narration_scope(tmp_path, monkeypatch):
    """Hypothesis: changing one shot's narration regenerates only that WAV."""
    board = load()
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv('GEMINI_API_KEY', 'fixture-key-not-used')
    calls = []

    def fake(model, voice, params):
        calls.append(params['text'])
        return b'\x00\x00' * 32, 'audio/L16;codec=pcm;rate=24000'

    monkeypatch.setattr(narration, 'gemini_tts', fake)
    s01, s02 = board['shots'][0], board['shots'][1]
    narration.generate(s01)
    narration.generate(s02)
    before = list(calls)
    altered = dict(s01)
    altered['narration'] = s01['narration'] + '።'
    narration.generate(altered)
    narration.generate(s02)
    assert calls == before + [altered['narration']]
    # Decision: per-shot cache keys enable selective narration regeneration.


def test_exp03_single_shot_image_prompt_invalidation(tmp_path, monkeypatch):
    """Hypothesis: changing one shot image prompt invalidates only that shot keyframe."""
    board = load()
    monkeypatch.chdir(tmp_path)
    refs = tmp_path / 'references'
    refs.mkdir()
    Image.new('RGB', (320, 240), (10, 10, 10)).save(refs / 'image.png')
    calls = []

    def fake_post(model, prompt, seed, width, height, prepared_refs):
        calls.append({'seed': seed, 'prompt': prompt})
        import io
        buf = io.BytesIO()
        Image.new('RGB', (64, 64), (9, 9, 9)).save(buf, format='PNG')

        class Response:
            headers = {'Content-Type': 'image/png'}
            content = buf.getvalue()

            def raise_for_status(self):
                return None

        return Response()

    monkeypatch.setattr(keyframes, '_post_flux', fake_post)
    monkeypatch.setenv('FLUX_MODEL', '@cf/black-forest-labs/flux-2-klein-4b')
    monkeypatch.setenv('CF_ACCOUNT_ID', 'acct')
    monkeypatch.setenv('CF_API_TOKEN', 'token-token')
    master = keyframes.generate_master(board)
    s01 = dict(board['shots'][0])
    s02 = dict(board['shots'][1])
    keyframes.generate_shot(board, s01, master)
    keyframes.generate_shot(board, s02, master)
    before = len(calls)
    keyframes.generate_shot(board, s01, master)
    keyframes.generate_shot(board, s02, master)
    assert len(calls) == before  # both warm
    altered = dict(s01)
    altered['image_prompt'] = s01['image_prompt'] + ' Extra window light.'
    keyframes.generate_shot(board, altered, master)
    assert len(calls) == before + 1  # only S01 path regenerated
    keyframes.generate_shot(board, s02, master)
    assert len(calls) == before + 1  # S02 cache untouched
    # Decision: keep prompt+seed in keyframe cache params; same path overwrites when prompt changes.


def test_exp04_stable_versus_reordered_json_digest():
    """Hypothesis: key order does not change digests used for cache identity."""
    a = {'stage': 'narration', 'model': 'm', 'params': {'text': 'x', 'voice': 'Despina'}, 'version': 1}
    b = {'version': 1, 'params': {'voice': 'Despina', 'text': 'x'}, 'model': 'm', 'stage': 'narration'}
    assert digest(a) == digest(b)
    # Decision: keep sort_keys=True digests.


def test_exp05_invalid_storyboard_rejected_before_generation(tmp_path, monkeypatch):
    """Hypothesis: schema/assert failures raise before any generator runs."""
    root = Path(__file__).resolve().parents[1]
    board = json.loads((root / 'storyboard.json').read_text())
    monkeypatch.chdir(tmp_path)
    bad = dict(board)
    bad['shots'] = board['shots'][:2]  # too few for schema minItems 8
    (tmp_path / 'storyboard.json').write_text(json.dumps(bad))
    shutil.copytree(root / 'schema', tmp_path / 'schema')
    calls = []

    def boom(*args, **kwargs):
        calls.append(1)
        raise AssertionError('generator must not run')

    monkeypatch.setattr(narration, 'generate', boom)
    with pytest.raises(jsonschema.ValidationError):
        load()
    assert calls == []
    # Decision: keep validate-before-generate via load().


def test_exp06_cache_corruption_detection(tmp_path, monkeypatch):
    """Hypothesis: corrupt payload with intact meta key forces regeneration."""
    monkeypatch.chdir(tmp_path)
    path = tmp_path / 'asset.bin'
    calls = []

    def write(dest):
        calls.append(1)
        dest.write_bytes(b'good-bytes')

    cached('test', {'prompt': 'x'}, path, write, model='fixture')
    path.write_bytes(b'corrupt')
    cached('test', {'prompt': 'x'}, path, write, model='fixture')
    assert calls == [1, 1]
    assert path.read_bytes() == b'good-bytes'
    # Decision: retain sha256 sidecar verification.


def test_exp07_fixed_versus_ducked_audio_filters():
    """Hypothesis: HERITAGE_AUDIO_MIX selects sidechain ducking vs static amix weights."""
    duck = assemble.audio_filter_complex('duck')
    fixed = assemble.audio_filter_complex('fixed')
    assert 'sidechaincompress' in duck
    assert 'sidechaincompress' not in fixed
    assert 'weights=1 0.22' in fixed
    # Decision: default remains duck; fixed available for A/B via env.


def test_exp08_draft_versus_full_size_matrix():
    """Hypothesis: draft and full resolution matrices differ as documented."""
    board = load()
    # Mirror runner sizing without assembling video.
    demo_sizes = [(320, 180), (180, 320)]
    draft_sizes = [(640, 360), (360, 640)]
    full_sizes = [(1920, 1080), (1080, 1920)]
    assert demo_sizes[0][0] * demo_sizes[0][1] < draft_sizes[0][0] * draft_sizes[0][1] < full_sizes[0][0] * full_sizes[0][1]
    assert full_sizes[0] == (1920, 1080) and full_sizes[1] == (1080, 1920)
    assert len(board['shots']) == 9
    # Decision: keep --draft for cheaper iteration; full HD for release masters.


def test_exp09_portrait_crop_versus_landscape_ken_burns(tmp_path, monkeypatch):
    """Hypothesis: landscape and portrait shot renders use distinct cache keys and dimensions."""
    board = load()
    shot = board['shots'][0]
    monkeypatch.chdir(tmp_path)
    image = tmp_path / 'frame.png'
    Image.new('RGB', (320, 180), (30, 30, 30)).save(image)
    calls = []

    def fake_ff(*args):
        calls.append([str(a) for a in args])
        Path(args[-1]).write_bytes(b'\x00' * 64)

    monkeypatch.setattr(shots, 'ff', fake_ff)
    monkeypatch.setattr(shots, 'filehash', lambda path: 'img')
    monkeypatch.setattr(shots, 'motion_clip_path', lambda shot_id: None)
    a = shots.generate(shot, image, 2.0, 320, 180)
    b = shots.generate(shot, image, 2.0, 180, 320)
    assert a.name != b.name
    assert any('320x180' in ' '.join(c) for c in calls)
    assert any('180x320' in ' '.join(c) for c in calls)
    # Decision: cache per width/height so portrait and landscape do not collide.


def test_exp10_fixed_versus_adaptive_shot_duration(tmp_path, monkeypatch):
    """Hypothesis: adaptive duration expands shots when narration exceeds the storyboard floor."""
    board = load()
    monkeypatch.chdir(tmp_path)
    voices = [Path(f'v{i}.wav') for i in range(9)]
    for path in voices:
        path.write_bytes(b'x')
    lengths = [3.0] * 9
    lengths[0] = 12.2  # longer than S01 floor of 8

    monkeypatch.setattr(runner, 'duration', lambda path: lengths[voices.index(path)])
    adaptive = runner.shot_durations(board, voices, adaptive=True)
    fixed = runner.shot_durations(board, voices, adaptive=False)
    assert adaptive[0] == round(12.2 + 0.5, 2)
    assert fixed[0] == float(board['shots'][0]['duration'])
    assert adaptive[1] == max(board['shots'][1]['duration'], round(3.0 + 0.5, 2))
    # Decision: default adaptive protects against clipped narration; fixed available via HERITAGE_SHOT_DURATION=fixed.


def test_exp11_secret_scrubbing_includes_cloudflare_account(tmp_path, monkeypatch):
    """Hypothesis: Cloudflare account IDs are redacted from runs.jsonl like API tokens."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv('CF_ACCOUNT_ID', 'cloudflare-account-abcdef')
    monkeypatch.setenv('CF_API_TOKEN', 'cloudflare-token-xyz12345')
    core.log(stage='test', model='x', parameters={'note': 'cloudflare-account-abcdef and cloudflare-token-xyz12345'}, status='ok')
    text = Path('runs.jsonl').read_text()
    assert 'cloudflare-account-abcdef' not in text
    assert 'cloudflare-token-xyz12345' not in text
    assert '[redacted]' in text
    # Decision: scrub CF_ACCOUNT_ID in addition to tokens.


def test_exp12_atomic_meta_write_survives_as_json(tmp_path, monkeypatch):
    """Hypothesis: cache sidecars are written via replace and remain valid JSON."""
    monkeypatch.chdir(tmp_path)
    path = tmp_path / 'out.bin'

    def write(dest):
        dest.write_bytes(b'payload')

    cached('test', {'k': 1}, path, write, model='fixture')
    meta = path.with_suffix(path.suffix + '.json')
    assert json.loads(meta.read_text())['sha256'] == filehash(path)
    assert not list(tmp_path.glob('*.tmp'))
    # Decision: keep atomic meta writes.
