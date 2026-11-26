# Design — የቡናው ሽታ / The Scent of Coffee

## Audience

Ethiopian families, young adults in Addis Ababa, and relatives in the diaspora watching on phones.

## Intent

Create a short pause in a rushed day: warmth of home, the coffee ceremony’s patience, and a film people want to forward to a mother or family chat.

## Creative constraints

- One fictional mother, one sunlit room
- Nine storyboard shots plus a three-second AI end card (`Made with AI`)
- Amharic narration preserved as approved in production `storyboard.json`
- English subtitles within the schema line-length limit (≤40 characters per line)
- First-person voice is fictionalized

Shot-level reasons, motion notes, image prompts, and subtitles live in `storyboard.json`. Production storyboard text was not altered for walkthrough demos; temporary prompt edits stay in ignored local workspaces only.

## Design decisions with engineering evidence

These changes reshaped the cut. They are **author / pipeline driven**, not driven by detailed audience commentary.

| Decision | Why | Evidence |
| --- | --- | --- |
| Despina + `gemini-3.8-flash-tts` | Clearer Amharic pronunciation and warmer tone vs earlier Kore preview path | Author listening assessment; `runs.jsonl` Despina `ok` rows; `FAILURES.md` |
| Abandon Pro TTS on free tier | Multi-hour provider retry window | `runs.jsonl` Pro `rate_limited`; `FAILURES.md` |
| S08 one-take style constraint | First Despina take ~35s broke ≤90s assemble guard | `FAILURES.md`; S08 WAV ~5.18s; finals ~75.2s |
| Motion via FFmpeg using files under `imports/wan/` | Stronger motion than still Ken Burns alone; **not** Wan 2.2 generation | Final shot rows `wan-import` + author confirmation that source clips are FFmpeg-based; see `ETHICS.md` / `COSTS.md` |
| Procedural score fallback | No ACE-Step / `imports/score.wav` | Music `ok` = `procedural-original-score` |
| Sidechain ducking default | Keep narration intelligible over score | `pipeline/assemble.py` |
| Approve both aspect ratios | Phone + landscape viewing | `outputs/final/1920x1080.mp4`, `1080x1920.mp4` |

## Audience testing (confirmed)

| Stage | What happened | Outcome |
| --- | --- | --- |
| Audio draft | Three people listened | Thumbs-up reactions only |
| Completed film | Three people watched | Thumbs-up reactions only |

**Limitations (honest):** No detailed qualitative feedback was collected—no written notes on comprehension, pronunciation, subtitles, pacing, or emotional beats, and no recorded list of audience-driven storyboard or mix changes.

**Narration model / voice change:** Based on the author’s **own** quality assessment, **not** on specific audience feedback.

## Future testing improvements (proposed)

If stronger design-evidence is needed later:

1. Run a radio-only pass with 3 viewers and capture short written notes (what they understood; any unclear Amharic).
2. Run a near-final picture+sound pass on phones; note subtitle readability and voice/score balance.
3. Record anonymous IDs, date, and any concrete change made (or explicitly “no change”).
4. Keep those notes outside git if they contain private details; summarize outcomes here.
