"""
cargo_postprocess.py

Mac-side utility. Converts a Photoshop-composited cargo banner generation
into the final deployable cargo.png for hexpress_delivery.

Pipeline:
  1. Open source PNG (GPT Image 2.0 banner generation with Honeycomb
     logomark composited onto the reserved rectangle in Photoshop).
  2. Center-crop to exact 2.67:1 banner aspect ratio.
  3. Resize to 320x120 with LANCZOS resampling.
  4. Save as PNG.

Usage:
    python3 tools/cargo_postprocess.py <source.png> <output.png>

Example:
    python3 tools/cargo_postprocess.py \\
        raw_generations/cargo_source.png \\
        hexpress_delivery/assets/cargo.png
"""

import sys
from PIL import Image

TARGET_W, TARGET_H = 320, 120
TARGET_RATIO = TARGET_W / TARGET_H  # 2.6667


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
    print(f"Cropped to 2.67:1: {cropped.size}")

    final = cropped.resize((TARGET_W, TARGET_H), Image.LANCZOS)
    print(f"Resized to target: {final.size}")

    final.save(dst_path, "PNG", optimize=True)
    print(f"Wrote {dst_path}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python3 cargo_postprocess.py "
              "<source.png> <output.png>")
        sys.exit(1)
    postprocess(sys.argv[1], sys.argv[2])