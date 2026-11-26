# Design — የቡናው ሽታ / The Scent of Coffee

## Audience

Ethiopian families, young adults in Addis Ababa, and relatives in the diaspora watching on phones.

## Intent

Create a short pause in a rushed day: warmth of home, the coffee ceremony’s patience, and a film people want to forward to a mother or family chat.

## Creative constraints

- One fictional mother, one sunlit room
- Nine storyboard shots plus a three-second AI end card
- Amharic narration preserved as approved in `storyboard.json`
- English subtitles kept within the schema line-length limit
- First-person voice is fictionalized unless the author explicitly labels lived experience

Shot-level reasons, motion notes, and image prompts live in `storyboard.json` and the style block at the top of that file.

## Delivery choices that shaped the cut

- Gemini TTS voice **Despina** with a warm Amharic-mother style prompt for clearer pronunciation and calmer tone than the earlier Kore preview path
- Shot S08 received an extra one-take / no-repeat delivery constraint after a first Despina take ran ~35s and broke the ≤90s assemble guard; the retained take is ~5.2s
- Motion for the published masters uses imported MP4s under `imports/wan/` (pipeline engine `wan-import`), not Ken Burns alone
- Score is the local procedural fallback; no external ACE-Step file was supplied

## Open design work

Formal audience radio and near-final viewing sessions are not recorded in this repository. Any public release should add real viewer notes here when they exist—without inventing feedback.
