"""
hud_postprocess.py

Mac-side utility. Converts a raw GPT Image 2.0 HUD bezel generation into the
final deployable hud.png for hexpress_delivery.

Pipeline:
  1. Open source PNG.
  2. Palette-quantize to the strict 7-color Neon Cel palette (snaps any
     color drift back to spec hex values).
  3. Resize to 320x240 with nearest-neighbor resampling (preserves hard
     edges and palette fidelity).
  4. Chroma-key the slate center region to transparent alpha so the game
     tunnel shows through the goggle viewport at runtime.
  5. Save as PNG with alpha.

Usage:
    python hud_postprocess.py <source.png> <output.png>
"""

import sys
from PIL import Image

# Neon Cel palette — 7 colors, locked.
# Leather brown is codified for strap/harness material only.
PALETTE_RGB = [
    (0, 0, 0),       # black       #000000  outlines
    (37, 48, 62),    # slate       #25303E  transparent center
    (255, 176, 0),   # honey       #FFB000  lens trim
    (249, 110, 16),  # tango       #F96E10  hardware accents
    (2, 152, 236),   # pacific     #0298EC  indicator dots
    (107, 74, 43),   # leather     #6B4A2B  strap segments
    (255, 255, 255), # white       #FFFFFF  highlights
]

TARGET_W, TARGET_H = 320, 240
SLATE_RGB = (37, 48, 62)


def build_palette_image():
    """Build a PIL palette image containing exactly our 7 colors."""
    pal_img = Image.new("P", (1, 1))
    flat = []
    for r, g, b in PALETTE_RGB:
        flat.extend([r, g, b])
    # Pad to 256 entries (PIL requires a full 768-byte palette).
    flat.extend([0] * (256 * 3 - len(flat)))
    pal_img.putpalette(flat)
    return pal_img


def postprocess(src_path, dst_path):
    src = Image.open(src_path).convert("RGB")
    print(f"Source: {src.size} {src.mode}")

    # Step 1: palette quantize (no dithering — we want flat regions).
    pal_img = build_palette_image()
    quantized = src.quantize(palette=pal_img, dither=Image.Dither.NONE)
    rgb = quantized.convert("RGB")

    # Step 2: resize to 320x240, nearest-neighbor to preserve palette exactly.
    resized = rgb.resize((TARGET_W, TARGET_H), Image.Resampling.NEAREST)

    # Step 3: chroma-key slate center -> transparent.
    rgba = resized.convert("RGBA")
    pixels = rgba.load()
    slate_count = 0
    for y in range(TARGET_H):
        for x in range(TARGET_W):
            r, g, b, _ = pixels[x, y]
            if (r, g, b) == SLATE_RGB:
                pixels[x, y] = (r, g, b, 0)
                slate_count += 1

    total = TARGET_W * TARGET_H
    pct = 100 * slate_count / total
    print(f"Transparent pixels: {slate_count}/{total} ({pct:.1f}%)")

    rgba.save(dst_path, "PNG")
    print(f"Wrote {dst_path}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python hud_postprocess.py <source.png> <output.png>")
        sys.exit(1)
    postprocess(sys.argv[1], sys.argv[2])