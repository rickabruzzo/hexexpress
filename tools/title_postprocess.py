"""
title_postprocess.py

Mac-side utility. Converts a raw GPT Image 2.0 title generation into the
final deployable title.png for hexpress_delivery.

Pipeline:
  1. Open source PNG.
  2. Center-crop to exact 4:3 aspect ratio.
  3. Resize to 320x240 with LANCZOS resampling.
  4. Save final PNG.

The Honeycomb logomark is NOT composited here. The app blits hc_logomark.png
at runtime onto the reserved empty slate square in the bottom-center of the
title screen. See title_coords.md for the blit coordinates.

Usage:
    python3 tools/title_postprocess.py <source.png> <output.png>
"""

import sys
from PIL import Image

TARGET_W, TARGET_H = 320, 240
TARGET_RATIO = TARGET_W / TARGET_H


def center_crop_to_ratio(img, target_ratio):
    w, h = img.size
    current_ratio = w / h
    if abs(current_ratio - target_ratio) < 0.001:
        return img
    if current_ratio > target_ratio:
        new_w = int(round(h * target_ratio))
        left = (w - new_w) // 2
        return img.crop((left, 0, left + new_w, h))
    else:
        new_h = int(round(w / target_ratio))
        top = (h - new_h) // 2
        return img.crop((0, top, w, top + new_h))


def postprocess(src_path, dst_path):
    src = Image.open(src_path).convert("RGB")
    print(f"Source: {src.size} {src.mode} "
          f"(ratio {src.size[0]/src.size[1]:.4f})")

    cropped = center_crop_to_ratio(src, TARGET_RATIO)
    print(f"Cropped to 4:3: {cropped.size}")

    final = cropped.resize((TARGET_W, TARGET_H), Image.LANCZOS)
    print(f"Resized to target: {final.size}")

    final.save(dst_path, "PNG", optimize=True)
    print(f"Wrote {dst_path}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python3 title_postprocess.py "
              "<source.png> <output.png>")
        sys.exit(1)
    postprocess(sys.argv[1], sys.argv[2])