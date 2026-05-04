# Hexpress Delivery — Development Status

*Last updated: 2026-05-03*

## Current State

All code is written and reviewed. `SPECS.md`, `README.md`, and `config.json` are complete. Awaiting first device flash to validate end-to-end functionality. No hardware testing has been performed yet.

## Code Complete

| File | Status | Notes |
|---|---|---|
| `cutscene.py` | ✅ Complete | Ported from 30m, layout boxes scaled to 320×240 |
| `__init__.py` | ✅ Complete | 717 lines: state machine, renderer, player, collision, HUD, latency stamina |
| `config.json` | ✅ Complete | Seven tunables matching code defaults |
| `SPECS.md` | ✅ Complete | Canonical design document |
| `README.md` | ✅ Complete | Public-facing project README |
| `STATUS.md` | ✅ Complete | This file |

## Assets Locked

All gameplay assets are generated and locked on disk. Asset post-processing scripts in `tools/` are kept as reference but not used at runtime.

| Asset | Resolution | Status |
|---|---|---|
| `hud.png` | 320×240 RGBA | ✅ Locked |
| `kybernia_bg.png` | 320×240 RGB | ✅ Locked |
| `kybernia_wall.png` | 512×64 RGB | ✅ Locked |
| `kybernia_obst.png` | 80×112 RGBA | ✅ Locked (audit-certified) |
| `player.png` | 180×30 RGBA | ✅ Locked (9-frame strip) |
| `title.png` | 320×240 | ✅ Locked |
| `intercom.png` | 320×120 | ✅ Locked |
| `cargo.png` | 160×240 | ✅ Locked |
| `level_kybernia.png` | 160×240 | ✅ Locked |
| `package_load.png` | 320×120 | ✅ Locked |
| `win.png` | 320×240 RGB | ✅ Locked |
| `game_over.png` | 1600×240 RGBA | ✅ Locked (5-frame glitch strip) |
| `icon.png` | 24×24 RGB | ✅ Locked |

## Pending — Next Up

1. **Git commit and tag.** Commit the working folder state to the `hexexpress` GitHub repo with a `v0.1-pre-flash` tag. This locks a clean rollback point before hardware testing introduces drift.
2. **First device flash.** Mount the Tufty, copy the working folder contents to `/system/apps/hexpress_delivery/`, reboot, and launch from the BadgeOS launcher.
3. **Visual validation pass.** Walk through the boot sequence: launcher icon visible → cutscene plays through five scenes → fade-in get-ready screen → gameplay starts with HUD visible → controls work → boost works → hit triggers latency drain → cache regen visible on clean segments → game-over glitch animation triggers on latency=0 → win screen on segment count.
4. **Iterate on visual feedback.** Screenshot any anomalies. Return to Claude Chat for diagnosis. Apply fixes via Claude Code per the established workflow.

## Known Risks for First Flash

1. **`screen.text(text, vec2(...))` 2-arg form.** Both 30m and our code use this form alongside the 3-arg `(text, x, y)` form. If BadgeOS rejects 2-arg vec2, swap to 3-arg form everywhere — affects `draw_hud`, `update()`'s get-ready screen, and the win-screen text block.
2. **Cutscene image squishing.** If the source PNGs are authored at 320×240 but mapped to a half-screen layout box (`img_top`, `img_btm`, `img_left`, `img_right`), they'll get scaled down. Visual inspection on flash will tell us which assets need re-authoring at their target half-size.
3. **Player sprite offset.** We blit at `vec2(self.x - 10, self.y - 15)` to center the 20×30 sprite on `(self.x, self.y)`. If the bee renders off-center, adjust offsets.
4. **Latency bar visibility through bezel cutout.** Depends on the alpha channel being correctly applied in the loaded HUD asset. If the bar is occluded, check that `hud.png` has a true alpha cutout (not just black pixels).
5. **Frame index logic for banking.** The `_bank_timer < 4` threshold for the enter-vs-held bank pose was a chosen value. If the transition feels jumpy or sluggish on hardware, adjust the threshold.

## Deferred

1. **Bluetooth badge-vs-badge two-player mode.** Roadmap candidate; not in scope for the first event-marketing release.
2. **Multiple levels.** Architecture supports more levels in the `levels` list — only Kybernia is implemented for the first release.
3. **Mid-level cutscenes.** Out of scope. Single intro cutscene, single closing win/loss state.
4. **Polish on game-over and win screens.** First flash will reveal whether the score formatting and copy land well; iteration likely.
5. **Sprite-strip animation capability for `observability_quest`.** Cross-project note — Hexpress's frame-state-driven `Player.draw()` could be ported back to Observability Quest as a clean approach to character animation.

## Build History

1. **Step 1: `cutscene.py`** — Ported from 30m. Layout boxes scaled 2x.
2. **Step 2: `__init__.py` preamble** — Imports, asset loads, globals, `Level` class, `init_game()` with `config.json` loader. 135 lines.
3. **Step 3: `Segment`, `create_centre_points`, `pick_textures`, `Player`, `check_collision`** — 263 lines appended. Audit-certified pieces ported verbatim. `Player.draw()` rewritten for 9-frame strip with state-driven frame selection.
4. **Step 4: `draw_wall`, `calc_time`, `render_gameplay`** — 68 lines appended. `BRIGHTNESSES` indexing fix applied (`min(x_pos // 2, 159)` to handle 320-wide screen against 160-element tuple).
5. **Step 5: `draw_hud`, `check_start`** — 57 lines appended. Latency bar, time text, progress bar all code-painted in the bezel cutout per measured pixel coordinates.
6. **Step 6: `update()` and boot sequence** — 194 lines appended. State machine wires everything together. New mechanics grafted in: boost-cost drain, cache-flush regen, latency-zero game-over transition, sequential glitch animation.
7. **Step 7: `config.json`** — Seven tunables matching code defaults exactly.
8. **Step 8: `SPECS.md`** — Canonical design document, 13 H2 sections.
9. **Step 9: `README.md`** — Public-facing project README, 7 H2 sections.
10. **Step 10: `STATUS.md`** — This file.

## Workflow Reminders

- **Claude Chat:** diagnosis, math, instructions
- **Claude Code:** file changes only
- **Rick:** flashes, screenshots, returns visual feedback
- Always read deployed file values before writing fix prompts
- Each Claude Code execution returns a structured summary
