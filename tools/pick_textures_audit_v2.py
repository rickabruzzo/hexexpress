"""
pick_textures_audit_v2.py — Verify obstacle texture-to-quadrant mapping

Audits 30m's pick_textures() function to determine which quadrant role
each texture index (1-32) plays in the obstacle sprite sheet. The "role"
of a texture is computed as the INTERSECTION of all quadrant patterns
it appears in — i.e. the quadrant common to every pattern that uses it.

Run from hexpress_delivery/tools/:
    python3 pick_textures_audit_v2.py
"""

import random


# Copy of pick_textures from 30m source for audit purposes
def pick_textures(index):
    tex1 = 0
    tex2 = 0
    coin = random.randint(0, 1)

    if index > 14:
        pass
    elif index == 0:
        pass
    elif index == 1:
        tex1 = random.randint(13, 16)
    elif index == 2:
        tex1 = random.randint(9, 12)
    elif index == 3:
        if coin:
            tex1 = random.randint(9, 12)
            tex2 = random.randint(13, 16)
        else:
            tex1 = random.randint(19, 20)
    elif index == 4:
        tex1 = random.randint(5, 8)
    elif index == 5:
        if coin:
            tex1 = random.randint(5, 8)
            tex2 = random.randint(13, 16)
        else:
            tex1 = random.randint(23, 24)
    elif index == 6:
        tex1 = random.randint(5, 8)
        tex2 = random.randint(9, 12)
    elif index == 7:
        tex1 = random.randint(25, 26)
    elif index == 8:
        tex1 = random.randint(1, 4)
    elif index == 9:
        tex1 = random.randint(1, 4)
        tex2 = random.randint(13, 16)
    elif index == 10:
        if coin:
            tex1 = random.randint(1, 4)
            tex2 = random.randint(9, 12)
        else:
            tex1 = random.randint(21, 22)
    elif index == 11:
        tex1 = random.randint(27, 28)
    elif index == 12:
        if coin:
            tex1 = random.randint(1, 4)
            tex2 = random.randint(5, 8)
        else:
            tex1 = random.randint(17, 18)
    elif index == 13:
        tex1 = random.randint(29, 30)
    elif index == 14:
        tex1 = random.randint(31, 32)

    return tex1, tex2


# Quadrant naming:
# UL = upper-left, UR = upper-right, LL = lower-left, LR = lower-right
# Index bit mask in 30m: 1=LR, 2=LL, 4=UR, 8=UL

quadrants_for_index = {
    0: [],
    1: ['LR'],
    2: ['LL'],
    3: ['LL', 'LR'],
    4: ['UR'],
    5: ['UR', 'LR'],
    6: ['UR', 'LL'],
    7: ['UR', 'LL', 'LR'],
    8: ['UL'],
    9: ['UL', 'LR'],
    10: ['UL', 'LL'],
    11: ['UL', 'LL', 'LR'],
    12: ['UL', 'UR'],
    13: ['UL', 'UR', 'LR'],
    14: ['UL', 'UR', 'LL'],
    15: ['UL', 'UR', 'LL', 'LR'],
}


print("=" * 90)
print("Pass 1: per-index audit (which texture indices does pick_textures() return per index?)")
print("=" * 90)
print(f"{'idx':<5}{'quadrants_filled':<25}{'texture_indices_returned'}")
print("-" * 70)

texture_patterns = {}  # tex_idx -> list of quadrant-set patterns it appeared in

for index in range(16):
    quads = quadrants_for_index[index]
    quad_label = "+".join(quads) if quads else "(empty)"
    quad_set = frozenset(quads)

    seen = set()
    for trial in range(200):
        random.seed(trial)
        t1, t2 = pick_textures(index)
        if t1:
            seen.add(t1)
        if t2:
            seen.add(t2)

    for tex_idx in seen:
        texture_patterns.setdefault(tex_idx, []).append(quad_set)

    print(f"{index:<5}{quad_label:<25}{sorted(seen)}")


print()
print("=" * 90)
print("Pass 2: texture index -> quadrant role (intersection of all patterns it appears in)")
print("=" * 90)
print(f"{'tex_idx':<10}{'role (intersection)':<25}{'all_patterns_appeared_in'}")
print("-" * 90)

ambiguous_textures = []

for tex_idx in sorted(texture_patterns.keys()):
    patterns = texture_patterns[tex_idx]
    role = set(patterns[0])
    for p in patterns[1:]:
        role &= set(p)

    pattern_strs = sorted(set(
        "+".join(sorted(p)) if p else "(empty)" for p in patterns
    ))
    role_str = "+".join(sorted(role)) if role else "AMBIGUOUS"

    print(f"{tex_idx:<10}{role_str:<25}{pattern_strs}")

    if not role:
        ambiguous_textures.append(tex_idx)


print()
print("=" * 90)
print("Summary")
print("=" * 90)
if ambiguous_textures:
    print(f"WARNING: {len(ambiguous_textures)} texture(s) have AMBIGUOUS roles "
          f"(no single quadrant common to all their patterns):")
    print(f"  {ambiguous_textures}")
    print("These textures cannot be authored to a single quadrant role.")
else:
    print("All 32 texture indices have a clean single-quadrant role.")
    print("Safe to proceed with obstacle generation.")