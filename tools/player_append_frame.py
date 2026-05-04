"""
player_append_frame.py — Append a new frame to the end of player.png

Takes a newly-generated single-bee image (one bee on flat magenta) and adds it
as a new frame at the END of the existing player.png spritesheet, growing the
strip from N frames to N+1.

Frame index reference after this run (0-indexed):
  0: neutral
  1: neutral wings UP
  2: neutral wings MID
  3: neutral wings DOWN
  4: bank-left enter
  5: bank-left held
  6: bank-right enter
  7: bank-right held
  8: hit (recoil)
  9: boost (bee + cargo container) <-- newly appended

Pipeline:
  1. Load the new single-bee raw image
  2. Chroma-key magenta -> transparent (same logic as player_postprocess.py)
  3. Find bbox of the bee
  4. Scale to fit normalized height (matching existing strip's per-frame height)
  5. Center horizontally, baseline-align
  6. Create a NEW canvas one frame wider than the existing player.png
  7. Paste existing strip at (0, 0)
  8. Paste new frame at the end
  9. Save updated player.png

Run from hexpress_delivery/tools/:
    python3 player_append_frame.py
"""

from PIL import Image, ImageDraw
from pathlib import Path

# ---- Config ----
NEW_RAW_PATH = Path(__file__).parent.parent / "raw_generations" / "player_frame9_raw.png"
PLAYER_PATH = Path(__file__).parent.parent / "assets" / "player.png"
PREVIEW_PATH = Path(__file__).parent.parent / "assets" / "player_preview_10x.png"

# Must match player_postprocess.py
SPRITE_W = 20
SPRITE_H = 30
MAGENTA_GAP = 25
ALPHA_HARD_THRESHOLD = 200
BASELINE_PADDING = 1

# Normalized target sprite height — matches the value computed by
# player_postprocess.py for the median-height frame in the original 9-frame strip.
# From v3 run notes: target 29 px tall = SPRITE_H - BASELINE_PADDING.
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

# Confirm strip dimensions are sane
existing_w, existing_h = player.size
if existing_h != SPRITE_H:
    raise RuntimeError(
        f"Existing player.png height is {existing_h}, expected {SPRITE_H}. "
        f"Strip dimensions don't match config — aborting to avoid corruption."
    )
if existing_w % SPRITE_W != 0:
    raise RuntimeError(
        f"Existing player.png width {existing_w} is not divisible by {SPRITE_W}. "
        f"Cannot determine current frame count cleanly — aborting."
    )

current_frame_count = existing_w // SPRITE_W
new_frame_count = current_frame_count + 1
new_strip_w = new_frame_count * SPRITE_W
print(f"Current frame count: {current_frame_count}, will become {new_frame_count}")
print(f"New strip width: {new_strip_w}px")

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

# ---- Append into widened player.png ----
out = Image.new("RGBA", (new_strip_w, SPRITE_H), (0, 0, 0, 0))
# Paste existing N frames at (0, 0)
out.paste(player, (0, 0))
# Paste new frame at the end
new_slot_x = current_frame_count * SPRITE_W
out.paste(new_sprite, (new_slot_x, 0), new_sprite)

out.save(PLAYER_PATH, "PNG")
print(f"\nAppended frame {current_frame_count} (now last frame) to {PLAYER_PATH}")
print(f"Strip is now {out.size[0]}x{out.size[1]} ({new_frame_count} frames)")

# ---- Regenerate preview ----
preview_w = out.size[0] * 10
preview_h = out.size[1] * 10
preview = Image.new("RGBA", (preview_w, preview_h), (37, 48, 62, 255))
scaled_strip = out.resize((preview_w, preview_h), Image.NEAREST)
preview.paste(scaled_strip, (0, 0), scaled_strip)
draw = ImageDraw.Draw(preview)
for i in range(1, new_frame_count):
    x = i * SPRITE_W * 10
    draw.line([(x, 0), (x, preview_h)], fill=(80, 90, 100, 255), width=1)
baseline_y = (SPRITE_H - BASELINE_PADDING) * 10
draw.line([(0, baseline_y), (preview_w, baseline_y)], fill=(255, 100, 100, 120), width=1)
# Highlight the newly appended slot with a thin yellow border
hx0 = current_frame_count * SPRITE_W * 10
hx1 = (current_frame_count + 1) * SPRITE_W * 10 - 1
draw.rectangle([hx0, 0, hx1, preview_h - 1], outline=(255, 200, 0, 180), width=2)
preview.save(PREVIEW_PATH, "PNG")
print(f"Wrote {PREVIEW_PATH} (newly appended slot highlighted in yellow)")