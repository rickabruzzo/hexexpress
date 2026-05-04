"""
kybernia_obst_postprocess_v3.py — Composite 32 variants with QUADRANT-AWARE positioning

Same as v2 but pastes single-quadrant obstacles (slots 1-16) into the correct
quadrant of their 16×16 cell instead of centering. Multi-quadrant obstacles
(17-32) continue to be centered since they naturally span their roles.

Slot-to-quadrant mapping:
  Slots 1-4:   UL anchor (paste at (0, 0) of cell)
  Slots 5-8:   UR anchor (paste at (8, 0))
  Slots 9-12:  LL anchor (paste at (0, 8))
  Slots 13-16: LR anchor (paste at (8, 8))
  Slots 17-32: centered (multi-quadrant or full-half)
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
HALF_W = CELL_W // 2
HALF_H = CELL_H // 2
SHEET_W = GRID_COLS * CELL_W
SHEET_H = GRID_ROWS * CELL_H
NUM_SLOTS = 32

MAGENTA_GAP = 25
ALPHA_HARD_THRESHOLD = 200


def is_magenta_pixel(r, g, b):
    return (r > g + MAGENTA_GAP) and (b > g + MAGENTA_GAP)


def clean_background(img):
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


# Single-quadrant obstacles get an 11×11 target region anchored at their corner,
# allowing 3px of visual extension past the quadrant boundary toward cell center.
QUADRANT_TARGET_SIZE = 11

def quadrant_for_slot(slot):
    """Return the 16x16 cell paste-target box for the given slot.
    Single-quadrant slots paste into an 11x11 region anchored at their quadrant corner.
    Multi-quadrant slots paste into the full 16x16 cell.
    Returns (target_x, target_y, target_w, target_h).
    """
    s = QUADRANT_TARGET_SIZE
    if 1 <= slot <= 4:    # UL anchor
        return (0, 0, s, s)
    elif 5 <= slot <= 8:  # UR anchor
        return (CELL_W - s, 0, s, s)
    elif 9 <= slot <= 12: # LL anchor
        return (0, CELL_H - s, s, s)
    elif 13 <= slot <= 16: # LR anchor
        return (CELL_W - s, CELL_H - s, s, s)
    else:
        return (0, 0, CELL_W, CELL_H)


def process_slot(slot):
    raw_path = RAW_DIR / f"kybernia_obst_variant_{slot}_raw.png"
    if not raw_path.exists():
        raise FileNotFoundError(f"Missing: {raw_path}")

    raw = Image.open(raw_path).convert("RGBA")
    cleaned = clean_background(raw)
    bbox = cleaned.getbbox()
    if bbox is None:
        return Image.new("RGBA", (CELL_W, CELL_H), (0, 0, 0, 0))

    cropped = cleaned.crop(bbox)
    cw, ch = cropped.size

    # Get target paste region for this slot
    target_x, target_y, target_w, target_h = quadrant_for_slot(slot)

    # Scale to fit the target region while preserving aspect ratio
    scale = min(target_w / cw, target_h / ch)
    new_w = max(1, int(cw * scale))
    new_h = max(1, int(ch * scale))
    scaled = cropped.resize((new_w, new_h), Image.LANCZOS)

    # Center within the target region
    cell = Image.new("RGBA", (CELL_W, CELL_H), (0, 0, 0, 0))
    paste_x = target_x + (target_w - new_w) // 2
    paste_y = target_y + (target_h - new_h) // 2
    cell.paste(scaled, (paste_x, paste_y), scaled)

    quadrant_label = ("UL" if 1 <= slot <= 4 else
                      "UR" if 5 <= slot <= 8 else
                      "LL" if 9 <= slot <= 12 else
                      "LR" if 13 <= slot <= 16 else
                      "FULL")
    print(f"  Slot {slot} ({quadrant_label}): bbox {bbox} -> "
          f"{new_w}x{new_h} pasted at ({paste_x},{paste_y})")
    return cell


# ---- Build sheet ----
print("Compositing 32 variants into 5×7 grid (quadrant-aware)...")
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

# ---- 10x preview with grid lines and slot labels ----
preview_w = SHEET_W * 10
preview_h = SHEET_H * 10
preview = Image.new("RGBA", (preview_w, preview_h), (37, 48, 62, 255))
scaled_sheet = sheet.resize((preview_w, preview_h), Image.NEAREST)
preview.paste(scaled_sheet, (0, 0), scaled_sheet)

draw = ImageDraw.Draw(preview)
for col in range(1, GRID_COLS):
    x = col * CELL_W * 10
    draw.line([(x, 0), (x, preview_h)], fill=(80, 90, 100, 255), width=1)
for row in range(1, GRID_ROWS):
    y = row * CELL_H * 10
    draw.line([(0, y), (preview_w, y)], fill=(80, 90, 100, 255), width=1)

# Quadrant divider within each cell (faint)
for col in range(GRID_COLS):
    for row in range(GRID_ROWS):
        cell_x = col * CELL_W * 10
        cell_y = row * CELL_H * 10
        mid_x = cell_x + HALF_W * 10
        mid_y = cell_y + HALF_H * 10
        draw.line([(mid_x, cell_y), (mid_x, cell_y + CELL_H * 10)],
                  fill=(60, 70, 80, 120), width=1)
        draw.line([(cell_x, mid_y), (cell_x + CELL_W * 10, mid_y)],
                  fill=(60, 70, 80, 120), width=1)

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
print(f"Wrote {PREVIEW_PATH} ({preview_w}x{preview_h}, with quadrant dividers + slot labels)")

print("\n--- Done ---")
print(f"Final obstacle sheet: {SHEET_W}x{SHEET_H}")
print(f"Single-quadrant slots (1-16) are now correctly anchored to their quadrants.")
print(f"Multi-quadrant slots (17-32) remain centered.")