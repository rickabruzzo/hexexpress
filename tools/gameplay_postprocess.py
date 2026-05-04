"""
gameplay_postprocess.py

Mac-side utility. Downscales a 320x240 source asset to 160x120 for use in
real-time gameplay on the badge. Reserved for assets that render every frame
during active play (background, HUD, etc.) where 320x240 native rendering
might pressure framerate per Decision C from the asset planning thread.

Pipeline:
  1. Open source PNG (320x240 or any 4:3 source).
  2. LANCZOS downscale to 160x120.
  3. Save as PNG.

Source aspect must be 4:3 (320x240 expected). If the source has a different
aspect, the script will warn and proceed with a stretched resize — which is
almost certainly wrong, so verify your source.

Usage:
    python3 tools/gameplay_postprocess.py <source.png> <output.png>

Examples:
    python3 tools/gameplay_postprocess.py \\
        hexpress_delivery/assets/hud.png \\
        hexpress_delivery/assets/hud.png

    python3 tools/gameplay_postprocess.py \\
        hexpress_delivery/assets/kybernia_bg.png \\
        hexpress_delivery/assets/kybernia_bg.png
"""

import sys
from PIL import Image

TARGET_W, TARGET_H = 160, 120
EXPECTED_RATIO = 320 / 240  # 1.3333


def postprocess(src_path, dst_path):
    src = Image.open(src_path).convert("RGBA")
    print(f"Source: {src.size} {src.mode} "
          f"(ratio {src.size[0]/src.size[1]:.4f})")

    src_ratio = src.size[0] / src.size[1]
    if abs(src_ratio - EXPECTED_RATIO) > 0.01:
        print(f"WARNING: Source aspect ratio {src_ratio:.4f} differs from "
              f"expected 4:3 ({EXPECTED_RATIO:.4f}). Output may be stretched.")

    final = src.resize((TARGET_W, TARGET_H), Image.LANCZOS)
    print(f"Resized to target: {final.size}")

    final.save(dst_path, "PNG", optimize=True)
    print(f"Wrote {dst_path}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python3 gameplay_postprocess.py "
              "<source.png> <output.png>")
        sys.exit(1)
    postprocess(sys.argv[1], sys.argv[2])