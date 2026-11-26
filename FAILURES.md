# Failure journal

## 2026-11-26 — Gemini TTS HTTP 429 (`gemini-2.5-flash-preview-tts`, Kore)

**Symptoms.** `make radio` validated the storyboard then stalled on narration. HTTP 429 `RESOURCE_EXHAUSTED` with provider retry delay ~59s. Early log rows showed only `error: "ClientError"` without status/delay. S01–S06 succeeded ~5–6s apart; S07 failed once then succeeded; S08 failed three times with 1s/2s `cached()` backoff (shorter than provider delay); S09 not requested.

**Attempts.** Generic `cached()` retries; then dedicated Gemini pacing.

**Root cause.** Free-tier request rate exceeded; retry sleep shorter than provider guidance.

**Resolution (verified in tests + later runs).**

- `GEMINI_REQUEST_INTERVAL_SECONDS` default **22**; waits only before real Gemini calls
- HTTP 429 retries up to **5** times, honoring provider delay when present, else **65s**, capped at **120s**
- Auth / invalid-model errors are not retried
- Rate-limit rows log attempt, HTTP status, retry delay; credentials redacted

**Evidence.** `runs.jsonl` `rate_limited` rows; `tests/test_narration.py`.

A separate `KeyError` at `08:28:02Z` is an earlier narration bug, not this quota failure.

## 2026-11-26 — Pro TTS unpaid / unavailable (`gemini-2.5-pro-preview-tts`)

**Symptoms.** 429 with multi-hour `retryDelay` (~72830s) when requesting Pro TTS with Despina.

**Root cause.** Pro TTS not usable on the free tier for this project.

**Resolution.** Cap retry sleeps at 120s; default model `gemini-3.8-flash-tts`.

**Evidence.** Pro `rate_limited` row in `runs.jsonl`; unit test for delay cap.

## 2026-11-26 — Gemini 3.8 Flash TTS daily free-tier exhaustion

**Symptoms.** Mid-batch 429 stating free-tier generate_content/day exceeded (observed text: 10/day) with ~19h retry window. S01–S06 completed; S07–S09 blocked.

**Root cause.** Daily free-tier quota for `gemini-3.8-flash-tts`.

**Resolution.** Replacement `GEMINI_API_KEY` in local `.env` (never committed); completed remaining shots.

**Evidence.** Terminal/API message summarized here; subsequent Despina `ok` rows for S07–S09.

## 2026-11-26 — S08 over-long narration after Despina regeneration

**Symptoms.** S08 WAV **35.16s** → timeline **102.87s** → assemble guard `≤90s` failed. Approved Amharic text unchanged.

**Attempts.** Regenerate S08 with an extra one-take / no-repeat style constraint.

**Resolution.** S08 **5.18s**; finals **75.208333s** (ffprobe). S08 cache key includes that extended style; default style alone would miss cache.

**Evidence.** `runs.jsonl`; `outputs/audio/S08.wav`; final ffprobe.

## Motion / music (fallbacks, not outages)

Missing `imports/wan/{id}.mp4` → **ffmpeg-ken-burns**. Missing `imports/score.wav` → **procedural-original-score**. Logged explicitly; not Wan 2.2 / ACE-Step API failures.

## Engineering hardening (2026-11-26, no production media regen)

**Symptoms addressed.** Score-import path printed “ACE-Step” whenever `imports/score.wav` existed (attribution risk). Cache meta writes were non-atomic. Cloudflare account IDs were not scrubbed from logs.

**Resolution.** Honest `score-import` labeling; atomic meta replace; scrub `CF_ACCOUNT_ID`; optional `HERITAGE_AUDIO_MIX` / `HERITAGE_SHOT_DURATION`; `cache_hit` logging for measurable warm reuse.

**Evidence.** `tests/test_engineering_experiments.py`; full suite **44 passed**.
