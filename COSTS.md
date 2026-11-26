# Costs

Production `runs.jsonl` stores `cost_usd: null` and `gpu_minutes: null`. **Null means unknown, not zero.**

Walkthrough / `selective_demo/` logs are **gitignored** and are separated from production accounting below.

## Cost categories (read this first)

| Category | Meaning in this document |
| --- | --- |
| **Actual charges** | Confirmed money spent. Gemini API and Cloudflare Workers AI for this project were on the **free tier** → **$0** cash charged while within quota. |
| **Estimated commercial cost** | What the same logged work would cost on published **paid list prices**. Not money spent. |
| **Unavailable** | Not logged / not invoiced / not measured (called out explicitly). |

Do **not** treat estimated commercial costs as amounts paid.

## Deliverable metrics (measured on disk)

| Asset | Measurement | Kind |
| --- | --- | --- |
| `outputs/final/1920x1080.mp4` | 75.208333s; 75,260,423 bytes (~71.8 MiB); end card shows **Made with AI** | Actual (ffprobe / frame grab) |
| `outputs/final/1080x1920.mp4` | 75.208333s; 71,726,912 bytes (~68.4 MiB); end card shows **Made with AI** | Actual |
| Narration WAVs S01–S09 | **54.91s** total | Actual (ffprobe) |
| Shot narration durations (s) | 6.42, 7.71, 5.68, 6.56, 5.54, 7.15, 5.91, 5.18, 4.76 | Actual |

## Provider call counts and latency (production `runs.jsonl`)

Source: **120** rows at repository root.

| Stage | Rows | `ok` | `rate_limited` | `error` | `ok` latency sum (s) | `ok` avg (s) | Min–max (s) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| narration | 55 | 28 | 20 | 7 | 157.468 | 5.624 | 4.269–12.897 |
| keyframe | 22 | 22 | 0 | 0 | 216.184 | 9.827 | 5.548–27.401 |
| shot | 40 | 40 | 0 | 0 | 31.253 | 0.781 | 0.255–1.626 |
| music | 3 | 3 | 0 | 0 | 3.536 | 1.179 | 1.160–1.195 |
| **Logged `ok` latency total** | | **93** | | | **408.441** | | |

Additional (measured from logs, not billed compute):

- Narration `interval_wait_s` sum: **246.261s**
- Narration `ok` with `attempt > 1`: **5**
- `rate_limited` with `retries_exhausted`: **2**

Models observed: `gemini-3.8-flash-tts`, `gemini-2.5-flash-preview-tts`, one Pro TTS rate-limit; FLUX.2 klein-4b; shot engines `wan-import` and `ffmpeg-ken-burns`; music `procedural-original-score`.

## Motion provenance (production finals)

Latest successful shot rows for **both** 1920×1080 and 1080×1920 show model **`wan-import`** for S01–S09 with `motion_engine: import` and a non-null external file hash. That means assemble consumed MP4s from `imports/wan/` and **FFmpeg** looped/scaled/cropped them into the timeline.

**Author confirmation:** those motion clips were produced with **FFmpeg**, not Wan 2.2. The folder name `imports/wan` is a pipeline convention only. This project does **not** claim Wan 2.2 generation.

Earlier log rows used **`ffmpeg-ken-burns`** before import clips existed.

Shot encode provider USD: **$0** (local FFmpeg). GPU minutes for Wan 2.2: **N/A / not used**.

## Estimated commercial cost (not charged)

### Gemini 3.8 Flash TTS

Source: [Gemini API pricing](https://aistudio.google.com/docs/pricing) (through 2026-12-31): audio **$9 / 1M tokens**, **25 audio tokens / s**; text **$0.50 / 1M tokens**.

| Quantity | Value | Kind |
| --- | --- | --- |
| Retained narration audio | 54.91s | Actual |
| Audio-out estimate | 54.91 × 25 / 1e6 × 9 ≈ **$0.0124** | Estimated |
| Text-in tokens | Not logged | Unavailable |
| **Actual Gemini charges** | Free tier | **$0** |

### Cloudflare FLUX.2 klein-4b

Source: [Workers AI pricing](https://developers.cloudflare.com/workers-ai/platform/pricing/): **$0.000059** / input 512×512 tile; **$0.000287** / output 512×512 tile.

Verified against logged parameters for the latest retained image per seed (10 images: master + S01–S09): outputs **1024×768** → **4** output tiles; input tiles from logged `reference_sizes` (1 tile per uploaded ref).

| Set | Estimated list price | Kind |
| --- | --- | --- |
| Retained 10 stills | **$0.0123** | Estimated |
| All 22 keyframe `ok` rows (includes regenerations) | **$0.0261** | Estimated |
| Per retained image | ~$0.00121–$0.00127 | Estimated |
| **Actual Cloudflare charges** | Free tier | **$0** |

### Local score / assemble

Procedural score and FFmpeg assemble: **$0** actual; **$0** estimated provider spend.

## Warm-cache and selective regeneration efficiency (measured without new paid calls)

| Measurement | Result | Kind |
| --- | --- | --- |
| Warm narration reuse (8 shots whose cache matches current Despina defaults; API patched to fail if called) | **0.0012s** wall (~0.0001s/shot) | Actual timing |
| Shot that would miss and call Gemini if regenerated | **S08** (one-take style cache) | Actual cache-key check |
| Warm music reuse (`outputs/audio/score.wav`) | **0.0021s** wall | Actual timing |
| Isolated `selective_demo` full `keyframes` after warm caches (FLUX patched to fail if called) | **0.3238s** wall; **0** FLUX calls | Actual timing |
| `selective_demo/runs.jsonl` keyframe `ok` | 11 rows; latency sum **401.26s**; avg **36.48s** | Actual (local walkthrough log; not production) |
| `selective_demo/runs.jsonl` keyframe `cache_hit` | 9 rows; logged latency **0.0s** each | Actual (local walkthrough log) |
| Fixture `film --demo` | **10.32s**; 38 `ok`; no live providers | Actual (prior fixture run) |
| Ken Burns 2s encode | 0.087s @ 640×360 vs 0.187s @ 1920×1080 | Actual (fixture) |

**Efficiency reading:** once keyframes are warm, re-running the full keyframe stage in the isolated demo completed in **~0.32s** with **no** provider calls. Logged selective-demo `cache_hit` rows are effectively free versus ~**36s** average per cold FLUX `ok` in that same local log.

Production `make assemble` was **not** re-run for this measurement pass (preserves approved finals).

## Roll-up

| Item | Actual charges | Estimated commercial (if paid list prices) |
| --- | --- | --- |
| Final TTS audio set | **$0** (Gemini free tier) | ~**$0.0124** audio-out |
| Retained 10 FLUX stills | **$0** (Cloudflare free tier) | ~**$0.0123** |
| FFmpeg motion + procedural score + assemble | **$0** | **$0** |
| Gemini text tokens / Cloudflare invoice line items | Unavailable | Unavailable |

## Unavailable without extra instrumentation or invoices

1. Exact Gemini text-token counts per request  
2. Cloudflare neuron ledger lines for the generation dates  
3. Wall-clock of a full production `make film` cold vs warm (would risk rewriting finals / paid calls)  
4. Any Wan 2.2 or ACE-Step GPU bill (**not used** per author + logs)
