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
- First-person voice is fictionalized

Shot-level reasons, motion notes, and image prompts live in `storyboard.json`.

## Delivery choices that shaped the cut

- Gemini TTS voice **Despina** with a warm Amharic-mother style prompt
- Amharic narration delivery was improved after the author’s **personal quality assessment** (pronunciation and tone). That assessment is distinct from audience feedback and was not driven by written viewer notes
- Shot S08 received an extra one-take / no-repeat delivery constraint after an over-long first take (~35s) broke the ≤90s assemble guard; retained take ≈5.2s
- Published masters use imported MP4s under `imports/wan/` (`wan-import`), not Ken Burns alone
- Score is the local procedural fallback; no `imports/score.wav` was supplied
- Default audio mix ducks the score under narration (`HERITAGE_AUDIO_MIX=duck`)
- Both landscape and portrait finals were reviewed and **approved** for publication

## Audience review

The radio cut and the final film were shared for audience review. **No substantive written feedback was received.** This repository therefore records no viewer quotations, no coded participant notes, and no audience-driven storyboard or mix changes. Sharing for review is not the same as collecting written responses.

## Author quality assessment (not audience feedback)

Narration model/voice choices (including the move to Despina / `gemini-3.8-flash-tts` and the S08 one-take constraint) followed the author’s own listening checks for Amharic clarity and tone. Do not describe those changes as audience-driven.

## Remaining optional follow-ups

- If written audience notes arrive later, record dates, anonymous IDs, and resulting changes here without inventing content
- Attach provider invoices if exact USD spend beyond `COSTS.md` list-price equivalents is required
- Confirm public claims about motion-clip provenance if a specific generator name is asserted beyond `wan-import`
