"""
asset_postprocess_v2.py

Mac-side utility. For any hexpress_delivery asset that does NOT need a
transparent center cutout (everything except hud.png).
"""

import sys
from PIL import Image

PALETTE_RGB = [
    (0, 0, 0),
    (37, 48, 62),
    (255, 176, 0),
    (249, 110, 16),
    (2, 152, 236),
    (107, 74, 43),
    (255, 255, 255),
]

TARGET_W, TARGET_H = 320, 240


def build_palette_image():
    pal_img = Image.new("P", (1, 1))
    flat = []
    for r, g, b in PALETTE_RGB:
        flat.extend([r, g, b])
    flat.extend([0] * (256 * 3 - len(flat)))
    pal_img.putpalette(flat)
    return pal_img


def count_unique_colors(img):
    return len(set(img.getdata()))


def postprocess(src_path, dst_path):
    src = Image.open(src_path).convert("RGB")
    print(f"[1] Source: {src.size} mode={src.mode} "
          f"unique_colors={count_unique_colors(src)}")

    pal_img = build_palette_image()
    quantized_p = src.quantize(palette=pal_img, dither=Image.Dither.NONE)
    quantized_rgb = quantized_p.convert("RGB")
    q_colors = count_unique_colors(quantized_rgb)
    print(f"[2] After quantize: unique_colors={q_colors}")
    if q_colors > 20:
        print(f"    WARNING: quantize did not collapse to palette. "
              f"Expected <=7, got {q_colors}. Aborting.")
        sys.exit(2)

    resized = quantized_rgb.resize(
        (TARGET_W, TARGET_H), Image.Resampling.NEAREST
    )
    r_colors = count_unique_colors(resized)
    print(f"[3] After resize to {TARGET_W}x{TARGET_H}: "
          f"unique_colors={r_colors}")

    print(f"[4] Saving {dst_path} mode={resized.mode}")
    resized.save(dst_path, "PNG")

    verify = Image.open(dst_path)
    print(f"[5] Verify: reopened mode={verify.mode} size={verify.size}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python3 asset_postprocess_v2.py <source.png> <output.png>")
        sys.exit(1)
    postprocess(sys.argv[1], sys.argv[2])