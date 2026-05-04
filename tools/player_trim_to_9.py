"""
player_trim_to_9.py — Trim accidentally-appended frame 9 off player.png

Reverts the strip from 200x30 (10 frames, with a duplicate boost at slot 9)
back to 180x30 (9 frames, original spec layout).

Run from hexpress_delivery/tools/:
    python3 player_trim_to_9.py
"""

from PIL import Image, ImageDraw
from pathlib import Path

PLAYER_PATH = Path(__file__).parent.parent / "assets" / "player.png"
PREVIEW_PATH = Path(__file__).parent.parent / "assets" / "player_preview_10x.png"

SPRITE_W = 20
SPRITE_H = 30
NUM_FRAMES = 9

# ---- Load ----
strip = Image.open(PLAYER_PATH).convert("RGBA")
print(f"Loaded {PLAYER_PATH}: {strip.size}")
if strip.size != (200, 30):
    raise RuntimeError(
        f"Expected 200x30 (10-frame strip), got {strip.size}. "
        f"Nothing to trim."
    )

# ---- Crop to first 9 frames ----
out = strip.crop((0, 0, SPRITE_W * NUM_FRAMES, SPRITE_H))
out.save(PLAYER_PATH, "PNG")
print(f"\nWrote {PLAYER_PATH} ({out.size[0]}x{out.size[1]}, {NUM_FRAMES} frames)")

# ---- Regenerate preview ----
preview_w = out.size[0] * 10
preview_h = out.size[1] * 10
preview = Image.new("RGBA", (preview_w, preview_h), (37, 48, 62, 255))
scaled = out.resize((preview_w, preview_h), Image.NEAREST)
preview.paste(scaled, (0, 0), scaled)
draw = ImageDraw.Draw(preview)
for i in range(1, NUM_FRAMES):
    x = i * SPRITE_W * 10
    draw.line([(x, 0), (x, preview_h)], fill=(80, 90, 100, 255), width=1)
baseline_y = (SPRITE_H - 1) * 10
draw.line([(0, baseline_y), (preview_w, baseline_y)], fill=(255, 100, 100, 120), width=1)
preview.save(PREVIEW_PATH, "PNG")
print(f"Wrote {PREVIEW_PATH}")