"""
icon_generate.py — Hexpress Delivery launcher icon

Generates a 24x24 RGB PNG at native pixel resolution for BadgeOS launcher.
Design: three-quarter iso cargo container with Honeycomb logomark on front face.

Run from hexpress_delivery/tools/:
    python3 icon_generate.py

Output: ../assets/icon.png
"""

from PIL import Image, ImageDraw
from pathlib import Path

# ---- Honeycomb brand palette ----
SLATE   = (37, 48, 62)     # #25303E
HONEY   = (255, 176, 0)    # #FFB000
COBALT  = (2, 120, 205)    # #0278CD
PACIFIC = (2, 152, 236)    # #0298EC
TANGO   = (249, 110, 16)   # #F96E10
LIME    = (100, 186, 0)    # #64BA00
BLACK   = (0, 0, 0)
WHITE   = (255, 255, 255)

SIZE = 24

img = Image.new("RGB", (SIZE, SIZE), SLATE)
px = img.load()

# ---- Container silhouette ----
# Three-quarter iso: front face is a rectangle, top face is a parallelogram
# slanting up-right, right side face is a parallelogram going down-right.
#
# Geometry (24x24 grid, 0-indexed):
#   Front face:    x = 3..16  (14 wide), y = 7..21  (15 tall)
#   Top face:      slants from (3,7)-(16,7) up to (6,4)-(19,4)
#   Right side:    slants from (16,7)-(16,21) over to (19,4)-(19,18)
#
# Slant offset = 3 px right, 3 px up (clean 1:1 iso at this scale)

FRONT_X0, FRONT_X1 = 3, 16
FRONT_Y0, FRONT_Y1 = 7, 21
SLANT = 3

# --- Front face (Pacific blue) ---
for y in range(FRONT_Y0, FRONT_Y1 + 1):
    for x in range(FRONT_X0, FRONT_X1 + 1):
        px[x, y] = PACIFIC

# --- Top face (Honey yellow parallelogram) ---
# For each row y from FRONT_Y0-SLANT to FRONT_Y0-1 (i.e. 4..6),
# draw a horizontal span shifted right by (FRONT_Y0 - y) pixels.
for y in range(FRONT_Y0 - SLANT, FRONT_Y0):
    shift = FRONT_Y0 - y  # 3, 2, 1
    x0 = FRONT_X0 + shift
    x1 = FRONT_X1 + shift
    for x in range(x0, x1 + 1):
        px[x, y] = HONEY

# --- Right side face (Cobalt blue parallelogram) ---
# For each column x from FRONT_X1+1 to FRONT_X1+SLANT (i.e. 17..19),
# draw a vertical span shifted up by (x - FRONT_X1) pixels.
for x in range(FRONT_X1 + 1, FRONT_X1 + SLANT + 1):
    shift = x - FRONT_X1  # 1, 2, 3
    y0 = FRONT_Y0 - shift
    y1 = FRONT_Y1 - shift
    for y in range(y0, y1 + 1):
        px[x, y] = COBALT

# ---- Hazard stripe (simplified to single bold diagonal on front face) ----
# A 2-px-wide black diagonal from upper-left to lower-right of front face.
# At 24x24, the full stripe pattern dies — one strong slash reads better.
# Draw diagonal from (FRONT_X0, FRONT_Y1) up-right to (FRONT_X1, FRONT_Y0+8)
# Actually — skip the hazard stripe at this scale. It competes with the
# logomark for visual real estate and reads as noise. Pure container body
# + logomark is cleaner.

# ---- HC logomark on front face ----
# Four asymmetric flat-top hexagons. At 8x8 px the hex shape collapses,
# so we use 2x2 px squares of the right colors arranged in the canonical
# HC layout. This is a stylized "logomark at icon scale" — recognizable
# by color cluster, not literal hex geometry.
#
# Canonical HC logomark layout:
#   Pacific  — dominant, upper-right
#   Lime     — middle-left
#   Tango    — lower-left
#   Honey    — lower-right (smallest)
#
# Centered on front face: front face center is (9.5, 14).
# Place a 6x6 cluster centered there: x=7..12, y=11..16

# Logomark cluster anchor (top-left of 6x6 region)
LX, LY = 7, 11

# Pacific (upper-right, dominant — 3x3)
for dy in range(0, 3):
    for dx in range(3, 6):
        px[LX + dx, LY + dy] = PACIFIC

# Lime (middle-left — 2x2)
for dy in range(2, 4):
    for dx in range(0, 2):
        px[LX + dx, LY + dy] = LIME

# Tango (lower-left — 2x2)
for dy in range(4, 6):
    for dx in range(1, 3):
        px[LX + dx, LY + dy] = TANGO

# Honey (lower-right — 2x2, smallest in canon but same px count at this scale)
for dy in range(3, 5):
    for dx in range(3, 5):
        px[LX + dx, LY + dy] = HONEY

# ---- Black outline around full container silhouette ----
# Walk the outline: front face left edge, front bottom, front->side bottom diagonal,
# side right edge, side->top right diagonal, top edge, top->front left diagonal,
# front top edge.
#
# Easier approach: scan every pixel, if it's a container color and any 4-neighbor
# is SLATE (background), paint that neighbor BLACK. Then re-paint the corners to
# tighten the silhouette.

container_colors = {PACIFIC, COBALT, HONEY, LIME, TANGO}

# Build outline pixel list first, then apply, so we don't iterate over freshly-drawn outline.
outline_pixels = []
for y in range(SIZE):
    for x in range(SIZE):
        if px[x, y] not in container_colors:
            continue
        # Check 4-neighbors
        for nx, ny in ((x-1, y), (x+1, y), (x, y-1), (x, y+1)):
            if 0 <= nx < SIZE and 0 <= ny < SIZE:
                if px[nx, ny] == SLATE:
                    outline_pixels.append((nx, ny))

for (x, y) in outline_pixels:
    px[x, y] = BLACK

# ---- Save ----
out_path = Path(__file__).parent.parent / "assets" / "icon.png"
out_path.parent.mkdir(parents=True, exist_ok=True)
img.save(out_path, "PNG")
print(f"Wrote {out_path} ({SIZE}x{SIZE})")

# Also save a 10x preview for visual review (240x240, nearest-neighbor)
preview = img.resize((SIZE * 10, SIZE * 10), Image.NEAREST)
preview_path = Path(__file__).parent.parent / "assets" / "icon_preview_10x.png"
preview.save(preview_path, "PNG")
print(f"Wrote {preview_path} (preview, {SIZE*10}x{SIZE*10})")
