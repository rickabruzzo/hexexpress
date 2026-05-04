# pick_textures_audit.py
# Run from hexpress_delivery/tools/
# Verifies the index → texture-index mapping for obstacle generation

import random
random.seed(42)  # deterministic for the audit

# Copy of pick_textures from 30m source for audit purposes
def pick_textures(index):
    tex1 = 0
    tex2 = 0
    coin = random.randint(0, 1)
    
    if index > 14: pass
    elif index == 0: pass
    elif index == 1: tex1 = random.randint(13, 16)
    elif index == 2: tex1 = random.randint(9, 12)
    elif index == 3:
        if coin:
            tex1 = random.randint(9, 12); tex2 = random.randint(13, 16)
        else:
            tex1 = random.randint(19, 20)
    elif index == 4: tex1 = random.randint(5, 8)
    elif index == 5:
        if coin:
            tex1 = random.randint(5, 8); tex2 = random.randint(13, 16)
        else:
            tex1 = random.randint(23, 24)
    elif index == 6:
        tex1 = random.randint(5, 8); tex2 = random.randint(9, 12)
    elif index == 7: tex1 = random.randint(25, 26)
    elif index == 8: tex1 = random.randint(1, 4)
    elif index == 9:
        tex1 = random.randint(1, 4); tex2 = random.randint(13, 16)
    elif index == 10:
        if coin:
            tex1 = random.randint(1, 4); tex2 = random.randint(9, 12)
        else:
            tex1 = random.randint(21, 22)
    elif index == 11: tex1 = random.randint(27, 28)
    elif index == 12:
        if coin:
            tex1 = random.randint(1, 4); tex2 = random.randint(5, 8)
        else:
            tex1 = random.randint(17, 18)
    elif index == 13: tex1 = random.randint(29, 30)
    elif index == 14: tex1 = random.randint(31, 32)
    
    return tex1, tex2

# Quadrant naming:
# UL = upper-left, UR = upper-right, LL = lower-left, LR = lower-right
# Index bit mask: 1=LR, 2=LL, 4=UR, 8=UL

quadrants_for_index = {
    0: [],                    # no obstacle
    1: ['LR'],                # single quadrant
    2: ['LL'],
    3: ['LL', 'LR'],          # two quadrants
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
    15: ['UL', 'UR', 'LL', 'LR'],  # all four (handled via index>14 = no obst)
}

print("Auditing pick_textures()...")
print(f"{'idx':<5}{'quadrants_filled':<25}{'texture_indices_returned'}")
print("-" * 70)

# Sample many runs to see all possible texture indices for each quadrant pattern
texture_index_map = {}  # map: tuple(sorted quadrants) -> set of texture indices

for index in range(16):
    quads = quadrants_for_index[index]
    quad_label = "+".join(quads) if quads else "(empty)"
    
    seen = set()
    for trial in range(200):
        random.seed(trial)
        t1, t2 = pick_textures(index)
        if t1: seen.add(t1)
        if t2: seen.add(t2)
    
    # Store by sorted quadrant key
    key = tuple(sorted(quads))
    if key not in texture_index_map:
        texture_index_map[key] = set()
    texture_index_map[key].update(seen)
    
    print(f"{index:<5}{quad_label:<25}{sorted(seen)}")

print("\n--- Texture index → quadrant role ---")
# Invert: for each texture index 1-32, what quadrants does it fill?
texture_role = {}  # texture_index -> quadrant set
for quads_key, tex_set in texture_index_map.items():
    for tex_idx in tex_set:
        if tex_idx not in texture_role:
            texture_role[tex_idx] = set(quads_key)
        else:
            # If a texture is used for multiple quadrant patterns, that's a problem
            existing = texture_role[tex_idx]
            if set(quads_key) != existing:
                print(f"WARNING: texture {tex_idx} used for both {existing} and {set(quads_key)}")

print(f"\n{'tex_idx':<10}{'fills_quadrants'}")
print("-" * 40)
for tex_idx in sorted(texture_role.keys()):
    quads = texture_role[tex_idx]
    print(f"{tex_idx:<10}{sorted(quads)}")