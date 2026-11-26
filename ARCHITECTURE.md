# Architecture

Heritage Studio is a staged Python pipeline. `pipeline.runner` validates the storyboard JSON contract, then exposes commands: `validate`, `reference`, `keyframes`, `narration`, `radio`, `film`, `assemble`, and `check-ffmpeg`.

## Data flow

1. **Validate** — Load `storyboard.json`, check JSON Schema, unique shot IDs, duration budget (60–90s including end card), and subtitle line length (`≤40` chars/line). Invalid boards raise before any generator runs.
2. **Narration** — Per-shot Gemini TTS (or fixture silence in `--demo`). Measured WAV duration can extend a shot when `HERITAGE_SHOT_DURATION=adaptive` (default). Total narration + end card must stay ≤90s.
3. **Master keyframe** — `outputs/keyframes/mother_room.png` from optional `references/` inspiration images via Cloudflare FLUX.2 klein multipart `input_image_*` (each upload resized under 512×512). Without `references/` stills, live `make reference` / `make keyframes` raises `FileNotFoundError`; existing keyframes remain usable for `make assemble`.
4. **Shot keyframes** — Conditioned on the master (and detail inspiration when relevant). Cache keys include prompt, seed, model, reference hashes, and keyframe cache version.
5. **Motion** — Prefer `imports/wan/{id}.mp4` or `outputs/motion/{id}.mp4`. Paths under `imports/wan/` log as `wan-import`. Absence falls back to **ffmpeg-ken-burns**. File presence does not prove Wan 2.2 authorship.
6. **Music** — Prefer `imports/score.wav` (logged as `score-import`, not assumed ACE-Step); otherwise **procedural-original-score**.
7. **Assemble** — Pad narration, build shot clips, concat, mix score with voice (`HERITAGE_AUDIO_MIX=duck` default sidechain, or `fixed` weighted amix), loudnorm, burn English subtitles, append AI end card. Full film: 1920×1080 and 1080×1920; `--draft` uses 640×360 / 360×640; `--demo` uses 320×180 / 180×320 under `demo/`. `require_ffmpeg` checks `drawtext`, `subtitles`, `sidechaincompress`, `loudnorm`, and `zoompan`.

## Caching and atomic writes

`core.cached` hashes `{stage, model, params, version}`. Reuse requires matching sidecar key and output SHA-256. Corrupt payloads force regeneration. Generators write `*.tmp*` then `Path.replace`. Cache metadata is written via the same replace pattern. Warm reuse can log `status=cache_hit` (when `log_run=True`). Narration live calls set `log_run=False` on `cached` and log through `call_gemini` instead, so narration cache hits stay quiet in `runs.jsonl`.

Bump `CACHE_DIGEST_VERSION` or stage-specific param versions when generation semantics change.

## Retries and logging

Remote keyframe/music/shot retries use `cached(..., attempts=n)` exponential backoff. Gemini TTS uses `call_gemini`: interval pacing, 429-only retries, delay cap, permanent-error short-circuit. `runs.jsonl` records stage, model, parameters, seed, latency, status, attempts; secret env values and secret-named fields are scrubbed (`GEMINI_API_KEY`, `CF_API_TOKEN`, `CF_ACCOUNT_ID`, …).

## Selective regeneration

| Intent | Action |
| --- | --- |
| One narration line | Edit shot text or voice/style env → `make narration` → `make assemble` |
| One keyframe | Edit prompt/seed or delete that PNG+`.json` → `make keyframes` → `make assemble` |
| One motion clip | Replace `imports/wan/Sxx.mp4` → `make assemble` |
| Remux only | `make assemble` (requires existing keyframes) |
| Full path with cache | `make film` |

`--demo` chdirs into `demo/` after validation so fixture runs cannot overwrite production `outputs/` or root `runs.jsonl`.

## Limitations of excluded / imported assets

- **Inspiration stills** under `references/` are optional, gitignored binaries, and currently absent from the public tree. Regenerating the master look requires local images you have rights to use.
- **`imports/wan/*.mp4`** are opaque motion imports. The pipeline does not verify the upstream model. Attribution in logs is `wan-import`.
- **Procedural music** is a deterministic local synth used when `imports/score.wav` is missing. It is not ACE-Step.
