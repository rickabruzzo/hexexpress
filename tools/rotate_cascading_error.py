"""
rotate_cascading_error.py — Generate the four cascading-error variants by rotation

Takes the no-UL cascading error generation as a base and rotates it to produce
no-UR, no-LR, and no-LL variants. Saves all four to raw_generations.

Run from hexpress_delivery/tools/:
    python3 rotate_cascading_error.py
"""

from PIL import Image
from pathlib import Path

RAW_DIR = Path(__file__).parent.parent / "raw_generations"
SOURCE = RAW_DIR / "kybernia_obst_role_no-UL_raw.png"

if not SOURCE.exists():
    raise FileNotFoundError(f"Source not found: {SOURCE}")

base = Image.open(SOURCE).convert("RGBA")
print(f"Loaded source: {base.size}")

# Rotation map (counterclockwise positive in PIL):
#   no-UL → no-UR: rotate 90° CW = -90° in PIL = expand=False
#   no-UL → no-LR: rotate 180°
#   no-UL → no-LL: rotate 270° CW = -270° = 90° CCW in PIL

rotations = {
    "no-UR": -90,  # 90° clockwise
    "no-LR": 180,
    "no-LL": 90,   # 90° counterclockwise
}

for role, angle in rotations.items():
    rotated = base.rotate(angle, expand=False, fillcolor=(255, 0, 255, 255))
    out_path = RAW_DIR / f"kybernia_obst_role_{role}_raw.png"
    rotated.save(out_path)
    print(f"Wrote {out_path} (rotated {angle}°)")

print("\nDone. Four cascading-error variants ready in raw_generations/")