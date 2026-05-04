"""
player_swap_frame.py — Replace a single frame in player.png

Takes a newly-generated single-bee image (one bee on flat magenta) and swaps it
into a specific slot of the existing player.png spritesheet without re-rolling
the other 8 frames.

Frame index reference (0-indexed, matches blit math: src_x = FRAME_INDEX * SPRITE_W):
  0: neutral wings UP
  1: neutral wings MID
  2: neutral wings DOWN
  3: bank-left enter
  4: bank-left held
  5: bank-right enter
  6: bank-right held
  7: boost (bee + cargo container)
  8: hit (recoil)

Pipeline:
  1. Load the new single-bee raw image
  2. Chroma-key magenta -> transparent (same logic as player_postprocess.py)
  3. Find bbox of the bee
  4. Scale to fit 29 px tall (sprite height minus baseline padding)
  5. Center horizontally, baseline-align
  6. Composite into the existing player.png at slot FRAME_INDEX
  7. Save updated player.png

Run from hexpress_delivery/tools/:
    python3 player_swap_frame.py

Edit the constants below to control which frame and which raw to use.
"""

from PIL import Image, ImageDraw
from pathlib import Path

# ---- Config ----
FRAME_INDEX = 6  # 0-indexed: 0..8. Slot 6 = bank-right held (the actual weak frame)
NEW_RAW_PATH = Path(__file__).parent.parent / "raw_generations" / "player_frame7_raw.png"
PLAYER_PATH = Path(__file__).parent.parent / "assets" / "player.png"
PREVIEW_PATH = Path(__file__).parent.parent / "assets" / "player_preview_10x.png"

# Must match player_postprocess.py
SPRITE_W = 20
SPRITE_H = 30
NUM_FRAMES = 9
MAGENTA_GAP = 25
ALPHA_HARD_THRESHOLD = 200
BASELINE_PADDING = 1

# Target height for the swapped bee in source-pixel space.
# Set this to the value computed by player_postprocess.py for the median-height
# frame, so the new bee matches the size of the others.
# From v3 run: median_h=242 px, scale_factor=0.1198 -> target 29 px tall.
TARGET_SPRITE_H = SPRITE_H - BASELINE_PADDING  # 29

# ---- Validate inputs ----
if not NEW_RAW_PATH.exists():
    raise FileNotFoundError(
        f"Expected new single-bee raw at {NEW_RAW_PATH}. "
        f"Save the GPT Image 2.0 output there and re-run."
    )
if not PLAYER_PATH.exists():
    raise FileNotFoundError(
        f"Expected existing player.png at {PLAYER_PATH}. "
        f"Run player_postprocess.py first."
    )

# ---- Load ----
raw = Image.open(NEW_RAW_PATH).convert("RGBA")
RAW_W, RAW_H = raw.size
print(f"Loaded new raw: {RAW_W}x{RAW_H}")

player = Image.open(PLAYER_PATH).convert("RGBA")
print(f"Loaded existing player.png: {player.size}")

# ---- Clean background ----
def clean_background(img: Image.Image) -> Image.Image:
    img = img.convert("RGBA")
    pixels = img.load()
    w, h = img.size
    keyed = 0
    eroded = 0
    for y in range(h):
        for x in range(w):
            r, g, b, a = pixels[x, y]
            is_magenta = (r > g + MAGENTA_GAP) and (b > g + MAGENTA_GAP)
            if is_magenta:
                pixels[x, y] = (0, 0, 0, 0)
                keyed += 1
                continue
            if a < ALPHA_HARD_THRESHOLD:
                pixels[x, y] = (0, 0, 0, 0)
                eroded += 1
    print(f"  Chroma-keyed {keyed} magenta px, eroded {eroded} soft-alpha px")
    return img

print("Cleaning background...")
keyed = clean_background(raw)

# ---- Bbox + scale ----
bbox = keyed.getbbox()
if bbox is None:
    raise RuntimeError("No opaque pixels found in new raw — chroma-key removed everything.")
bw = bbox[2] - bbox[0]
bh = bbox[3] - bbox[1]
print(f"Bbox: {bbox}, size {bw}x{bh}")

cropped = keyed.crop(bbox)

# Scale so height matches TARGET_SPRITE_H, preserve aspect
scale = TARGET_SPRITE_H / bh
new_w = max(1, int(bw * scale))
new_h = max(1, int(bh * scale))
new_w = min(new_w, SPRITE_W)
new_h = min(new_h, SPRITE_H - BASELINE_PADDING)

scaled = cropped.resize((new_w, new_h), Image.NEAREST)
print(f"Scaled: {bw}x{bh} -> {new_w}x{new_h}")

# Build the new sprite cell with baseline alignment
new_sprite = Image.new("RGBA", (SPRITE_W, SPRITE_H), (0, 0, 0, 0))
paste_x = (SPRITE_W - new_w) // 2
paste_y = SPRITE_H - BASELINE_PADDING - new_h
new_sprite.paste(scaled, (paste_x, paste_y), scaled)

# ---- Swap into player.png ----
# Clear the existing frame slot first (overwrite with transparent), then paste new
slot_x = FRAME_INDEX * SPRITE_W

# Build new player by copying everything except the swapped slot
out = Image.new("RGBA", player.size, (0, 0, 0, 0))
out.paste(player, (0, 0))

# Clear old frame
clear_box = Image.new("RGBA", (SPRITE_W, SPRITE_H), (0, 0, 0, 0))
out.paste(clear_box, (slot_x, 0))

# Paste new frame
out.paste(new_sprite, (slot_x, 0), new_sprite)

out.save(PLAYER_PATH, "PNG")
print(f"\nSwapped frame {FRAME_INDEX} into {PLAYER_PATH}")

# ---- Regenerate preview ----
preview_w = out.size[0] * 10
preview_h = out.size[1] * 10
preview = Image.new("RGBA", (preview_w, preview_h), (37, 48, 62, 255))
scaled_strip = out.resize((preview_w, preview_h), Image.NEAREST)
preview.paste(scaled_strip, (0, 0), scaled_strip)
draw = ImageDraw.Draw(preview)
for i in range(1, NUM_FRAMES):
    x = i * SPRITE_W * 10
    draw.line([(x, 0), (x, preview_h)], fill=(80, 90, 100, 255), width=1)
baseline_y = (SPRITE_H - BASELINE_PADDING) * 10
draw.line([(0, baseline_y), (preview_w, baseline_y)], fill=(255, 100, 100, 120), width=1)
# Highlight the swapped slot with a thin yellow border
hx0 = FRAME_INDEX * SPRITE_W * 10
hx1 = (FRAME_INDEX + 1) * SPRITE_W * 10 - 1
draw.rectangle([hx0, 0, hx1, preview_h - 1], outline=(255, 200, 0, 180), width=2)
preview.save(PREVIEW_PATH, "PNG")
print(f"Wrote {PREVIEW_PATH} (swapped slot highlighted in yellow)")
