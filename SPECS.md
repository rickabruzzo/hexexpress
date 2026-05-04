# Hexpress Delivery — Specifications

Hexpress Delivery is a Honeycomb-branded tunnel runner for the Pimoroni Tufty RP2350 running BadgeOS v4.03. It is a port and reskin of Pimoroni's "30 Minutes to Alpha Centauri" with a vaporwave-cyberpunk bee-courier theme. The primary use case is event marketing — demos, prospect gifts, and conference activations for Honeycomb (an observability company). Note that the GitHub repo is `hexexpress` (one word) while the on-badge app folder is `hexpress_delivery` (two words, underscored) — the repo name and on-device path are intentionally different.

## Hardware & Runtime

- **Platform:** Pimoroni Tufty RP2350
- **Runtime:** BadgeOS v4.03 (MicroPython / badgeware framework)
- **Native rendering:** 320×240 (no `mode(HIRES)` — HIRES would 2x-scale, which is wrong for native)
- **Target frame rate:** 13 FPS (locked from spike test on actual hardware)
- **On-badge install path:** `/system/apps/hexpress_delivery/`
- **Asset path:** `/system/apps/hexpress_delivery/assets/`

## Locked Design Decisions

These are decisions that are not up for re-litigation in future threads.

1. Tunnel runner with forward perspective camera, not a side-scroller. Ported from "30 Minutes to Alpha Centauri" segment-queue renderer with `vspan_tex`-based wall sampling.
2. Latency stamina system replaces 30m's one-hit-and-done. Bar starts at 100% (low latency = good). Each obstacle hit drains 25%. Color ramps Lime (≥75) → Honey (≥50) → Tango (≥25) → deep red (<25).
3. Boost (button B) costs latency budget at ~1%/sec while held. Trade-off: boost is faster forward speed but eats the buffer. Force-released if latency hits zero mid-boost.
4. Latency recovery is "cache flushing" — slow regen (~5%) per cleanly-cleared segment (no hit registered during that segment).
5. Single level, single intro cutscene. No mid-level cutscenes. Replay loops back to title.
6. Game-over animation: sequential 5-frame glitch (frames 0→4 over ~1 sec, hold on frame 4). Replaces 30m's random-frame static.
7. Score model: 30m's rate-based formula `int((level_segments_total / total_ms) * 751734)`. Boost-when-you-can-still-handle-it is the skill ceiling.
8. Win condition: per-run randomized distance target (100–200 segments) reached without latency hitting zero.

## App Architecture

**File layout:**

- `__init__.py` — main app file containing the state machine, renderer, player, collision, and HUD.
- `cutscene.py` — cutscene system ported near-verbatim from 30m with all layout box dimensions doubled for 320×240 native.
- `config.json` — runtime tunables that override code defaults.
- `icon.png` — launcher icon. Lives in app root (NOT in `assets/`).
- `assets/` — gameplay PNGs and spritesheets.

**Game states:**

- `INTRO` — cutscene playback.
- `PLAYING` — gameplay loop (controls, physics, collision, render, segment pass).
- `GAME_OVER` — glitch animation.
- `WIN_SCREEN` — results display (final time, segments, score).

## Asset Inventory

| Filename | Size | Format | Role |
|---|---|---|---|
| `hud.png` | 320×240 | RGBA | Goggle bezel overlay; transparent center cutout reveals gameplay |
| `kybernia_bg.png` | 320×240 | RGB | Tunnel background, vaporwave cityscape, vanishing point centered |
| `kybernia_wall.png` | 512×64 | RGB | 8 horizontal-tile-seamless variants at 64×64 each, sampled by `vspan_tex` |
| `kybernia_obst.png` | 80×112 | RGBA | 5×7 grid of 16×16 cells; 32 quadrant-anchored obstacle slots |
| `player.png` | 180×30 | RGBA | 9-frame bee spritesheet, 20×30 each (see frame index reference below) |
| `title.png` | 320×240 | — | Title cutscene splash (img_full, no text) |
| `intercom.png` | 320×120 | — | Charity Majors dispatch greeting (img_btm layout) |
| `cargo.png` | 160×240 | — | Cargo description (img_left layout) |
| `level_kybernia.png` | 160×240 | — | Destination intro (img_right layout) |
| `package_load.png` | 320×120 | — | Controls intro (img_top layout) |
| `win.png` | 320×240 | RGB | Win screen background |
| `game_over.png` | 1600×240 | RGBA | 5-frame glitch spritesheet, 320×240 per frame |
| `icon.png` | 24×24 | RGB | Launcher icon (lives in app root, NOT in `assets/`) |
| `hc_logomark.png` | 48×48 | RGBA | Honeycomb logomark (used in cutscene compositions) |
| `hc_logomark_small.png` | 24×24 | RGBA | Smaller Honeycomb logomark variant |

## Player Frame Index Reference

Locked mapping for `player.png` (the 9-frame spritesheet at 20×30 each):

| Index | Pose |
|---|---|
| 0 | Neutral, wings UP |
| 1 | Neutral, wings MID |
| 2 | Neutral, wings DOWN |
| 3 | Bank-left enter (~15° tilt) |
| 4 | Bank-left held (~30° tilt) |
| 5 | Bank-right enter (~15° tilt) |
| 6 | Bank-right held (~30° tilt) |
| 7 | Boost (forward-tucked + cargo container trailing) |
| 8 | Hit/recoil |

**Frame selection precedence in `Player.draw()`** (top wins):

1. `_recoil_timer > 0` → frame `8`
2. `boost` → frame `7`
3. `x_speed < -0.5` → frame `3` (first 4 frames of bank) or `4` (held)
4. `x_speed > 0.5` → frame `5` (first 4 frames) or `6` (held) — mirror of #3
5. Else: idle cycle `0 → 1 → 2 → 1`, advancing one pose every 6 frames

## Obstacle Sheet Quadrant Mapping

This mapping is verified by `tools/pick_textures_audit_v2.py` and must not be modified.

```
Slots 1–4:    UL anchor    (UL hits)
Slots 5–8:    UR anchor    (UR hits)
Slots 9–12:   LL anchor    (LL hits)
Slots 13–16:  LR anchor    (LR hits)
Slots 17–18:  UL+UR pre-merged (top half)
Slots 19–20:  LL+LR pre-merged (bottom half)
Slots 21–22:  UL+LL pre-merged (left half)
Slots 23–24:  UR+LR pre-merged (right half)
Slots 25–26:  UR+LL+LR (UL is the safe lane)
Slots 27–28:  UL+LL+LR (UR is the safe lane)
Slots 29–30:  UL+UR+LR (LL is the safe lane)
Slots 31–32:  UL+UR+LL (LR is the safe lane)
```

`pick_textures()` and `check_collision()` are both ported verbatim from 30m and are audit-certified by association — the index masks (1=LR, 2=LL, 4=UR, 8=UL) match the sheet via this mapping.

## HUD Geometry

Documented from pixel inspection of `hud.png`.

### Cutout Interior (Gameplay Window)

Roughly `x=[28..291]`, `y=[32..192]`, rounded-rectangle inner shape with arcs at corners. Widest interior at `y=80–88` spanning `x=[22..297]`. Axis-aligned safe rectangle for HUD elements: `x=[34..285]`, `y=[40..188]`.

### Solid Bezel Bands

Top bezel `y=6–21` (16 rows), bottom bezel `y=218–226` (9 rows). Top-center mounting tab spans `x=59–192` at `y=0–4`. Bottom-center notch around `y=196–204`.

### Latency Bar Coordinates

Sits inside the top of the cutout at `(40, 32)`, `240×6` px. Background Slate `color.rgb(37, 48, 62)`. Foreground fill width = `int((latency / latency_max) * 240)`. Foreground color ramps by `latency_pct`:

- `≥75` → Lime `color.rgb(100, 186, 0)`
- `≥50` → Honey `color.rgb(255, 176, 0)`
- `≥25` → Tango `color.rgb(249, 110, 16)`
- `<25` → deep red `color.rgb(196, 45, 14)`

### Time Text and Progress Bar

Time text centered at `y=210` in Honey, font `ark_font`, format `Time:MM:SS:mmm`. Progress bar at `(40, 234)`, `240×2` px. Background Slate, foreground Lime, width = `int((level_segments_passed / level_segments_total) * 240)`.

## Configuration Tunables

| Key | Default | Type | Effect |
|---|---|---|---|
| `latency_max` | 100.0 | float | Maximum latency budget (full bar) |
| `boost_drain_rate` | 0.077 | float | Latency drain per frame while boost held (≈1%/sec at 13 fps) |
| `cache_flush_rate` | 5.0 | float | Latency regen per cleanly-cleared segment |
| `hit_drain_amount` | 25.0 | float | Latency drained per obstacle hit |
| `target_distance_min` | 100 | int | Minimum random run length in segments |
| `target_distance_max` | 200 | int | Maximum random run length in segments |
| `default_z_increment` | 0.10 | float | Tunnel forward-speed per frame |

Per the BadgeOS rule, code-side defaults in `__init__.py` and `config.json` values must be kept in sync. `config.json` silently wins at runtime — if you update one, update the other.

## BadgeOS v4.03 API Hard Facts

- `screen.rectangle(x, y, w, h)` — set `screen.pen = COLOR` first; no color argument.
- `screen.text(string, x, y)` — set `screen.font = font` first; no font argument.
- `screen.blit()` — uses `vec2()` or `rect()` for coordinates; both 2-arg `(text, vec2)` and 3-arg `(text, x, y)` forms of `screen.text()` are used in 30m's source and both work.
- `mode(HIRES)` is wrong for our use — we render at native 320×240.
- `screen.polygon()` does not exist; use `screen.rectangle()` or `shape.custom([...])`.
- Buttons: `getattr(io, "BUTTON_X", None)`, then `btn in io.pressed`, `btn in io.held`, `btn in io.released`. No `.just_pressed()` method.
- `str.title()` does not exist in MicroPython.
- Font names: `rom_font.ark`, `rom_font.nope` (~8px), `rom_font.yesterday` (~14px).
- Colors via `color.rgb(r, g, b)` or `color.rgb(r, g, b, alpha)` — not raw tuples.
- App folder name is case-sensitive.
- `icon.png` lives in app root, NOT in `assets/`.
- `config.json` always wins at runtime over code defaults — must update both together.
- `BRIGHTNESSES` tuple has 160 entries (covers 30m's 160-pixel-wide screen). At 320 width, index with `BRIGHTNESSES[min(x_pos // 2, 159)]` to avoid `IndexError`.

## Brand Colors

Honeycomb palette used throughout:

| Name | Hex | RGB |
|---|---|---|
| Slate | `#25303E` | (37, 48, 62) |
| Honey | `#FFB000` | (255, 176, 0) |
| Cobalt | `#0278CD` | (2, 120, 205) |
| Pacific | `#0298EC` | (2, 152, 236) |
| Tango | `#F96E10` | (249, 110, 16) |
| Lime | `#64BA00` | (100, 186, 0) |
| Indigo | `#51368D` | (81, 54, 141) |
| Denim | `#01487B` | (1, 72, 123) |
| Deep red | `#C42D0E` | (196, 45, 14) — sparingly, danger highlights only |

## Build Sequence (As Built)

Ordered build chronology so future threads know what was built when:

1. **Step 1:** `cutscene.py` ported from 30m with 320×240 layout boxes.
2. **Step 2:** `__init__.py` preamble — imports, asset loads, globals, `Level` class, `init_game()` skeleton with `config.json` loader.
3. **Step 3:** `Segment`, `create_centre_points`, `pick_textures` (verbatim, audit-certified), `Player` with new `draw()` against bee strip, `check_collision` (verbatim, audit-certified).
4. **Step 4:** `draw_wall` (verbatim except `BRIGHTNESSES` indexing fix), `calc_time`, `render_gameplay`.
5. **Step 5:** `draw_hud` (new — bezel + latency bar + time + progress) and `check_start`.
6. **Step 6:** `update()` state machine and bottom-of-file boot sequence.
7. **Step 7:** `config.json` with seven tunables matching code defaults.

## Division of Labor

Workflow rules preserved from project memory:

- **Claude Chat** owns diagnosis, pixel/state math, API research, and produces complete fix instructions as single unbroken prose blocks (no fragmented sections, headers used sparingly).
- **Claude Code** executes file changes only — no design decisions.
- **Rick** flashes the badge, takes screenshots, returns visual feedback to Claude Chat for review.
- Always read deployed file values before writing fix prompts — never guess at values.
- Each Claude Code execution returns a structured summary covering deviations, judgment calls, and verification of audit-certified pieces.

## Source Material Credits

Pimoroni's "30 Minutes to Alpha Centauri" provided the segment-queue renderer, perspective projection math, `pick_textures` quadrant mapping, scoring formula, and overall architecture. Hexpress Delivery is a port and reskin with the latency stamina system, boost cost, cache flush regen, and 320×240 native rendering as Hexpress-specific additions.
