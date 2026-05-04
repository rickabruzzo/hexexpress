"""
intercom_postprocess.py

Mac-side utility. Converts a raw GPT Image 2.0 intercom generation into the
final deployable intercom.png for hexpress_delivery.

Pipeline:
  1. Open source PNG.
  2. Center-crop to exact 4:3 aspect ratio (handles any minor aspect drift
     from the generation model without squishing the portrait).
  3. Resize to 320x240 with LANCZOS resampling for clean vector downscale.
     (Unlike the HUD postprocess, this asset is NOT palette-quantized — the
     crisp cel-art aesthetic is the whole point and we preserve it as-is.)
  4. Save as PNG.

Usage:
    python3 tools/intercom_postprocess.py <source.png> <output.png>

Example:
    python3 tools/intercom_postprocess.py \\
        raw_generations/intercom_source.png \\
        hexpress_delivery/assets/intercom.png
"""

import sys
from PIL import Image

TARGET_W, TARGET_H = 320, 240
TARGET_RATIO = TARGET_W / TARGET_H  # 1.3333...


def center_crop_to_ratio(img, target_ratio):
    """Center-crop an image to exactly target_ratio (width/height)."""
    w, h = img.size
    current_ratio = w / h
    if abs(current_ratio - target_ratio) < 0.001:
        return img  # already correct aspect
    if current_ratio > target_ratio:
        # too wide — crop horizontally
        new_w = int(round(h * target_ratio))
        left = (w - new_w) // 2
        return img.crop((left, 0, left + new_w, h))
    else:
        # too tall — crop vertically
        new_h = int(round(w / target_ratio))
        top = (h - new_h) // 2
        return img.crop((0, top, w, top + new_h))


def postprocess(src_path, dst_path):
    src = Image.open(src_path).convert("RGB")
    print(f"Source: {src.size} {src.mode}  (ratio {src.size[0]/src.size[1]:.4f})")

    cropped = center_crop_to_ratio(src, TARGET_RATIO)
    print(f"Cropped to 4:3: {cropped.size}")

    final = cropped.resize((TARGET_W, TARGET_H), Image.LANCZOS)
    print(f"Resized to target: {final.size}")

    final.save(dst_path, "PNG", optimize=True)
    print(f"Wrote {dst_path}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python3 intercom_postprocess.py <source.png> <output.png>")
        sys.exit(1)
    postprocess(sys.argv[1], sys.argv[2])