# Costs

`cost_usd` and `gpu_minutes` in `runs.jsonl` remain **`null`** when unknown. Do not read null as zero spend. The production film path used **free-tier** Gemini and Cloudflare allowances; paid-tier figures below are **list-price equivalents** for planning, not invoices.

## Measured latency and call counts (`runs.jsonl`)

Source file: repository root `runs.jsonl` (**120** rows). Fixture demo logs live under `demo/runs.jsonl` and are separate.

| Stage | Rows | `ok` | `rate_limited` | `error` | `ok` latency sum (s) | `ok` avg (s) | Min–max (s) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| narration | 55 | 28 | 20 | 7 | 157.468 | 5.624 | 4.269–12.897 |
| keyframe | 22 | 22 | 0 | 0 | 216.184 | 9.827 | 5.548–27.401 |
| shot | 40 | 40 | 0 | 0 | 31.253 | 0.781 | 0.255–1.626 |
| music | 3 | 3 | 0 | 0 | 3.536 | 1.179 | 1.160–1.195 |

Additional narration pacing: among narration `ok` rows with `interval_wait_s`, waits sum to **163.449s** (avg **7.783s**). Retries: **5** narration `ok` rows with `attempt > 1`; **2** rate-limit rows marked `retries_exhausted`.

Models observed:

- Narration: `gemini-3.8-flash-tts` (38), `gemini-2.5-flash-preview-tts` (16), `gemini-2.5-pro-preview-tts` (1, rate-limited)
- Keyframe: `@cf/black-forest-labs/flux-2-klein-4b` (22)
- Shot: `wan-import` (22), `ffmpeg-ken-burns` (18)
- Music: `procedural-original-score` (3)

Local / import stages (shot encode, music synth, assemble) are not billed provider calls. GPU minutes for Wan/ACE-Step: **unknown** (no local GPU session logged).

## Production narration duration (cached WAVs)

| Shot | Duration (s) |
| --- | --- |
| S01–S09 | 6.42, 7.71, 5.68, 6.56, 5.54, 7.15, 5.91, 5.18, 4.76 |
| **Total** | **54.91** |

## Paid-tier list-price equivalents (not billed amounts)

### Gemini 3.8 Flash TTS

Source: [Gemini API pricing](https://aistudio.google.com/docs/pricing) (rates through 2026-12-31): text input **$0.50 / 1M tokens**, audio output **$9.00 / 1M tokens**, **25 audio tokens / second**.

Using the **54.91s** of retained narration audio:

- Audio output equivalent ≈ 54.91 × 25 / 1e6 × 9 ≈ **$0.0124**
- Text input equivalent is only a **rough** Latin-centric estimate from style+script characters (Amharic tokenization unknown) ≈ **$0.0005**
- Combined rough equivalent ≈ **$0.013** for one complete nine-shot pass at paid list prices

Actual generation used the **free tier** (observed daily generate_content caps and 429s). Free-tier cash charge: **$0** when within quota; opportunity cost is latency/retries, not USD.

### Cloudflare FLUX.2 klein-4b

Source: [Workers AI pricing](https://developers.cloudflare.com/workers-ai/platform/pricing/): **$0.000059** per input 512×512 tile, **$0.000287** per output 512×512 tile.

Pipeline requests **1280×720** images → **6** output tiles per image. For **22** successful keyframe rows:

- Output-only lower bound ≈ 22 × 6 × 0.000287 ≈ **$0.0379**
- With an assumed average of **2** input tiles/call ≈ **$0.0405**

Exact input-tile counts per historical call are **not** stored in `runs.jsonl` (unknown beyond that range). Whether the account was on free Workers AI neuron allowance vs paid: **unknown without the Cloudflare invoice**.

### Motion and music

- `wan-import` / Ken Burns / procedural score: **$0** provider charge in-logs (local FFmpeg / synth)
- True Wan 2.2 or ACE-Step GPU time: **not measured**

## Fixture-only timing

- `film --demo`: **10.32s** wall time, 38 `ok` log rows (no live providers)
- Ken Burns 2s clip: **0.087s** at 640×360 vs **0.187s** at 1920×1080 (local)
