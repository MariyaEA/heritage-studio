# Inspiration references

Place optional PNG/JPEG/WebP stills here when regenerating the master keyframe (`make reference`) or shot keyframes (`make keyframes`).

The pipeline resizes each uploaded inspiration image so both edges are under 512px before sending them to Cloudflare FLUX.2 klein as `input_image_0` … `input_image_3`.

Guidelines:

- Use images you have rights to publish or keep them local only
- Prefer clothing, jewelry, room, and ceremony-prop guidance for a **fictional** character
- Do not treat this folder as a private-family likeness or voice source
- Binary stills are gitignored by default so private photos are not pushed accidentally

Published keyframes under `outputs/keyframes/` already exist; this folder is only required to regenerate them from scratch.
