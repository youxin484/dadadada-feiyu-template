# Dadadada Layered-Rig, Clean-Plate & JSON Layout Hard Rules

Distilled from `dadadada_deepseek` Phases 1–9 (`v1` → `v9`, `5246 frames`, `583 layers`).

---

## 1. 4-Layer Live2D-Style AE Rig (`PRAY_RIG_COMP` v3 Law)
Never tilt a flat single-layer character head (it exposes a severed neck gap or shears off back hair!). Instead, have Codex deliver **4 native transparent RGBA layers** (no brittle Python mask slicing):
1. `BACK_HAIR` (bottom-most): full continuous back hair mass.
2. `BODY` (lower-middle): torso + **intentionally extended neck painted cleanly upward** (no hair, no hands).
3. `FACE_FRONT` + `FACE_FRONT_CLOSED` (upper-middle): face + bangs/side-locks (open eyes + 8-frame blink variant).
4. `HANDS` (top-most): clasped/foreground hands & sleeves.

### Exact Synchronization & Anti-Gap Rules
- **Single Shared Neck-Root Pivot (`NECK_PIVOT`)**: Measure exact neck centerline & collar root on the 1:1 sprite (e.g., `[986, 654]`).
- **Rigid Head + Back-Hair Lock**: `BACK_HAIR` and `FACE_FRONT` MUST share **100% identical Rotation & Position keyframes** (e.g., `0° -> -2.0° -> -12.0° peak -> -10.5° rebound`, position shifts slightly *up-left* `[986,654] -> [982,652]`, NEVER downward onto the neck!) so zero fissure appears between front bangs and back hair while the extended neck stays naturally visible.
- **Subtle Body Follow-Through**: `BODY` rotates gently in the same direction (`0° -> -2.0° -> -1.6°`) around `NECK_PIVOT`, placing shoulders/collar cleanly in front of `BACK_HAIR` and behind `FACE_FRONT`.
- **Counter-Tilting Hands**: `HANDS` pivots around wrist/bottom anchor (e.g., `[1007, 1049]`) rotating oppositely (`0° -> +2.0° -> +14.0° -> +12.0°`).
- **Zero Bottom-Edge Gap Gate (with Letterbox)**: Scale `PRAY_RIG_COMP` slightly (`103%`) and verify on a 1:1 bottom-strip composite *with the letterbox bar applied* that even at peak tilt (`-12° / +14°`), the back hair, tail, body, and cuff bottoms all sink cleanly past the visible bottom edge (`y >= 944`) with **0 px floating gap**.

---

## 2. Clean-Plate, Room TV Inlay & Flip-Track Rules
- **Original-Cadence 180° Mirror Track**: Extract exact left/right horizontal flip timestamps directly from the original MV (`flip_track`) so Q-chibi bounces mirror the original rhythm frame-for-frame.
- **Fixed-Camera Room TV Inlay**: Erase the original character once per lighting state (`room_bg_clean_dark.png`, `room_bg_clean_bright.png`); mount custom character loops inside the TV bezel quad with subtle scanline/static noise transitions and a crisp power-off black screen at the cut.
- **No Double-Offset Trap**: On opening/closing letterboxed or masked shots (`0:00`, `3:20`), assert single transform ownership so neither the comp nor parent applies duplicate Y-offsets or top-edge clipping (`3:22` top-edge 0-clip gate).

---

## 3. Chinese Lyric Localization & Visibility QA
- **Zero-Tofu Font Audit**: Before building plates, audit every unique character in `EXACT_TIMELINE_SPEC.json` against the configured SC + JP fonts (`0 missing, 0 tofu`).
- **Center-Character Avoidance**: When giant background lyrics (`MID1`, ~440px) sit directly behind a centered Q-chibi:
  - Insert full-width spaces (`　` / `　　`) to split 2–4 character phrases cleanly to the left & right of the character's hair silhouette (or split into independent left/right wing plates if 5+ characters fill `max_w = 1820`).
  - Measure per-character unoccluded pixel visibility (`>= 85–98%`) and verify zero unexpected overflow pixels outside the plate bounds.

---

## 4. Diff-Safe Patching & Render Verification
- **Strict Structural Preservation**: Every incremental version (`build_layout_vN.py`) copies the verified previous spec, applies ONLY the approved delta, and asserts:
  - SHA-256 identity on all untouched text/bubble plates.
  - Byte-identical JSON definitions on all untouched layers.
  - Pixel-level `max|Δ| == 0` on 10+ sampled untouched frames across the rendered MP4.
- **Hard Output Assertions (`ffprobe`)**: `nb_streams == 2` (`video/h264 1920x1080 24/1` + `audio/aac 48000Hz 2ch`), exact `nb_read_frames` matching original MV, `0` leftover temp `.mov` files.
