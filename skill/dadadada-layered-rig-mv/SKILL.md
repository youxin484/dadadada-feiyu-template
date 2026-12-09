---
name: dadadada-layered-rig-mv
description: >-
  End-to-end production workflow for single-character 2D kinetic-typography / pop-art
  MV remakes (e.g., 《ダダダダ天使 / 大大大大肥鱼》) using Shortcut-A clean-plate reconstruction,
  unified-anchor static pose sprites, 4-layer Live2D-style After Effects character rigging
  (neck-locked head/back-hair/body/hands), retro TV clip inlay, Chinese meme lyric localization,
  and JSON-driven single-master AE 2022 assembly (580+ layers). Use this skill whenever the user
  wants to remake a kinetic 2D PV/MV with clean-plate character replacement, multi-part Live2D-style
  AE rigging, foreground lyric/bubble preservation, or surgical single-spot AE patching.
---

# Dadadada Layered-Rig 2D MV Workflow (Shortcut-A Clean-Plate + AE Rig)

Battle-tested on **《ダダダダ天使（大大大大肥鱼）· DeepSeek 娘 × AI 模型拟人团》** (`dadadada_deepseek_v9_1080p.mp4`, `5246 frames / 218.583s @ 24fps`, `583 layers / 0 failures`, 9 iterative polish releases; reference repo `<repo>`).

Read [Rig, Clean-Plate & JSON Layout Rules](./references/rig_and_layout_rules.md) when designing Live2D-style rigs, room TV inlays, Chinese lyric avoidance, or diff-safe AE patches.

---

## 1. Core Philosophy: Shortcut-A (NEVER Run Video Diffusion Over Kinetic 2D PVs)

For pop-art / Terada Tera-style / kinetic-typography 2D MVs where bold lyrics, manga speech bubbles, BPM cuts, and character face identity must stay **100% razor-sharp with 0-frame drift**:
- **DO NOT** run AI video diffusion over the full video (destroys lyrics, melts faces, drifts off BPM).
- **DO** reverse-engineer the original frame timeline, reconstruct spotless character-free background plates + foreground text/bubble masks, generate static pose/expression sprites + 4-layer Live2D-style rig parts via Codex, and assemble the entire MV deterministically in **After Effects 2022** driven by a single JSON spec (`layout_vN.json`).

---

## 2. Strict Three-Way Division of Labor

| Role | Owner | Responsibilities |
|---|---|---|
| **Lead Director & QA** | **Antigravity** | Scene taxonomy & character-motif substitution map (e.g., angel wings → whale tail + floating mini whales), visual style lock, pilot 3-master approval, exact pivot/rig/layout verification, visual contact-sheet QA. |
| **Art Studio** | **Codex CLI** (`gpt-image-2.5`) | Draw all transparent-RGBA pose sprites, cheer-squad cameos, full-body illustrations, and 4-layer Live2D rig components strictly obeying the coordinate & chroma-key contracts; log every delivery in `CHANGE_LOG.md`. |
| **Engineering & AE** | **DeepSeek Harness (`dsh`)** | Reverse-engineer frame timeline (`EXACT_TIMELINE_SPEC.json`), extract/rebuild clean background plates & foreground masks, forge vector Chinese lyrics/bubbles (0-tofu font audit), compile `layout_vN.json`, build/render AE 2022 `.aep` via `aerender.exe`, and run pixel-diff/visibility QA. |

---

## 3. Five-Phase Production Pipeline

### Phase 1 — Scene Taxonomy & Motif Mapping
Partition the MV into scene archetypes with tailored plate strategies:
1. **Solid-Color / Graphic Stage + Q-Chibi Dance** (e.g., mint-green stage): sample exact solid BG + erase center character & reconstruct crisp vector back-lyrics; color-key any rare foreground overlap text on top.
2. **Sky / Scrolling-Clouds Chorus + Cheer Squad**: extract/rebuild sky, scrolling multi-layer clouds, beat lines, and foreground callout bubbles/text.
3. **High-Detail Full-Body / Floating / Praying Hero Shots**: clean sky/particle plates + **4-layer Live2D-style AE rig (`PRAY_RIG_COMP`)** + manga dialogue overlays.
4. **Fixed-Camera Room Shots**: one-time character erasure for `room_bg_clean_dark.png` & `room_bg_clean_bright.png`, plus **isolated TV-screen video inlay** (`room_tv_b1.mp4` / `b2.mp4`, with optional custom loop + static noise + power-off black screen).
5. **Manga Close-Ups / Spoken Interludes**: pure white/solid plates + foreground comic bubbles & silhouette crowd cutouts.
6. **Outro Iris Wipe**: native AE vector circular matte closing cleanly to `#000000`.

### Phase 2 — Cross-Tool Coordinate Contract & 2-Stage Art Delivery (Codex)
Enforce strict pixel contracts BEFORE batch drawing:
- **Q-Chibi Dance Sprites**: `1024×1024` transparent RGBA PNG; lock headband/crown center at `(512, 110)` and foot contact point at `(512, 950)` → **0px body drift** across arbitrary pose/expression switches.
- **Cheer-Squad Cameos**: `768×768` transparent RGBA PNG (2 frames each: A ready / B cheering).
- **16:9 Full-Body / Room / Close-Up Art**: `1920×1080` (or exact 16:9).
- **Chroma-Key Safety**: Prefer native transparent RGBA. If chroma-keyed, NEVER use a backdrop hue close to the protagonist's hair/outfit (e.g., for blue-haired characters, strictly forbid blue/cyan screens — use `#00FF00` or `#FF00FF`).
- **Two-Stage Gate**: Draw **3 style-lock masters first** (1 Q-chibi master, 1 full-body master, 1 cheer-squad style test) for user/director sign-off before batching the remaining 25–35 sprites.

### Phase 3 — Clean Plates, Vector Lyrics, & 4-Layer Live2D Rig (`dsh` + Codex)
1. Build `timeline/EXACT_TIMELINE_SPEC.json` recording every shot, pose switch, original-cadence 180° horizontal flip track, cheer run, bubble, and vector lyric cue.
2. Forge all localized Chinese/meme lyrics & bubbles (`tools/v3_text.py`) with an automated **0-tofu font audit** (`sc` + `jp` coverage) and **center-character avoidance** (full-width spaces `　` or dual-wing split plates when lyrics pass behind a centered character).
3. For expressive hero shots (head tilt + blinking + independent hand tilt), split the character into **4 native RGBA layers** (see reference doc for exact `NECK_PIVOT` & synchronized back-hair/face math).

### Phase 4 — Single-Master JSON-Driven AE Build & Render (`dsh`)
1. `tools/build_layout_vN.py` compiles `layout_vN.json` (deterministic layer tree, transforms, spans, masks, TV inlays, rigs, iris).
2. `AfterFX.exe -r ae_project/build_*_aep_vN.jsx` constructs the complete `.aep` (`failures=0`, hard geometry/Z-order gates).
3. `aerender.exe` → temp ProRes 422 `.mov` → FFmpeg mux with single continuous `source/audio.wav` (`-map 0:v:0 -map 1:a:0 -dn -map_metadata -1 -c:v libx264 -crf 16 -pix_fmt yuv420p -r 24 -c:a aac -b:a 192k -movflags +faststart -shortest`) → **delete temp `.mov` immediately** → `ffprobe` 2-stream & exact frame-count assertion.

### Phase 5 — Surgical Diff-Safe Patching & Visual QA (Antigravity + `dsh`)
When iterating (`v6 → v7 → v8 → v9`), **never regress approved sections**:
1. Lock scope explicitly to the target frames/layers; run SHA-256 plate diffing (`124/126 plates byte-identical`) and JSON layer-isomorphism checks (`581/583 layers byte-identical`).
2. Extract 1:1 verification crops + full-video spot-check pixel diffs (`max|Δ| == 0` on untouched frames) and visually inspect before sign-off.
