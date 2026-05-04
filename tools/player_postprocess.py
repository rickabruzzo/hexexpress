"""
player_postprocess.py — Hexpress Delivery player bee spritesheet (v2)

Takes the raw GPT Image 2.0 generation (9 bees on flat magenta, ~2172x724) and
produces:
  - assets/player.png        (180x30 RGBA, 9 sprites at 20x30 each, NEAREST downscale)
  - assets/player_preview_10x.png (1800x300 preview for retina review)

v2 changes from v1:
  - Sprite size bumped 16x24 -> 20x30 for better detail resolution
  - Chroma-key tolerance raised, plus alpha-edge erosion to kill anti-alias speckle
  - All sprites normalized to same target height (median bbox height) so animation
    doesn't pulse visually
  - All sprites aligned to a common baseline so the bee doesn't bob during idle

Pipeline per frame:
  1. Slice raw into 9 equal-width cells
  2. Chroma-key magenta with high tolerance + hard alpha threshold (kills edge fuzz)
  3. Find bounding box of solid pixels per cell
  4. Compute median bbox height across all cells -> global scale factor
  5. Scale each bee with the same factor (preserving relative size)
  6. Composite into strip with shared baseline alignment

Run from hexpress_delivery/tools/:
    python3 player_postprocess.py
"""

from PIL import Image, ImageDraw
from pathlib import Path

# ---- Config ----
RAW_PATH = Path(__file__).parent.parent / "raw_generations" / "player_raw.png"
OUT_PATH = Path(__file__).parent.parent / "assets" / "player.png"
PREVIEW_PATH = Path(__file__).parent.parent / "assets" / "player_preview_10x.png"

NUM_FRAMES = 9
SPRITE_W = 20
SPRITE_H = 30

# Brightness-independent magenta detection: a pixel is magenta-family if both
# R and B are meaningfully higher than G. This catches dark purple anti-alias
# leftovers as well as bright magenta. Bee colors (yellow, brown, cream, slate,
# black, white, blue) all have R<=B+gap or G>=R-gap, so they survive.
MAGENTA_GAP = 25  # how much R and B must each exceed G to count as magenta

ALPHA_HARD_THRESHOLD = 200
BASELINE_PADDING = 1

# ---- Load raw ----
if not RAW_PATH.exists():
    raise FileNotFoundError(
        f"Expected raw generation at {RAW_PATH}. "
        f"Save the GPT Image 2.0 output there as 'player_raw.png' and re-run."
    )

raw = Image.open(RAW_PATH).convert("RGBA")
RAW_W, RAW_H = raw.size
print(f"Loaded raw: {RAW_W}x{RAW_H}")

# ---- Step 1: Chroma-key + hard alpha threshold ----
def clean_background(img: Image.Image) -> Image.Image:
    img = img.convert("RGBA")
    pixels = img.load()
    w, h = img.size
    keyed = 0
    eroded = 0
    for y in range(h):
        for x in range(w):
            r, g, b, a = pixels[x, y]
            # Brightness-independent magenta-family detection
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

# ---- Step 2: Slice into cells ----
cell_w = RAW_W // NUM_FRAMES
print(f"Cell width: {cell_w} px ({NUM_FRAMES} cells, {RAW_W % NUM_FRAMES} px remainder)")

cells = []
for i in range(NUM_FRAMES):
    x0 = i * cell_w
    x1 = (i + 1) * cell_w if i < NUM_FRAMES - 1 else RAW_W
    cell = keyed.crop((x0, 0, x1, RAW_H))
    cells.append(cell)

# ---- Step 3: Get bbox per cell ----
bboxes = []
for i, cell in enumerate(cells):
    bbox = cell.getbbox()
    if bbox is None:
        print(f"  Frame {i}: no opaque pixels found!")
        bboxes.append(None)
        continue
    bw = bbox[2] - bbox[0]
    bh = bbox[3] - bbox[1]
    print(f"  Frame {i}: bbox={bbox}, size={bw}x{bh}")
    bboxes.append(bbox)

# ---- Step 4: Median height -> global scale factor ----
heights = [b[3] - b[1] for b in bboxes if b is not None]
median_h = sorted(heights)[len(heights) // 2]
print(f"\nMedian bbox height: {median_h} px (range: {min(heights)}-{max(heights)})")

target_h_px = SPRITE_H - BASELINE_PADDING
scale_factor = target_h_px / median_h
print(f"Scale factor: {scale_factor:.4f} (target height: {target_h_px} px)")

# ---- Step 5: Process each cell with global scale ----
def process_cell(cell: Image.Image, bbox, idx: int) -> Image.Image:
    if bbox is None:
        return Image.new("RGBA", (SPRITE_W, SPRITE_H), (0, 0, 0, 0))

    cropped = cell.crop(bbox)
    cw, ch = cropped.size

    new_w = max(1, int(cw * scale_factor))
    new_h = max(1, int(ch * scale_factor))
    new_w = min(new_w, SPRITE_W)
    new_h = min(new_h, SPRITE_H - BASELINE_PADDING)

    scaled = cropped.resize((new_w, new_h), Image.NEAREST)

    sprite = Image.new("RGBA", (SPRITE_W, SPRITE_H), (0, 0, 0, 0))
    paste_x = (SPRITE_W - new_w) // 2
    paste_y = SPRITE_H - BASELINE_PADDING - new_h
    sprite.paste(scaled, (paste_x, paste_y), scaled)

    print(f"  Frame {idx}: scaled {cw}x{ch} -> {new_w}x{new_h}, paste=({paste_x},{paste_y})")
    return sprite

print("\nProcessing cells with normalized scale...")
sprites = [process_cell(cell, bbox, i) for i, (cell, bbox) in enumerate(zip(cells, bboxes))]

# ---- Step 6: Composite ----
strip = Image.new("RGBA", (SPRITE_W * NUM_FRAMES, SPRITE_H), (0, 0, 0, 0))
for i, sprite in enumerate(sprites):
    strip.paste(sprite, (i * SPRITE_W, 0), sprite)

OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
strip.save(OUT_PATH, "PNG")
print(f"\nWrote {OUT_PATH} ({strip.size[0]}x{strip.size[1]}, RGBA)")

# 10x preview
preview_w = strip.size[0] * 10
preview_h = strip.size[1] * 10
preview = Image.new("RGBA", (preview_w, preview_h), (37, 48, 62, 255))
scaled_strip = strip.resize((preview_w, preview_h), Image.NEAREST)
preview.paste(scaled_strip, (0, 0), scaled_strip)

draw = ImageDraw.Draw(preview)
for i in range(1, NUM_FRAMES):
    x = i * SPRITE_W * 10
    draw.line([(x, 0), (x, preview_h)], fill=(80, 90, 100, 255), width=1)
baseline_y = (SPRITE_H - BASELINE_PADDING) * 10
draw.line([(0, baseline_y), (preview_w, baseline_y)], fill=(255, 100, 100, 120), width=1)

preview.save(PREVIEW_PATH, "PNG")
print(f"Wrote {PREVIEW_PATH} ({preview_w}x{preview_h}, with dividers and baseline)")
