# Architecture

Heritage Studio is a staged Python pipeline. `pipeline.runner` validates the storyboard JSON contract, then exposes commands: `validate`, `reference`, `keyframes`, `narration`, `radio`, `film`, `assemble`, and `check-ffmpeg`.

## Data flow

1. **Validate** — Load `storyboard.json`, check schema, unique shot IDs, duration budget (60–90s including end card), and subtitle line length.
2. **Narration** — Per-shot Gemini TTS. Measured WAV duration can extend a shot’s timeline. Total narration + end card must stay ≤90s.
3. **Master keyframe** — `outputs/keyframes/mother_room.png` from optional `references/` inspiration images via Cloudflare FLUX.2 klein multipart `input_image_*` (each upload resized under 512×512).
4. **Shot keyframes** — Conditioned on the master (and detail inspiration when relevant) so costume, face, and room stay consistent. Cache keys include prompt, seed, model, reference content hashes, and a keyframe cache version.
5. **Motion** — Prefer `imports/wan/{id}.mp4` or `outputs/motion/{id}.mp4`. Paths under `imports/wan/` are logged as `wan-import`. Absence falls back to **ffmpeg-ken-burns**. File presence under `imports/wan/` does not prove Wan 2.2 generated those clips.
6. **Music** — Prefer `imports/score.wav`; otherwise **procedural-original-score**.
7. **Assemble** — Combine clips and padded narration, sidechain-compress the score against voice, loudnorm, burn English subtitles, append the AI end card. Landscape (1920×1080) and portrait (1080×1920) for full film; draft and demo use smaller sizes. `require_ffmpeg` checks `drawtext`, `subtitles`, `sidechaincompress`, `loudnorm`, and `zoompan` before radio/film/assemble.

## Caching

`core.cached` hashes `{stage, model, params, version}`. Reuse requires matching sidecar key and output SHA-256. Generators write to `*.tmp*` then atomically replace. Remote stages retry with backoff where configured; narration 429 handling is separate (`call_gemini`) with a retry-delay cap. Cache version / keyframe `version` fields must be bumped when generation code changes meaningfully.

JSONL logging records attempts, latency, parameters, seed, and status. Unknown `cost_usd` and `gpu_minutes` stay `null`. Secret-looking fields and env values are scrubbed before append.

## Selective regeneration

Change one stage’s inputs and rerun only that stage, then `make assemble`. Unchanged cached assets are reused. `make film` runs the full path with cache reuse; `make assemble` remuxes from existing keyframes, audio, and motion.
