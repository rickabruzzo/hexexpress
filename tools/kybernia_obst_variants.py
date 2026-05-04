"""
kybernia_obst_variants.py — Generate programmatic variants of obstacle role templates

Takes the 12 obstacle role template images and produces variants via
in-place rotation, mirror flips, and color shifts — without changing
the quadrant role of each image. Output: 32 variant raws in raw_generations/,
named kybernia_obst_variant_{slot}_raw.png for slots 1-32.

Slot mapping (matches pick_textures audit):
  1-4   UL only
  5-8   UR only
  9-12  LL only
  13-16 LR only
  17-18 UL+UR (top half)
  19-20 LL+LR (bottom half)
  21-22 UL+LL (left half)
  23-24 UR+LR (right half)
  25-26 UR+LL+LR (no UL safe lane)
  27-28 UL+LL+LR (no UR safe lane)
  29-30 UL+UR+LR (no LL safe lane)
  31-32 UL+UR+LL (no LR safe lane)

Variant transformations:
  Slots 1-16 (single quadrant): original, in-place rotation, color shift, scale
  Slots 17-20 (horizontal halves): original, horizontal mirror flip
  Slots 21-22 (UL+LL): two distinct GPT generations (from regen mishap)
  Slots 23-24 (UR+LR): original, vertical flip
  Slots 25-32 (three-quadrant): original, color shift toward red

Run from hexpress_delivery/tools/:
    python3 kybernia_obst_variants.py
"""

from PIL import Image
from pathlib import Path

RAW_DIR = Path(__file__).parent.parent / "raw_generations"

# Magenta detection (same brightness-independent rule used elsewhere)
MAGENTA_GAP = 25


def is_magenta_pixel(r, g, b):
    return (r > g + MAGENTA_GAP) and (b > g + MAGENTA_GAP)


def find_content_bbox_with_quadrant(img, quadrant):
    """Find bbox of non-magenta content, clipped to a specific quadrant.
    Returns the bbox of obstacle content within that quadrant.
    Quadrant: 'UL', 'UR', 'LL', 'LR'."""
    rgb = img.convert("RGB")
    pixels = rgb.load()
    w, h = rgb.size
    half_w, half_h = w // 2, h // 2

    if quadrant == 'UL':
        x_range = (0, half_w)
        y_range = (0, half_h)
    elif quadrant == 'UR':
        x_range = (half_w, w)
        y_range = (0, half_h)
    elif quadrant == 'LL':
        x_range = (0, half_w)
        y_range = (half_h, h)
    elif quadrant == 'LR':
        x_range = (half_w, w)
        y_range = (half_h, h)
    else:
        raise ValueError(f"Unknown quadrant: {quadrant}")

    min_x, min_y = w, h
    max_x, max_y = 0, 0
    found = False

    for y in range(y_range[0], y_range[1]):
        for x in range(x_range[0], x_range[1], 4):
            r, g, b = pixels[x, y]
            if not is_magenta_pixel(r, g, b):
                min_x = min(min_x, x)
                min_y = min(min_y, y)
                max_x = max(max_x, x)
                max_y = max(max_y, y)
                found = True

    if not found:
        return None
    return (min_x, min_y, max_x + 1, max_y + 1)


def color_shift_red(img, intensity=0.15):
    """Shift Tango pixels toward Deep red. Intensity 0.0 = no shift, 1.0 = full red."""
    rgb = img.convert("RGB")
    pixels = rgb.load()
    w, h = rgb.size
    deep_red = (196, 45, 14)  # #C42D0E
    for y in range(h):
        for x in range(w):
            r, g, b = pixels[x, y]
            if r > 200 and 80 < g < 150 and b < 50:
                new_r = int(r * (1 - intensity) + deep_red[0] * intensity)
                new_g = int(g * (1 - intensity) + deep_red[1] * intensity)
                new_b = int(b * (1 - intensity) + deep_red[2] * intensity)
                pixels[x, y] = (new_r, new_g, new_b)
    return rgb.convert("RGBA")


def color_shift_honey(img, intensity=0.15):
    """Shift Tango pixels toward Honey (warmer/more yellow)."""
    rgb = img.convert("RGB")
    pixels = rgb.load()
    w, h = rgb.size
    honey = (255, 176, 0)
    for y in range(h):
        for x in range(w):
            r, g, b = pixels[x, y]
            if r > 200 and 80 < g < 150 and b < 50:
                new_r = int(r * (1 - intensity) + honey[0] * intensity)
                new_g = int(g * (1 - intensity) + honey[1] * intensity)
                new_b = int(b * (1 - intensity) + honey[2] * intensity)
                pixels[x, y] = (new_r, new_g, new_b)
    return rgb.convert("RGBA")


def rotate_in_quadrant(img, quadrant, angle_deg):
    """Rotate the obstacle content within its quadrant in-place.
    Preserves quadrant anchoring by extracting the quadrant, rotating it
    independently, and pasting back. Other quadrants remain untouched."""
    w, h = img.size
    half_w, half_h = w // 2, h // 2

    if quadrant == 'UL':
        box = (0, 0, half_w, half_h)
    elif quadrant == 'UR':
        box = (half_w, 0, w, half_h)
    elif quadrant == 'LL':
        box = (0, half_h, half_w, h)
    elif quadrant == 'LR':
        box = (half_w, half_h, w, h)
    else:
        raise ValueError(f"Unknown quadrant: {quadrant}")

    cropped = img.crop(box)
    rotated = cropped.rotate(angle_deg, resample=Image.BICUBIC,
                             fillcolor=(255, 0, 255, 255), expand=False)

    # Build the output: clean magenta canvas, paste original quadrants, paste rotated target
    result = Image.new("RGBA", img.size, (255, 0, 255, 255))
    for q in ('UL', 'UR', 'LL', 'LR'):
        if q == quadrant:
            continue
        if q == 'UL':
            qbox = (0, 0, half_w, half_h)
        elif q == 'UR':
            qbox = (half_w, 0, w, half_h)
        elif q == 'LL':
            qbox = (0, half_h, half_w, h)
        elif q == 'LR':
            qbox = (half_w, half_h, w, h)
        result.paste(img.crop(qbox), qbox)
    result.paste(rotated, box)
    return result


def scale_in_quadrant(img, quadrant, scale_factor):
    """Scale the obstacle content within its quadrant in-place, recentered."""
    w, h = img.size
    half_w, half_h = w // 2, h // 2

    if quadrant == 'UL':
        box = (0, 0, half_w, half_h)
    elif quadrant == 'UR':
        box = (half_w, 0, w, half_h)
    elif quadrant == 'LL':
        box = (0, half_h, half_w, h)
    elif quadrant == 'LR':
        box = (half_w, half_h, w, h)
    else:
        raise ValueError(f"Unknown quadrant: {quadrant}")

    cropped = img.crop(box)
    cw, ch = cropped.size
    new_w = int(cw * scale_factor)
    new_h = int(ch * scale_factor)
    scaled = cropped.resize((new_w, new_h), Image.LANCZOS)

    # Build output: magenta canvas + other quadrants unchanged + scaled quadrant centered
    result = Image.new("RGBA", img.size, (255, 0, 255, 255))
    for q in ('UL', 'UR', 'LL', 'LR'):
        if q == quadrant:
            continue
        if q == 'UL':
            qbox = (0, 0, half_w, half_h)
        elif q == 'UR':
            qbox = (half_w, 0, w, half_h)
        elif q == 'LL':
            qbox = (0, half_h, half_w, h)
        elif q == 'LR':
            qbox = (half_w, half_h, w, h)
        result.paste(img.crop(qbox), qbox)

    # Paste scaled into target quadrant, centered within the quadrant box
    paste_x = box[0] + (cw - new_w) // 2
    paste_y = box[1] + (ch - new_h) // 2
    result.paste(scaled, (paste_x, paste_y))
    return result


# ---- Generate variants ----

# Slots 1-4: UL only (cardinality hex)
print("Generating UL variants (slots 1-4)...")
ul = Image.open(RAW_DIR / "kybernia_obst_role_UL_raw.png").convert("RGBA")
ul.save(RAW_DIR / "kybernia_obst_variant_1_raw.png")
rotate_in_quadrant(ul, 'UL', 30).save(RAW_DIR / "kybernia_obst_variant_2_raw.png")
color_shift_honey(ul, 0.20).save(RAW_DIR / "kybernia_obst_variant_3_raw.png")
scale_in_quadrant(ul, 'UL', 0.95).save(RAW_DIR / "kybernia_obst_variant_4_raw.png")
print("  Slots 1-4 done")

# Slots 5-8: UR only (error shards)
print("Generating UR variants (slots 5-8)...")
ur = Image.open(RAW_DIR / "kybernia_obst_role_UR_raw.png").convert("RGBA")
ur.save(RAW_DIR / "kybernia_obst_variant_5_raw.png")
rotate_in_quadrant(ur, 'UR', 25).save(RAW_DIR / "kybernia_obst_variant_6_raw.png")
color_shift_red(ur, 0.20).save(RAW_DIR / "kybernia_obst_variant_7_raw.png")
scale_in_quadrant(ur, 'UR', 0.92).save(RAW_DIR / "kybernia_obst_variant_8_raw.png")
print("  Slots 5-8 done")

# Slots 9-12: LL only (alert beacon triangle)
print("Generating LL variants (slots 9-12)...")
ll = Image.open(RAW_DIR / "kybernia_obst_role_LL_raw.png").convert("RGBA")
ll.save(RAW_DIR / "kybernia_obst_variant_9_raw.png")
rotate_in_quadrant(ll, 'LL', -10).save(RAW_DIR / "kybernia_obst_variant_10_raw.png")
color_shift_honey(ll, 0.15).save(RAW_DIR / "kybernia_obst_variant_11_raw.png")
scale_in_quadrant(ll, 'LL', 0.90).save(RAW_DIR / "kybernia_obst_variant_12_raw.png")
print("  Slots 9-12 done")

# Slots 13-16: LR only (trace span block)
print("Generating LR variants (slots 13-16)...")
lr = Image.open(RAW_DIR / "kybernia_obst_role_LR_raw.png").convert("RGBA")
lr.save(RAW_DIR / "kybernia_obst_variant_13_raw.png")
rotate_in_quadrant(lr, 'LR', 15).save(RAW_DIR / "kybernia_obst_variant_14_raw.png")
color_shift_red(lr, 0.10).save(RAW_DIR / "kybernia_obst_variant_15_raw.png")
scale_in_quadrant(lr, 'LR', 0.93).save(RAW_DIR / "kybernia_obst_variant_16_raw.png")
print("  Slots 13-16 done")

# Slots 17-18: UL+UR top hazard row (mirror flip horizontally for variant 2)
print("Generating UL+UR variants (slots 17-18)...")
ul_ur = Image.open(RAW_DIR / "kybernia_obst_role_UL-UR_raw.png").convert("RGBA")
ul_ur.save(RAW_DIR / "kybernia_obst_variant_17_raw.png")
ul_ur.transpose(Image.FLIP_LEFT_RIGHT).save(RAW_DIR / "kybernia_obst_variant_18_raw.png")
print("  Slots 17-18 done")

# Slots 19-20: LL+LR bottom alert row (mirror flip horizontally)
print("Generating LL+LR variants (slots 19-20)...")
ll_lr = Image.open(RAW_DIR / "kybernia_obst_role_LL-LR_raw.png").convert("RGBA")
ll_lr.save(RAW_DIR / "kybernia_obst_variant_19_raw.png")
ll_lr.transpose(Image.FLIP_LEFT_RIGHT).save(RAW_DIR / "kybernia_obst_variant_20_raw.png")
print("  Slots 19-20 done")

# Slots 21-22: UL+LL left vertical spike (only v2 generation exists on disk)
# Use the same source for both, but apply a color shift to slot 21 to differentiate.
print("Generating UL+LL variants (slots 21-22)...")
ul_ll = Image.open(RAW_DIR / "kybernia_obst_role_UL-LL_v2_raw.png").convert("RGBA")
color_shift_red(ul_ll, 0.15).save(RAW_DIR / "kybernia_obst_variant_21_raw.png")
ul_ll.save(RAW_DIR / "kybernia_obst_variant_22_raw.png")
print("  Slots 21-22 done")

# Slots 23-24: UR+LR right vertical spike (vertical flip preserves the right-half anchor)
print("Generating UR+LR variants (slots 23-24)...")
ur_lr = Image.open(RAW_DIR / "kybernia_obst_role_UR-LR_raw.png").convert("RGBA")
ur_lr.save(RAW_DIR / "kybernia_obst_variant_23_raw.png")
ur_lr.transpose(Image.FLIP_TOP_BOTTOM).save(RAW_DIR / "kybernia_obst_variant_24_raw.png")
print("  Slots 23-24 done")

# Slots 25-26: no-UL (UR+LL+LR filled, UL safe)
print("Generating no-UL variants (slots 25-26)...")
no_ul = Image.open(RAW_DIR / "kybernia_obst_role_no-UL_raw.png").convert("RGBA")
no_ul.save(RAW_DIR / "kybernia_obst_variant_25_raw.png")
color_shift_red(no_ul, 0.20).save(RAW_DIR / "kybernia_obst_variant_26_raw.png")
print("  Slots 25-26 done")

# Slots 27-28: no-UR
print("Generating no-UR variants (slots 27-28)...")
no_ur = Image.open(RAW_DIR / "kybernia_obst_role_no-UR_raw.png").convert("RGBA")
no_ur.save(RAW_DIR / "kybernia_obst_variant_27_raw.png")
color_shift_red(no_ur, 0.20).save(RAW_DIR / "kybernia_obst_variant_28_raw.png")
print("  Slots 27-28 done")

# Slots 29-30: no-LL
print("Generating no-LL variants (slots 29-30)...")
no_ll = Image.open(RAW_DIR / "kybernia_obst_role_no-LL_raw.png").convert("RGBA")
no_ll.save(RAW_DIR / "kybernia_obst_variant_29_raw.png")
color_shift_red(no_ll, 0.20).save(RAW_DIR / "kybernia_obst_variant_30_raw.png")
print("  Slots 29-30 done")

# Slots 31-32: no-LR
print("Generating no-LR variants (slots 31-32)...")
no_lr = Image.open(RAW_DIR / "kybernia_obst_role_no-LR_raw.png").convert("RGBA")
no_lr.save(RAW_DIR / "kybernia_obst_variant_31_raw.png")
color_shift_red(no_lr, 0.20).save(RAW_DIR / "kybernia_obst_variant_32_raw.png")
print("  Slots 31-32 done")

print("\nAll 32 variants generated in raw_generations/")
print("Run kybernia_obst_postprocess_v2.py next to composite into the 5×7 grid.")