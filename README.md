# Hexpress Delivery

*A vaporwave-cyberpunk bee-courier tunnel runner for the Pimoroni Tufty RP2350.*

Hexpress Delivery is a Honeycomb-branded port and reskin of Pimoroni's "30 Minutes to Alpha Centauri." You play a hex-themed bee delivering observability data through the Kybernia tunnel grid. Manage your latency budget, boost wisely, don't crash. Built for event marketing — demos, prospect gifts, and conference activations for Honeycomb (an observability company).

A note on names: this GitHub repo is named `hexexpress` (one word) while the on-device app folder is `hexpress_delivery` (two words, underscored). That's intentional, not a typo.

## Gameplay

**Controls** — A: bank left; C: bank right; Up/Down: vertical movement; B: boost (drains latency).

**Latency budget** — Your latency bar starts full (low latency = good). Hitting an obstacle drains 25%. Boosting drains ~1%/sec. Cleanly clearing a segment regenerates 5% (cache flush). The bar shifts color as it depletes: Lime → Honey → Tango → red. If latency hits zero, you crash.

**Win condition** — Reach the end of the delivery route (a randomized 100–200 segment run) without exhausting your latency. Your score is rate-based: faster delivery = higher score. The skill ceiling is using boost as much as you can while still avoiding obstacles.

## Hardware Requirements

- Pimoroni Tufty RP2350
- BadgeOS v4.03 (MicroPython/badgeware framework)
- USB-C cable for flashing

## Installation

1. Mount your Tufty in BadgeOS file-transfer mode.
2. Copy the contents of this repo to `/system/apps/hexpress_delivery/` on the badge. The on-device folder name **must** be `hexpress_delivery` (lowercase, underscore) — this is hardcoded in `__init__.py`.
3. Verify these files are present at `/system/apps/hexpress_delivery/`: `__init__.py`, `cutscene.py`, `config.json`, `icon.png`, and `assets/` containing `hud.png`, `kybernia_bg.png`, `kybernia_wall.png`, `kybernia_obst.png`, `player.png`, `title.png`, `intercom.png`, `cargo.png`, `level_kybernia.png`, `package_load.png`, `win.png`, `game_over.png`.
4. Eject and reboot the badge. Hexpress Delivery should appear in the launcher.

## Tuning

Gameplay tunables live in `config.json` and override the defaults baked into `__init__.py` at runtime.

- `latency_max` (default 100.0): max latency budget
- `boost_drain_rate` (default 0.077): per-frame drain while boost held
- `cache_flush_rate` (default 5.0): per-segment regen on clean clear
- `hit_drain_amount` (default 25.0): drain per obstacle hit
- `target_distance_min` / `target_distance_max` (default 100 / 200): random run length range
- `default_z_increment` (default 0.10): tunnel forward speed

Keep `config.json` and the code defaults in `__init__.py` in sync — `config.json` silently wins at runtime in BadgeOS.

## Project Structure

- `__init__.py` — main app: state machine, renderer, player, collision, HUD
- `cutscene.py` — cutscene system (ported from "30 Minutes to Alpha Centauri")
- `config.json` — runtime tunables
- `icon.png` — launcher icon (24×24)
- `assets/` — gameplay sprites and backgrounds
- `tools/` — Python asset-generation and audit scripts (development only, not deployed to badge)
- `SPECS.md` — full design spec, asset inventory, HUD geometry, BadgeOS API notes
- `STATUS.md` — current development state and next steps

## Credits

Hexpress Delivery is built on Pimoroni's "30 Minutes to Alpha Centauri" — the segment-queue tunnel renderer, perspective projection math, obstacle quadrant collision system, and scoring formula are all theirs. Hexpress reskins the visual style and adds the latency stamina mechanic, boost cost, and cache-flush regen as Hexpress-specific gameplay layers.

Honeycomb branding, palette, and the bee-courier narrative are courtesy of Honeycomb (the observability company). Charity Majors as the dispatcher voice in the intro cutscene is a nod to her role as Honeycomb's CTO and co-founder.

The hardware platform — Pimoroni Tufty RP2350 — and BadgeOS are also Pimoroni's. None of this would exist without their work on the badgeware framework.

## License

This project is a personal/event-marketing build by Rick Abruzzo. The 30m source code that Hexpress ports from has its own license terms — refer to the Pimoroni "30 Minutes to Alpha Centauri" repo for those. Honeycomb branding elements (palette, logomark, character voice) are property of Honeycomb. Original code in this repo (the Hexpress-specific additions) is shared as-is for reference and not actively maintained for general consumption.
