# Experiments

Only planned, measured experiments are listed. Fixture experiments use isolated temp directories or `make demo` and are **not** live provider calls. Live provider statistics are taken from `runs.jsonl`.

## Fixture experiments (2026-11-26)

Automated in `tests/test_engineering_experiments.py` (12 deliberate cases) plus an isolated `film --demo` command check. Hypothesis stated before each run; all used controlled local doubles or FFmpeg fixtures.

| ID | Hypothesis | Changed variable | Result | Evidence | Decision |
| --- | --- | --- | --- | --- | --- |
| E01 | Warm cache skips generator | Second identical master keyframe call | Generator called once; `cache_hit` logged; warm path faster | `test_exp01_cold_versus_warm_cache` | Keep content-addressed cache; log `cache_hit` |
| E02 | Narration cache is per-shot | Alter S01 text only | Only S01 regenerated; S02 unchanged | `test_exp02_single_shot_narration_scope` | Keep per-shot WAV keys |
| E03 | Image-prompt change invalidates one shot | Alter S01 `image_prompt`; leave S02 | One extra FLUX stub call; S02 stayed warm | `test_exp03_single_shot_image_prompt_invalidation` | Keep prompt/seed/ref hashes in keyframe params |
| E04 | JSON key order is irrelevant | Reordered dict keys | Digests identical | `test_exp04_stable_versus_reordered_json_digest` | Keep `sort_keys=True` digests |
| E05 | Invalid storyboard fails before generation | Schema `minItems` violated | `ValidationError`; narration never called | `test_exp05_invalid_storyboard_rejected_before_generation` | Keep `load()` gate |
| E06 | Corrupt bytes bust cache | Overwrite payload, keep meta key | Regenerated once | `test_exp06_cache_corruption_detection` | Keep SHA-256 sidecar checks |
| E07 | Duck vs fixed mix is selectable | `HERITAGE_AUDIO_MIX` | Duck filter includes `sidechaincompress`; fixed uses weighted `amix` | `test_exp07_fixed_versus_ducked_audio_filters` | Default remains duck |
| E08 | Draft sizes are cheaper than full HD | Size matrices in runner | 320×180 &lt; 640×360 &lt; 1920×1080 pixel area | `test_exp08_draft_versus_full_size_matrix` | Keep `--draft` for iteration |
| E09 | Portrait and landscape do not share shot cache | Encode 320×180 vs 180×320 | Distinct filenames and encode args | `test_exp09_portrait_crop_versus_landscape_ken_burns` | Cache includes width/height |
| E10 | Adaptive duration expands long narration | Synthetic 12.2s voice vs 8s floor | Adaptive → 12.7s; fixed → 8.0s | `test_exp10_fixed_versus_adaptive_shot_duration` | Default adaptive; `HERITAGE_SHOT_DURATION=fixed` optional |
| E11 | Cloudflare account IDs are scrubbed | Log string containing account + token | Both replaced with `[redacted]` | `test_exp11_secret_scrubbing_includes_cloudflare_account` | Scrub `CF_ACCOUNT_ID` |
| E12 | Cache meta writes are atomic JSON | Normal cached write | Valid JSON sidecar; no leftover `*.tmp` | `test_exp12_atomic_meta_write_survives_as_json` | Keep replace-based meta writes |

### Isolated command verification (fixture)

| Check | Result |
| --- | --- |
| `python -m pipeline.runner` validate path via `load()` | 9 shots valid |
| `check-ffmpeg` filters | `drawtext`, `subtitles`, `sidechaincompress`, `loudnorm`, `zoompan` present |
| `film --demo` | exit 0 in **10.32s**; finals `demo/outputs/final/320x180.mp4` and `180x320.mp4`; **38** `ok` rows in `demo/runs.jsonl` |
| Ken Burns encode timing (local, no providers) | draft 640×360 **0.087s** vs full 1920×1080 **0.187s** for a 2s clip |

## Live provider observations (from `runs.jsonl`, not re-run)

These are historical production-path measurements already logged. They are **not** new live calls for this documentation pass.

| Change | Observation | Evidence |
| --- | --- | --- |
| TTS pacing + 429 handling | Free-tier pressure reduced; delays logged | `FAILURES.md`; 20 `rate_limited` rows |
| Kore → Despina + `gemini-3.8-flash-tts` | Final narration voice Despina on all nine shots | Narration `ok` rows; audio cache |
| Pro TTS | Unusable on free tier (huge `retryDelay`) | Pro `rate_limited` row |
| Daily TTS quota | Blocked mid-batch until new key | `FAILURES.md` |
| S08 over-long take | 35.16s → one-take style → 5.18s | `FAILURES.md`; ffprobe |
| Motion imports | Finals used `wan-import` S01–S09 | Shot `ok` rows |
| Music | `procedural-original-score` | Music `ok` rows |

## Fixture suite status

`python -m pytest -q` on 2026-11-26 after engineering fixes: **44 passed**.
