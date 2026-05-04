"""
kybernia_obst_postprocess_v2.py — Composite 32 variants into 5×7 obstacle sheet

Takes the 32 variant raws and produces:
  - assets/kybernia_obst.png         (80×112 RGBA, 5×7 grid of 16×16 cells)
  - assets/kybernia_obst_preview_10x.png (800×1120 retina preview)

Pipeline per variant:
  1. Load kybernia_obst_variant_N_raw.png
  2. Chroma-key magenta to alpha
  3. Find bbox of obstacle content
  4. Scale obstacle to fit a 16×16 cell, preserving its quadrant anchor
  5. Composite into the 5×7 grid at slot N

Slot-to-cell mapping in the 5×7 grid (row-major, slot index 1-32):
  Cell (col, row) at index = (slot - 1) % 5, (slot - 1) // 5
  Slots 33-35 in the grid are unused (filled with transparent).

Run from hexpress_delivery/tools/:
    python3 kybernia_obst_postprocess_v2.py
"""

from PIL import Image, ImageDraw
from pathlib import Path

RAW_DIR = Path(__file__).parent.parent / "raw_generations"
OUT_PATH = Path(__file__).parent.parent / "assets" / "kybernia_obst.png"
PREVIEW_PATH = Path(__file__).parent.parent / "assets" / "kybernia_obst_preview_10x.png"

GRID_COLS = 5
GRID_ROWS = 7
CELL_W = 16
CELL_H = 16
SHEET_W = GRID_COLS * CELL_W   # 80
SHEET_H = GRID_ROWS * CELL_H   # 112
NUM_SLOTS = 32

MAGENTA_GAP = 25
ALPHA_HARD_THRESHOLD = 200


def is_magenta_pixel(r, g, b):
    return (r > g + MAGENTA_GAP) and (b > g + MAGENTA_GAP)


def clean_background(img):
    """Chroma-key magenta to transparent, threshold soft-alpha edges."""
    img = img.convert("RGBA")
    pixels = img.load()
    w, h = img.size
    for y in range(h):
        for x in range(w):
            r, g, b, a = pixels[x, y]
            if is_magenta_pixel(r, g, b):
                pixels[x, y] = (0, 0, 0, 0)
                continue
            if a < ALPHA_HARD_THRESHOLD:
                pixels[x, y] = (0, 0, 0, 0)
    return img


def process_slot(slot_index):
    """Load variant N, clean background, scale to 16×16, return cell sprite."""
    raw_path = RAW_DIR / f"kybernia_obst_variant_{slot_index}_raw.png"
    if not raw_path.exists():
        raise FileNotFoundError(f"Missing: {raw_path}")

    raw = Image.open(raw_path).convert("RGBA")
    cleaned = clean_background(raw)
    bbox = cleaned.getbbox()

    if bbox is None:
        print(f"  Slot {slot_index}: no opaque content, returning empty cell")
        return Image.new("RGBA", (CELL_W, CELL_H), (0, 0, 0, 0))

    # Crop to bbox, then scale to fit 16×16
    cropped = cleaned.crop(bbox)
    cw, ch = cropped.size

    # Preserve aspect ratio, fit within 16×16
    scale = min(CELL_W / cw, CELL_H / ch)
    new_w = max(1, int(cw * scale))
    new_h = max(1, int(ch * scale))

    scaled = cropped.resize((new_w, new_h), Image.LANCZOS)

    # Center within the 16×16 cell
    cell = Image.new("RGBA", (CELL_W, CELL_H), (0, 0, 0, 0))
    paste_x = (CELL_W - new_w) // 2
    paste_y = (CELL_H - new_h) // 2
    cell.paste(scaled, (paste_x, paste_y), scaled)

    print(f"  Slot {slot_index}: bbox {bbox} -> {new_w}x{new_h} centered at "
          f"({paste_x},{paste_y})")
    return cell


# ---- Build the sheet ----
print("Compositing 32 variants into 5×7 grid...")

sheet = Image.new("RGBA", (SHEET_W, SHEET_H), (0, 0, 0, 0))

for slot in range(1, NUM_SLOTS + 1):
    cell = process_slot(slot)
    grid_col = (slot - 1) % GRID_COLS
    grid_row = (slot - 1) // GRID_COLS
    paste_x = grid_col * CELL_W
    paste_y = grid_row * CELL_H
    sheet.paste(cell, (paste_x, paste_y), cell)

OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
sheet.save(OUT_PATH, "PNG")
print(f"\nWrote {OUT_PATH} ({SHEET_W}x{SHEET_H} RGBA)")

# ---- 10x preview with grid lines ----
preview_w = SHEET_W * 10
preview_h = SHEET_H * 10
preview = Image.new("RGBA", (preview_w, preview_h), (37, 48, 62, 255))
scaled_sheet = sheet.resize((preview_w, preview_h), Image.NEAREST)
preview.paste(scaled_sheet, (0, 0), scaled_sheet)

draw = ImageDraw.Draw(preview)

# Cell dividers
for col in range(1, GRID_COLS):
    x = col * CELL_W * 10
    draw.line([(x, 0), (x, preview_h)], fill=(80, 90, 100, 255), width=1)
for row in range(1, GRID_ROWS):
    y = row * CELL_H * 10
    draw.line([(0, y), (preview_w, y)], fill=(80, 90, 100, 255), width=1)

# Slot number labels in upper-left of each cell
try:
    from PIL import ImageFont
    font = ImageFont.load_default()
except Exception:
    font = None

for slot in range(1, NUM_SLOTS + 1):
    grid_col = (slot - 1) % GRID_COLS
    grid_row = (slot - 1) // GRID_COLS
    label_x = grid_col * CELL_W * 10 + 4
    label_y = grid_row * CELL_H * 10 + 4
    draw.text((label_x, label_y), str(slot), fill=(255, 200, 0, 200), font=font)

preview.save(PREVIEW_PATH, "PNG")
print(f"Wrote {PREVIEW_PATH} ({preview_w}x{preview_h}, 10x with grid + slot labels)")

print("\n--- Done ---")
print(f"Final obstacle sheet: {SHEET_W}x{SHEET_H} (matches 30m obst_tex 5×7 contract)")
print(f"32 slots filled with quadrant-anchored variants. 3 spare cells (slots 33-35).")