"""
kybernia_obst_postprocess.py — Hexpress Delivery obstacle tile sheet

Takes the raw GPT Image 2.0 generation (5 obstacles on flat magenta, ~1280x256)
and produces:
  - assets/kybernia_obst.png        (80x16 RGBA, 5 tiles at 16x16 each)
  - assets/kybernia_obst_preview_10x.png (800x160 retina preview with cell dividers)

CRITICAL DIFFERENCE from player_postprocess.py: these obstacles are anchored at
the BOTTOM of their cells (rising from the floor). We DON'T want vertical centering
in the sprite cell — we want bottom-alignment, so the bottom of every obstacle's
bbox sits flush against the bottom of its 16x16 sprite cell. This way, in game
code, blitting an obstacle to (x, top_wall_y + corridor_height - 16) puts the
floor-attachment edge exactly at the floor-wall surface.

Pipeline per cell:
  1. Slice raw into 5 equal-width cells
  2. Chroma-key magenta with brightness-independent rule (proven on player.png)
  3. Find bbox of obstacle (non-transparent pixels)
  4. Compute global scale factor based on median bbox HEIGHT across all cells
     (so all obstacles render at consistent visual scale)
  5. Scale obstacle preserving aspect ratio
  6. Composite into 16x16 cell with HORIZONTAL CENTER + BOTTOM ALIGNMENT

Run from hexpress_delivery/tools/:
    python3 kybernia_obst_postprocess.py
"""

from PIL import Image, ImageDraw
from pathlib import Path

# ---- Config ----
RAW_PATH = Path(__file__).parent.parent / "raw_generations" / "kybernia_obst_raw.png"
OUT_PATH = Path(__file__).parent.parent / "assets" / "kybernia_obst.png"
PREVIEW_PATH = Path(__file__).parent.parent / "assets" / "kybernia_obst_preview_10x.png"

NUM_TILES = 5
TILE_W = 16
TILE_H = 16

# Magenta detection (same brightness-independent rule as player_postprocess.py)
MAGENTA_GAP = 25
ALPHA_HARD_THRESHOLD = 200

# ---- Load raw ----
if not RAW_PATH.exists():
    raise FileNotFoundError(
        f"Expected raw at {RAW_PATH}. "
        f"Save GPT Image 2.0 output as 'kybernia_obst_raw.png' and re-run."
    )

raw = Image.open(RAW_PATH).convert("RGBA")
RAW_W, RAW_H = raw.size
print(f"Loaded raw: {RAW_W}x{RAW_H}")

# ---- Step 1: Chroma-key + alpha threshold ----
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

# ---- Step 2: Slice into cells ----
cell_w = RAW_W // NUM_TILES
print(f"Cell width: {cell_w} px ({NUM_TILES} cells, {RAW_W % NUM_TILES} px remainder)")

cells = []
for i in range(NUM_TILES):
    x0 = i * cell_w
    x1 = (i + 1) * cell_w if i < NUM_TILES - 1 else RAW_W
    cell = keyed.crop((x0, 0, x1, RAW_H))
    cells.append(cell)

# ---- Step 3: Get bbox per cell ----
bboxes = []
for i, cell in enumerate(cells):
    bbox = cell.getbbox()
    if bbox is None:
        print(f"  Tile {i}: no opaque pixels found!")
        bboxes.append(None)
        continue
    bw = bbox[2] - bbox[0]
    bh = bbox[3] - bbox[1]
    print(f"  Tile {i}: bbox={bbox}, size={bw}x{bh}")
    bboxes.append(bbox)

# ---- Step 4: Compute global scale based on median bbox height ----
# We want all obstacles to look similarly sized in the final output.
heights = [b[3] - b[1] for b in bboxes if b is not None]
median_h = sorted(heights)[len(heights) // 2]
print(f"\nMedian bbox height: {median_h} px (range: {min(heights)}-{max(heights)})")

# Target: median-height obstacle fills the full TILE_H (16 px).
# Obstacles taller than median will be slightly clipped; shorter will leave
# headroom at top of cell (which is fine — top of cell is empty/transparent
# above the obstacle).
target_h_px = TILE_H
scale_factor = target_h_px / median_h
print(f"Scale factor: {scale_factor:.4f} (target height: {target_h_px} px)")

# ---- Step 5: Process each cell with bottom-alignment ----
def process_cell(cell: Image.Image, bbox, idx: int) -> Image.Image:
    """Scale globally, center horizontally, BOTTOM-ALIGN to cell floor."""
    if bbox is None:
        return Image.new("RGBA", (TILE_W, TILE_H), (0, 0, 0, 0))

    cropped = cell.crop(bbox)
    cw, ch = cropped.size

    new_w = max(1, int(cw * scale_factor))
    new_h = max(1, int(ch * scale_factor))
    new_w = min(new_w, TILE_W)
    new_h = min(new_h, TILE_H)

    scaled = cropped.resize((new_w, new_h), Image.NEAREST)

    sprite = Image.new("RGBA", (TILE_W, TILE_H), (0, 0, 0, 0))
    paste_x = (TILE_W - new_w) // 2
    # BOTTOM ALIGNMENT: obstacle bottom edge sits at TILE_H (cell floor)
    paste_y = TILE_H - new_h
    sprite.paste(scaled, (paste_x, paste_y), scaled)

    print(f"  Tile {idx}: scaled {cw}x{ch} -> {new_w}x{new_h}, paste=({paste_x},{paste_y})")
    return sprite

print("\nProcessing cells with bottom-alignment...")
tiles = [process_cell(cell, bbox, i) for i, (cell, bbox) in enumerate(zip(cells, bboxes))]

# ---- Step 6: Composite into 80x16 strip ----
strip = Image.new("RGBA", (TILE_W * NUM_TILES, TILE_H), (0, 0, 0, 0))
for i, tile in enumerate(tiles):
    strip.paste(tile, (i * TILE_W, 0), tile)

OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
strip.save(OUT_PATH, "PNG")
print(f"\nWrote {OUT_PATH} ({strip.size[0]}x{strip.size[1]} RGBA)")

# ---- Preview at 10x with slate background, cell dividers, baseline marker ----
preview_w = strip.size[0] * 10
preview_h = strip.size[1] * 10
preview = Image.new("RGBA", (preview_w, preview_h), (37, 48, 62, 255))
scaled_strip = strip.resize((preview_w, preview_h), Image.NEAREST)
preview.paste(scaled_strip, (0, 0), scaled_strip)

draw = ImageDraw.Draw(preview)
# Cell divider lines
for i in range(1, NUM_TILES):
    x = i * TILE_W * 10
    draw.line([(x, 0), (x, preview_h)], fill=(80, 90, 100, 255), width=1)
# Floor baseline marker — where obstacles attach to the bottom wall
draw.line([(0, preview_h - 1), (preview_w, preview_h - 1)],
          fill=(255, 176, 0, 200), width=2)

preview.save(PREVIEW_PATH, "PNG")
print(f"Wrote {PREVIEW_PATH} ({preview_w}x{preview_h}, slate bg + dividers + Honey baseline)")
