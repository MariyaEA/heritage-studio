# Experiments

Only observed results are listed. Audience feedback and unpaid commercial comparisons are not invented here.

## Automated / fixture

- Schema: approved storyboard validates; nine shots (`tests`, `make validate`)
- Hash: changing JSON key order preserves digest
- Cache: identical inputs invoke the generator once; changed prompt or corrupt output regenerates
- Demo fixture: both 320×180 and 180×320 exports measured 75.000s (`evidence/local_verification.txt`, `evidence/demo_runs.jsonl`). Silent narration / synthetic images — not final media
- Automated suite: **32 passed** (`python -m pytest -q`, 2026-11-26)

## Live / production-path observations

| Change | Observation | Evidence |
| --- | --- | --- |
| TTS interval + 429 handling | Reduces free-tier hammering; logs delay and attempt | `FAILURES.md`, `runs.jsonl` `rate_limited` rows |
| Voice/model: Kore + `gemini-2.5-flash-preview-tts` → Despina + `gemini-3.8-flash-tts` | Clearer Amharic delivery target; successful `ok` rows for Despina on all nine shots | `runs.jsonl` narration `ok` |
| Pro TTS attempt | Not available on free tier; multi-hour provider `retryDelay` | `runs.jsonl` Pro `rate_limited` |
| Daily TTS quota | Free-tier generate_content/day for `gemini-3.8-flash-tts` blocked remaining shots until a new key | `FAILURES.md` |
| S08 duration | First Despina take 35.16s broke ≤90s budget; regenerate with one-take constraint → 5.18s | ffprobe; `FAILURES.md` |
| FLUX klein reference conditioning | Master + nine keyframes generated with inspiration refs (uploads resized &lt;512) | `runs.jsonl` keyframe `ok`; `outputs/keyframes/` |
| Motion imports in `imports/wan/` | Final assemble used `wan-import` for S01–S09 both aspect ratios | Latest shot `ok` rows in `runs.jsonl` |
| Music without `imports/score.wav` | `procedural-original-score` | Latest music `ok` row |

## Further work (optional)

Additional TTS voice A/B, seed sweeps, ducking tuning, cold vs warm cache timing, and music-import candidates can be recorded here when measured.
