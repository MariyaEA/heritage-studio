# Costs

Do not treat `null` in `runs.jsonl` as zero currency. This repository does not invent USD line items.

## Measured from `runs.jsonl` (observed, not billed)

| Stage | Models seen | Successful rows (`status=ok`) | Notes |
| --- | --- | --- | --- |
| narration | `gemini-2.5-flash-preview-tts`, `gemini-3.8-flash-tts` (Pro attempt rate-limited) | 28 ok; also 20 `rate_limited`, 7 `error` | ok latency ~4.3–12.9s (avg ~5.6s) |
| keyframe | `@cf/black-forest-labs/flux-2-klein-4b` | 22 ok | ok latency ~5.5–27.4s (avg ~9.8s) |
| shot | `ffmpeg-ken-burns`, `wan-import` | 40 ok across engines | Published finals used `wan-import` |
| music | `procedural-original-score` | 3 ok | No ACE-Step import present |

Fixture-only measurements remain in `evidence/demo_runs.jsonl` and `evidence/local_verification.txt`.

## Unknown without provider invoices

- Whether final-run Cloudflare or Gemini calls used paid plans vs free allowance
- Unit price on the generation date for FLUX klein and Gemini 3.8 Flash TTS
- GPU minutes (null in logs; no local Wan/ACE-Step GPU session recorded)
