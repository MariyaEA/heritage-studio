# Heritage Studio — The Scent of Coffee

Heritage Studio is a Python film pipeline that turns an approved Amharic storyboard into finished short films. This repository produces **የቡናው ሽታ / The Scent of Coffee**: a nine-shot piece about the Ethiopian coffee ceremony as warmth, patience, and home.

The pipeline validates a JSON storyboard, generates (or reuses) narration and keyframes, imports optional motion clips, builds a score, and assembles landscape and portrait masters with subtitles, ducking, and loudness normalization.

## The film

Coffee ceremony is everyday cultural practice in Ethiopian homes: washing green beans, roasting over charcoal, frankincense, the jebena pour, and cups shared on a rekebot. The film follows one fictional mother through that ritual in Amharic first-person narration, with English burned-in subtitles.

Finished masters (local generation, not regenerated for this documentation pass):

| Output | Duration | Video | Audio |
| --- | --- | --- | --- |
| `outputs/final/1920x1080.mp4` | 75.208333s | H.264 1920×1080 | AAC mono 96 kHz |
| `outputs/final/1080x1920.mp4` | 75.208333s | H.264 1080×1920 | AAC mono 96 kHz |

## Features

- Storyboard contract validation (`storyboard.json` + JSON Schema)
- Content-addressed caching for narration, keyframes, and music
- Staged commands so expensive work can be reviewed between steps
- Gemini TTS narration (default voice: Despina) with free-tier pacing and 429 handling
- Cloudflare Workers AI FLUX.2 klein keyframes with optional inspiration images under `references/`
- Motion via imported MP4 clips (`imports/wan/`) or ffmpeg Ken Burns fallback
- Score import or deterministic procedural fallback when `imports/score.wav` is absent
- Dual-aspect assembly with English subtitles, sidechain ducking (optional fixed mix), loudnorm, and an AI end card
- Fixture demo path that never overwrites production assets

## Technology stack

| Layer | Implementation |
| --- | --- |
| Language | Python 3.9+ (3.10+ recommended) |
| Storyboard | JSON + `jsonschema` |
| Narration | Google Gemini TTS (`gemini-3.8-flash-tts`, voice `Despina`) |
| Keyframes | Cloudflare Workers AI `@cf/black-forest-labs/flux-2-klein-4b` |
| Motion | Imported MP4s (`wan-import`) or `ffmpeg-ken-burns` |
| Music | `imports/score.wav` → `score-import`; otherwise `procedural-original-score` |
| Assembly | FFmpeg (`drawtext`, `subtitles`/`libass`, `sidechaincompress`, `loudnorm`, `zoompan`) |
| Config | `.env` via `python-dotenv` (never committed) |

Honest attribution for the completed films in this repo: motion was assembled from files under `imports/wan/` and logged as `wan-import` (not claimed as Wan 2.2 output). Music is `procedural-original-score` (not ACE-Step). Inspiration stills under `references/` are not shipped in the public tree; shipped keyframes are sufficient for `make assemble`.

## Pipeline architecture

```mermaid
flowchart LR
  SB[storyboard.json] --> V[validate]
  V --> REF[reference / master keyframe]
  REF --> KF[shot keyframes]
  V --> NAR[narration TTS]
  NAR --> MUSIC[music]
  KF --> SHOT[shot clips]
  IMP[imports/wan MP4s] --> SHOT
  SHOT --> ASM[assemble]
  MUSIC --> ASM
  NAR --> ASM
  ASM --> OUT[outputs/final landscape + portrait]
```

Stages are also runnable alone: `reference`, `keyframes`, `narration`, `assemble`, `radio`, `film`.

## Repository structure

```text
heritage/
├── storyboard.json          # Approved Amharic film contract
├── schema/                  # JSON Schema for the storyboard
├── pipeline/                # Stage implementations + runner CLI
├── tests/                   # Automated unit/integration tests
├── references/              # Optional local inspiration stills (not required to play finals)
├── imports/wan/             # Motion MP4 imports used by assemble
├── outputs/
│   ├── audio/               # Cached narration + score
│   ├── keyframes/           # Master + shot stills + cache metadata
│   └── final/               # Deliverable MP4s
├── evidence/                # Fixture verification notes
├── runs.jsonl               # Model execution log (credentials redacted)
├── Makefile                 # Stage shortcuts
└── *.md                     # Architecture, design, experiments, failures, costs, ethics
```

## Prerequisites

- macOS or Linux with Python 3.9+
- FFmpeg build that includes **libass** / `subtitles`, `drawtext`, `sidechaincompress`, `loudnorm`, and `zoompan` (on macOS: `brew install ffmpeg-full`)
- Gemini API key for live narration
- Cloudflare account ID + API token for live keyframe generation
- Optional: inspiration images in `references/` before `make reference` / `make keyframes`

## Setup

```sh
export PATH="$(brew --prefix ffmpeg-full)/bin:$PATH"
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env with GEMINI_API_KEY, CF_ACCOUNT_ID, CF_API_TOKEN
make check-ffmpeg
make test
```

Demo (synthetic images, silent narration; writes only under `demo/`):

```sh
make demo
```

## Commands

All commands assume the virtualenv is active and FFmpeg is on `PATH`.

| Command | Purpose |
| --- | --- |
| `make validate` | Validate `storyboard.json` |
| `make check-ffmpeg` | Confirm required FFmpeg filters |
| `make reference` | Generate `outputs/keyframes/mother_room.png` |
| `make keyframes` | Generate master + S01–S09 keyframes |
| `make narration` | Generate or reuse cached shot WAVs |
| `make assemble` | Rebuild finals from existing keyframes, audio, and motion |
| `make film` | Full path (keyframes as needed + narration + assemble) |
| `make radio` | Black-frame + audio smoke path |
| `make demo` | Fixture run in `demo/` |
| `make test` | `python -m pytest -q` |

Draft sizes without touching full HD masters:

```sh
python -m pipeline.runner film --draft
```

Selective regeneration examples:

- Change one narration delivery setting → `make narration` (unchanged cache keys are skipped) → `make assemble`
- Replace one motion file → edit `imports/wan/Sxx.mp4` → `make assemble`
- Change one image prompt/seed → `make keyframes` (or delete that shot’s PNG + `.json`) → `make assemble`

## Generated outputs

- `outputs/final/1920x1080.mp4` — landscape master
- `outputs/final/1080x1920.mp4` — portrait master
- `outputs/audio/S01.wav` … `S09.wav` — narration cache
- `outputs/audio/score.wav` — background score
- `outputs/keyframes/mother_room.png`, `S01.png` … `S09.png` — stills + `*.json` cache sidecars
- `runs.jsonl` — append-only stage log (latency, model, status; secrets scrubbed)

## Caching and failure recovery

`pipeline.core.cached` hashes stage, model, parameters, and a cache version. On hit it verifies the output SHA-256 before reuse. Asset and sidecar writes use temporary files then `replace`. Warm reuse may log `cache_hit`.

Gemini TTS:

- Default interval between real calls: `GEMINI_REQUEST_INTERVAL_SECONDS=22`
- Cache hits do not wait
- HTTP 429 retries up to 5 times, honoring provider delay when present (capped at 120s), else 65s
- Auth and invalid-model errors are not retried
- Attempts are logged to `runs.jsonl` without API keys or Cloudflare account IDs

Assembly always rebuilds from current shot/audio/score inputs. Missing motion imports fall back to Ken Burns; missing `imports/score.wav` uses the procedural score.

## Testing

```sh
source .venv/bin/activate
make test
```

Latest local run: **44 passed** (4 third-party dependency warnings unrelated to this project). Fixture command check: `film --demo` completed in **10.32s** without touching production finals.

## Measured performance and limitations

Observed from root `runs.jsonl` (120 rows) and production caches on 2026-11-26:

| Stage | Models | Notes |
| --- | --- | --- |
| Narration | `gemini-3.8-flash-tts` (final), earlier preview TTS | 28 `ok` (avg 5.6s), 20 `rate_limited`, 7 `error`; retained audio ≈ **54.91s** |
| Keyframes | FLUX.2 klein-4b | 22 `ok` (avg 9.8s) |
| Shots (finals) | `wan-import` for S01–S09 | Earlier runs used `ffmpeg-ken-burns` |
| Music | `procedural-original-score` | No score import present |

Paid-tier list-price **equivalents** (not invoices): roughly **$0.013** for one Flash TTS pass over 54.91s audio, and roughly **$0.038–$0.041** for 22 klein keyframe successes. Actual film generation used free-tier quotas. Details: `COSTS.md`.

Known limitations:

- Wan 2.2 / ACE-Step are not automated; `imports/wan` and `imports/score.wav` are opaque drop-ins
- `references/` inspiration binaries are excluded from git; regenerating keyframes needs local rights-cleared stills
- S08 narration cache includes a one-take style constraint; default style alone would regenerate S08
- `HERITAGE_AUDIO_MIX` / `HERITAGE_SHOT_DURATION` override assembly defaults for experiments
- Audience tests and licence sign-off still require personal author input
- `cost_usd` / `gpu_minutes` in logs stay `null` when unknown

## Configuration

See `.env.example`. Important defaults:

- `GEMINI_TTS_MODEL=gemini-3.8-flash-tts`
- `GEMINI_VOICE=Despina`
- `GEMINI_REQUEST_INTERVAL_SECONDS=22`
- `FLUX_MODEL=@cf/black-forest-labs/flux-2-klein-4b`
- `HERITAGE_AUDIO_MIX=duck` (set `fixed` for a static music bed)
- `HERITAGE_SHOT_DURATION=adaptive` (set `fixed` to ignore longer narration measurements)

## License and disclosure

Generated films include an on-screen AI end card. Check Gemini, Cloudflare, and any third-party motion-tool terms before redistribution. Do not commit `.env`.
