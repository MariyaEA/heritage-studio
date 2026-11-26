# Ethics

The film depicts a **fictional** Ethiopian mother and coffee-ceremony setting. First-person narration is fictionalized.

## Inspiration images

Visual inspiration stills used to guide clothing, jewelry, room design, ceremony props, and lighting were **AI-generated**. They are not photographs of a private family member and are not used as a likeness or voice clone of a real person. Binary stills under `references/` are optional local inputs (gitignored by default) and are not required to play the approved finals; shipped keyframes already reflect that guided look. Anyone regenerating keyframes should keep rights and disclosure consistent with AI-generated reference use.

## Synthetic voice

Narration uses a named synthetic Gemini TTS voice (default: **Despina**). Do not upload private family details into prompts or provider consoles. Amharic delivery adjustments in this project came from the author’s personal quality assessment, not from recorded audience directives.

## Attribution and disclosure

| Asset | Honest label in this project |
| --- | --- |
| Inspiration guidance | AI-generated stills (local `references/`, not shipped as binaries) |
| Keyframes | Cloudflare Workers AI FLUX.2 klein-4b |
| Narration | Gemini TTS (`gemini-3.8-flash-tts`, Despina) |
| Motion in published masters | `wan-import` from `imports/wan/*.mp4` — **not** claimed as Wan 2.2 |
| Music in published masters | `procedural-original-score` — **not** ACE-Step |
| End card | On-screen **Made with AI** (assemble path) |

Both approved film versions include the AI end card. Enable platform AI disclosure when posting. Review Gemini, Cloudflare, and any third-party motion-tool terms before redistribution.

## Credentials

API keys and Cloudflare tokens live only in local `.env` (gitignored). Execution logs scrub secret-looking fields and secret env values, including `CF_ACCOUNT_ID`. No claim of consent for an actual person is made.
