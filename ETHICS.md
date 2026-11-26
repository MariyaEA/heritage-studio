# Ethics

## Character and story

The film depicts a **fictional** Ethiopian mother and coffee-ceremony setting. First-person Amharic narration is **fictionalized**. It is not a documentary about a named private individual.

## Consent

| Element | Status |
| --- | --- |
| Real person’s likeness | **Not used** — fictional character |
| Real person’s voice | **Not used** — Gemini prebuilt synthetic voice **Despina** |
| Private family photos as likeness | **Not used** |
| Minors as subjects | **Not depicted** |

No informed-consent artifact for a depicted real person exists because none is depicted. If a future revision introduces a real person, obtain informed recorded consent before generation and document it here. This file does **not** claim that such consent was obtained.

## Inspiration images

Inspiration stills used for clothing, jewelry, room, props, and lighting guidance were **AI-generated**. The **specific generation tool is not yet confirmed** by the author; do not name a tool beyond “AI-generated.” They are not a private-family likeness or voice clone.

Binary files under `references/` are optional, gitignored by default, and not required to play the approved finals. Temporary walkthrough copies (for example `selective_demo/`) are local-only and gitignored.

## Synthetic voice

Default narration voice: Gemini TTS **Despina** / `gemini-3.8-flash-tts`. Do not upload private family details into prompts or provider consoles. Delivery tuning followed the author’s personal quality assessment, not detailed audience commentary (`DESIGN.md`).

## Motion provenance

Production finals’ shot rows are logged as **`wan-import`**: FFmpeg consumed MP4s from `imports/wan/` (loop/scale/crop into the timeline).

**Author confirmation:** motion was implemented with **FFmpeg**. Those import clips are **not** Wan 2.2 generations. The directory name `imports/wan` is a pipeline convention and is **not** evidence of Wan 2.2.

Earlier pipeline rows used **`ffmpeg-ken-burns`** before import clips existed.

## Honest model attribution

| Asset | Claim | Do not claim |
| --- | --- | --- |
| Inspiration | AI-generated (tool name unconfirmed) | A specific unconfirmed generator; private family photos |
| Keyframes | Cloudflare Workers AI `@cf/black-forest-labs/flux-2-klein-4b` | Other image models |
| Narration | Gemini TTS `gemini-3.8-flash-tts`, Despina | Human VO / voice clone |
| Motion in published masters | FFmpeg processing of `imports/wan/*.mp4` (`wan-import` log label) | **Wan 2.2** |
| Music | `procedural-original-score` | **ACE-Step** |
| End card | On-screen **Made with AI** | Hidden AI use |

## AI disclosure (verified on finals)

Frame grabs from the last half-second of both approved masters show a black card with white text **Made with AI**:

- `outputs/final/1920x1080.mp4`
- `outputs/final/1080x1920.mp4`

That matches `storyboard.json` `end_card.text` and `pipeline/assemble.py` `drawtext` for non-demo films. Enable platform AI-disclosure toggles when posting.

## Licensing / provider terms (links only)

These are official entry points for the author to review. **This repository does not claim that the author has reviewed or accepted them.**

| Dependency | Official reference |
| --- | --- |
| Gemini API | [Gemini API Terms of Service](https://ai.google.dev/gemini-api/terms) · [pricing](https://aistudio.google.com/docs/pricing) |
| Cloudflare Workers AI | [Cloudflare Website Terms](https://www.cloudflare.com/website-terms/) · [Workers AI pricing](https://developers.cloudflare.com/workers-ai/platform/pricing/) · [FLUX.2 klein-4b model card](https://developers.cloudflare.com/workers-ai/models/flux-2-klein-4b/) |
| FFmpeg | [FFmpeg legal / license](https://ffmpeg.org/legal.html) |
| Motion import clips | Covered by the FFmpeg-based workflow above; no Wan 2.2 licence claim |

## Privacy and credentials

- Secrets only in local `.env` (gitignored), including under `selective_demo/`.
- `pipeline.core` scrubs secret field names and secret env values (including `CF_ACCOUNT_ID`) before appending `runs.jsonl`.
- Walkthrough logs, demo keyframes, baseline hashes, demonstration storyboards, and screen recordings must not be committed.

## Cultural care

The film treats Ethiopian coffee ceremony as lived cultural practice portrayed with warmth through a fictional household. It does not claim ethnographic authority or institutional endorsement. Amharic narration is primary; English subtitles support diaspora and cross-language viewing.

## Audience testing note

Three people heard the audio draft and three watched the completed film; responses were thumbs-up only, without detailed qualitative notes (`DESIGN.md`). That limited signal is not treated as consent, licence acceptance, or proof of cultural endorsement.
