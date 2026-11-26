# Failure journal

## 2026-11-26 — Gemini TTS HTTP 429 (`gemini-2.5-flash-preview-tts`, Kore)

`make radio` validated the storyboard and loaded credentials. Free-tier pressure produced HTTP 429 `RESOURCE_EXHAUSTED` with a provider retry delay around 59 seconds.

Early `runs.jsonl` rows stored only `error: "ClientError"` without HTTP status or delay. In the 08:29 UTC run, S01–S06 logged `ok` about 5–6 seconds apart. S07 failed once then succeeded. S08 failed three times with ~1s then ~2s backoff from generic `cached()` retries, shorter than the provider delay. S09 was not requested.

An earlier `KeyError` at `08:28:02Z` is a separate narration error, not this quota failure.

### Fix

- `GEMINI_REQUEST_INTERVAL_SECONDS` defaults to 22; waits only before real Gemini calls
- HTTP 429 retries up to 5 times per shot, honoring provider delay when present, else 65s; delays capped at 120s
- Auth and invalid-model errors are not retried
- Rate-limit rows log attempt, HTTP status, and retry delay; credentials are redacted

## 2026-11-26 — Pro TTS unpaid / unavailable (`gemini-2.5-pro-preview-tts`)

Attempt to improve pronunciation with `gemini-2.5-pro-preview-tts` returned 429 with a multi-hour provider `retryDelay` (~72830s). Pro TTS is not usable on the free tier for this project. Pipeline caps retry sleeps at 120s and defaults to `gemini-3.8-flash-tts`.

## 2026-11-26 — Gemini 3.8 Flash TTS daily free-tier exhaustion

While regenerating narration with `gemini-3.8-flash-tts` / `Despina`, the API returned 429 stating free-tier **Generate content requests per day** for that model was exceeded (observed limit text: 10/day) with a ~19h retry window. S01–S06 completed on that key; S07–S09 stalled until a replacement `GEMINI_API_KEY` was supplied in `.env`.

## 2026-11-26 — S08 over-long narration after Despina regeneration

After the new key, S08 generated as a valid WAV of **35.16s** (~1.6MB), pushing the assembled timeline to **102.87s** and failing the ≤90s guard. Approved Amharic text was unchanged. S08 was regenerated with a one-take / no-repeat style constraint to **5.18s**. Final timeline measured **75.21s** before assemble and **75.208333s** on both finals via ffprobe.

## Motion / music notes (not provider outages)

When `imports/wan/{id}.mp4` is absent, shots use **ffmpeg-ken-burns** (earlier `runs.jsonl` rows). Music uses **procedural-original-score** when `imports/score.wav` is absent. These are deliberate fallbacks, not observed Wan 2.2 or ACE-Step API failures.
