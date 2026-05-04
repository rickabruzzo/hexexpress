"""
kybernia_wall_postprocess_v2.py — Hexpress Delivery wall texture sheet (single-tile generation)

Takes 8 individually-generated wall tile images (1024×1024 each on flat magenta)
and produces:
  - assets/kybernia_wall.png         (512×64 RGB, 8 tiles at 64×64 each)
  - assets/kybernia_wall_demo.png    (1536×64, three horizontal copies of each tile,
                                      stacked vertically — 8 demo rows total)
  - assets/kybernia_wall_preview_8x.png (4096×512, 8x scale of the full sheet)

Pipeline per tile:
  1. Load tile_N_raw.png
  2. Auto-crop magenta background — find bbox of non-magenta content,
     crop to that bbox (handles any magenta padding GPT adds beyond the wall surface)
  3. Apply tight horizontal seam blend (8px) as safety net
  4. LANCZOS downscale to 64×64
  5. Paste into final 512×64 strip at slot N

Run from hexpress_delivery/tools/:
    python3 kybernia_wall_postprocess_v2.py
"""

from PIL import Image, ImageDraw
from pathlib import Path

# ---- Config ----
RAW_DIR = Path(__file__).parent.parent / "raw_generations"
OUT_PATH = Path(__file__).parent.parent / "assets" / "kybernia_wall.png"
DEMO_PATH = Path(__file__).parent.parent / "assets" / "kybernia_wall_demo.png"
PREVIEW_PATH = Path(__file__).parent.parent / "assets" / "kybernia_wall_preview_8x.png"

NUM_TILES = 8
TILE_OUT_W = 64
TILE_OUT_H = 64
STRIP_OUT_W = TILE_OUT_W * NUM_TILES  # 512
STRIP_OUT_H = TILE_OUT_H               # 64

MAGENTA_GAP = 25
SEAM_BLEND_WIDTH_RAW = 8   # tight safety net; expecting tiles already seamless

def is_magenta_pixel(r, g, b):
    return (r > g + MAGENTA_GAP) and (b > g + MAGENTA_GAP)

def auto_crop_magenta(img: Image.Image) -> Image.Image:
    """Find bbox of non-magenta content and crop to it."""
    rgb = img.convert("RGB")
    pixels = rgb.load()
    w, h = rgb.size

    # Scan rows
    first_row = last_row = None
    for y in range(h):
        has_content = False
        for x in range(0, w, 8):
            if not is_magenta_pixel(*pixels[x, y]):
                has_content = True
                break
        if has_content:
            if first_row is None:
                first_row = y
            last_row = y

    # Scan cols
    first_col = last_col = None
    for x in range(w):
        has_content = False
        for y in range(0, h, 8):
            if not is_magenta_pixel(*pixels[x, y]):
                has_content = True
                break
        if has_content:
            if first_col is None:
                first_col = x
            last_col = x

    if first_row is None or first_col is None:
        raise RuntimeError("No non-magenta content found — image is all magenta?")

    return rgb.crop((first_col, first_row, last_col + 1, last_row + 1))


def seam_blend(cell: Image.Image, seam_w_param: int) -> Image.Image:
    cw, ch = cell.size
    seam_w = min(seam_w_param, cw // 4)
    blended = cell.copy()
    bp = blended.load()
    for y in range(ch):
        for x in range(seam_w):
            t = x / max(seam_w - 1, 1)
            lr, lg, lb = bp[x, y]
            x_right = cw - seam_w + x
            rr, rg, rb = bp[x_right, y]
            avg_r = (lr + rr) // 2
            avg_g = (lg + rg) // 2
            avg_b = (lb + rb) // 2
            bp[x, y] = (
                int(avg_r * (1 - t) + lr * t),
                int(avg_g * (1 - t) + lg * t),
                int(avg_b * (1 - t) + lb * t),
            )
            bp[x_right, y] = (
                int(avg_r * (1 - t) + rr * t),
                int(avg_g * (1 - t) + rg * t),
                int(avg_b * (1 - t) + rb * t),
            )
    return blended


# ---- Process each tile ----
print(f"Processing {NUM_TILES} wall tiles...\n")
processed_tiles = []

for n in range(1, NUM_TILES + 1):
    tile_path = RAW_DIR / f"kybernia_wall_tile_{n}_raw.png"
    if not tile_path.exists():
        raise FileNotFoundError(
            f"Expected {tile_path}. "
            f"Save the GPT generation for tile {n} there and re-run."
        )

    raw = Image.open(tile_path).convert("RGB")
    print(f"Tile {n}: loaded {raw.size}")

    cropped = auto_crop_magenta(raw)
    print(f"  Auto-cropped to {cropped.size}")

    blended = seam_blend(cropped, SEAM_BLEND_WIDTH_RAW)
    print(f"  Seam-blended {SEAM_BLEND_WIDTH_RAW} px each edge")

    final = blended.resize((TILE_OUT_W, TILE_OUT_H), Image.LANCZOS)
    print(f"  Downscaled to {final.size}")

    processed_tiles.append(final)

# ---- Composite strip ----
strip = Image.new("RGB", (STRIP_OUT_W, STRIP_OUT_H))
for i, tile in enumerate(processed_tiles):
    strip.paste(tile, (i * TILE_OUT_W, 0))

OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
strip.save(OUT_PATH, "PNG")
print(f"\nWrote {OUT_PATH} ({STRIP_OUT_W}x{STRIP_OUT_H} RGB)")

# ---- Demo: each tile self-tiled 3x, stacked vertically ----
demo_h = TILE_OUT_H * NUM_TILES
demo = Image.new("RGB", (TILE_OUT_W * 3, demo_h))
for i, tile in enumerate(processed_tiles):
    for j in range(3):
        demo.paste(tile, (j * TILE_OUT_W, i * TILE_OUT_H))
demo.save(DEMO_PATH, "PNG")
print(f"Wrote {DEMO_PATH} ({TILE_OUT_W * 3}x{demo_h}, all 8 tiles self-tiled 3x stacked)")

# ---- 8x preview of full strip with cell dividers ----
preview_w = STRIP_OUT_W * 8
preview_h = STRIP_OUT_H * 8
preview = strip.resize((preview_w, preview_h), Image.NEAREST)
draw = ImageDraw.Draw(preview)
for i in range(1, NUM_TILES):
    x = i * TILE_OUT_W * 8
    draw.line([(x, 0), (x, preview_h)], fill=(255, 50, 50), width=1)
preview.save(PREVIEW_PATH, "PNG")
print(f"Wrote {PREVIEW_PATH} ({preview_w}x{preview_h}, 8x w/ red cell dividers)")

print("\n--- Verification ---")
print(f"Open {DEMO_PATH} and inspect each row.")
print(f"  Each row shows one tile repeated 3 times.")
print(f"  Look for vertical seam lines at the 64px and 128px boundaries within each row.")
print(f"  Clean rows = that tile is seamless. Visible seams = that tile failed.")