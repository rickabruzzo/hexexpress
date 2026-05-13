import sys
import os

sys.path.insert(0, "/system/apps/hexpress_delivery")
os.chdir("/system/apps/hexpress_delivery")

badge.mode(HIRES | VSYNC)

# ---------- Top-level boot diagnostics --------------------------------------
# If anything below this point fails during module load (imports, asset loads,
# global initialization), catch the exception and write it to error.log before
# re-raising. This catches failures the bottom-of-file boot try/except can't,
# because those failures happen before that block is reached.

def _write_top_level_error(label, exc):
    try:
        with open("/error.log", "w") as _f:
            _f.write(f"=== {label} ===\n")
            _f.write(f"Type: {type(exc).__name__}\n")
            _f.write(f"Message: {str(exc)}\n")
            _f.write("\nTraceback:\n")
            sys.print_exception(exc, _f)
    except Exception:
        pass

try:
    import math
    import random
    import cutscene
    import time
except Exception as e:
    _write_top_level_error("IMPORT-TIME EXCEPTION", e)
    raise

try:
    hud = image.load("assets/hud.png")
    win = image.load("assets/win.png")
    game_over = SpriteSheet("assets/game_over.png", 5, 1)

    ark_font = pixel_font.load("/system/assets/fonts/nope.ppf")
    screen.font = ark_font
    screen.antialias = image.X4
except Exception as e:
    _write_top_level_error("ASSET-LOAD EXCEPTION", e)
    raise


class GameState:
    INTRO = 1
    PLAYING = 2
    GAME_OVER = 3
    WIN_SCREEN = 4


# It's a bit quicker to just store the diferent brightnesses for the distance shadow, so we list them here.
BRIGHTNESSES = (3.1875, 6.375, 9.5625, 12.75, 15.9375, 19.125, 22.3125, 25.5, 28.6875, 31.875, 35.0625, 38.25, 41.4375, 44.625, 47.8125, 51, 54.1875, 57.375, 60.5625, 63.75, 66.9375, 70.125, 73.3125, 76.5, 79.6875, 82.875, 86.0625, 89.25, 92.4375, 95.625, 98.8125, 102, 105.1875, 108.375, 111.5625, 114.75, 117.9375, 121.125, 124.3125, 127.5, 130.6875, 133.875, 137.0625, 140.25, 143.4375, 146.625, 149.8125, 153, 156.1875, 159.375, 162.5625, 165.75, 168.9375, 172.125, 175.3125, 178.5, 181.6875, 184.875, 188.0625, 191.25, 194.4375, 197.625, 200.8125, 204, 207.1875, 210.375, 213.5625, 216.75, 219.9375, 223.125, 226.3125, 229.5, 232.6875, 235.875, 239.0625, 242.25, 245.4375, 248.625, 251.8125, 255, 255, 251.8125, 248.625, 245.4375, 242.25, 239.0625, 235.875, 232.6875, 229.5, 226.3125, 223.125, 219.9375, 216.75, 213.5625, 210.375, 207.1875, 204, 200.8125, 197.625, 194.4375, 191.25, 188.0625, 184.875, 181.6875, 178.5, 175.3125, 172.125, 168.9375, 165.75, 162.5625, 159.375, 156.1875, 153, 149.8125, 146.625, 143.4375, 140.25, 137.0625, 133.875, 130.6875, 127.5, 124.3125, 121.125, 117.9375, 114.75, 111.5625, 108.375, 105.1875, 102, 98.8125, 95.625, 92.4375, 89.25, 86.0625, 82.875, 79.6875, 76.5, 73.3125, 70.125, 66.9375, 63.75, 60.5625, 57.375, 54.1875, 51, 47.8125, 44.625, 41.4375, 38.25, 35.0625, 31.875, 28.6875, 25.5, 22.3125, 19.125, 15.9375, 12.75, 9.5625, 6.375, 3.1875)
TEXTURE_SIZE = 64

# Here we're setting up texture packs that will be filled in when the game selects a level.
background = None
wall_tex = None
obst_tex = None
wall_variation = 0
player_sprites = SpriteSheet("assets/player.png", 9, 1)

# Setting up lots of variables that persist frame to frame.
movement_offset = 0
start_side_length = 3
z_offset = 0
screen_centre = vec2(screen.width / 2, screen.height / 2)
segment_multiplier = 2
num_segs = 6
default_z_increment = 0.10
z_increment = 0.10
target_fps = 13
pixel_doubling = False
collision_debug = False
include_obstacle = False
game_state = GameState.INTRO
level_start_time = 0
level_segments_total = 0
level_segments_passed = 0
congrat_choice = ""
final_time = 0
start_screen = 0
fade_counter = 255

# Latency stamina system tunables. These code defaults are overridden by
# config.json values at init_game() time. ALWAYS update both together —
# config.json silently wins at runtime in BadgeOS.
latency = 100.0
latency_max = 100.0
boost_drain_rate = 0.077
cache_flush_rate = 5.0
hit_drain_amount = 25.0
target_distance_min = 100
target_distance_max = 200


# The level just stores the name and how much we want the walls to vary.
class Level:
    def __init__(self, texture_pack, wall_variation):
        self.texture_pack = texture_pack
        self.wall_variation = wall_variation


# Just one level defined at the moment, more to come
levels = [Level("kybernia", 0)]


# Builds the five-scene intro cutscene. Returns a list of CutsceneScreen
# instances in the order they play. Image names are basenames without the
# .png extension; cutscene.Cutscene.draw() handles the assets/ prefix and
# the .png suffix.
def build_intro_cutscene():
    scene1 = cutscene.CutsceneScreen(
        "title",
        "",
        cutscene.CutsceneLayout.img_full,
        ark_font,
    )
    scene2 = cutscene.CutsceneScreen(
        "intercom",
        "Bee. Charity here. We've got a hot package on the queue. You're cleared for Kybernia. Don't blow your latency budget.",
        cutscene.CutsceneLayout.img_full,
        ark_font,
    )
    scene3 = cutscene.CutsceneScreen(
        "cargo",
        "Today's payload: live trace data. Time-sensitive. Customers are waiting on the other end of this delivery.",
        cutscene.CutsceneLayout.img_btm,
        ark_font,
    )
    scene4 = cutscene.CutsceneScreen(
        "level_kybernia",
        "Destination: Kybernia. The grid runs hot tonight. Watch for blockers in the tunnel.",
        cutscene.CutsceneLayout.img_full,
        ark_font,
    )
    scene5 = cutscene.CutsceneScreen(
        "package_load",
        "Controls: A/C bank left/right. Up/Down for vertical. B to boost - but boost burns latency. Cache primed. Go!",
        cutscene.CutsceneLayout.img_top,
        ark_font,
    )
    return [scene1, scene2, scene3, scene4, scene5]


# This resets everything back to its starting conditions, including loading in level textures and picking the random values for the cargo, level and distance.
def init_game():
    global z_increment, z_offset, player, background, wall_tex, obst_tex, wall_variation, intro_cutscene, level_segments_passed, level_segments_total, congrat_choice, start_screen, fade_counter, latency, latency_max, boost_drain_rate, cache_flush_rate, hit_drain_amount, target_distance_min, target_distance_max, default_z_increment

    # Override code defaults with config.json values, if present. Silently
    # fall back to code defaults on any failure (missing file, bad JSON, etc).
    try:
        import json
        with open("config.json", "r") as f:
            cfg = json.load(f)
        if "latency_max" in cfg:
            latency_max = cfg["latency_max"]
        if "boost_drain_rate" in cfg:
            boost_drain_rate = cfg["boost_drain_rate"]
        if "cache_flush_rate" in cfg:
            cache_flush_rate = cfg["cache_flush_rate"]
        if "hit_drain_amount" in cfg:
            hit_drain_amount = cfg["hit_drain_amount"]
        if "target_distance_min" in cfg:
            target_distance_min = cfg["target_distance_min"]
        if "target_distance_max" in cfg:
            target_distance_max = cfg["target_distance_max"]
        if "default_z_increment" in cfg:
            default_z_increment = cfg["default_z_increment"]
    except Exception:
        pass

    level_seed = random.randint(0, len(levels) - 1)
    current_level = levels[level_seed]
    background = image.load(f"assets/{current_level.texture_pack}_bg.png")
    wall_tex = SpriteSheet(f"assets/{current_level.texture_pack}_wall.png", 8, 1)
    obst_tex = SpriteSheet(f"assets/{current_level.texture_pack}_obst.png", 5, 7)
    start_screen = True
    fade_counter = 255
    wall_variation = current_level.wall_variation
    level_segments_passed = 0
    level_segments_total = random.randint(target_distance_min, target_distance_max)
    intro_cutscene = cutscene.Cutscene(build_intro_cutscene())
    congrat_text = [
        "Cache flushed. Next delivery on the queue.",
        "Clean run, Bee. Hive's proud.",
        "Latency held. That's how it's done.",
        "Smooth as honey, Bee.",
    ]
    congrat_choice = congrat_text[random.randint(0, len(congrat_text) - 1)]
    latency = latency_max

    create_centre_points()
    z_increment = default_z_increment
    z_offset = 0
    player = Player()


# Just a little utility method to get the xy coordinates given a single index (reading l-r then t-b)
def get_sprite(spritesheet, w, index):
    x = index % w
    y = math.floor(index / w)
    return spritesheet.sprite(x, y)


# Defining the tunnel segment class, which stores the coordinates of its centre, corners, side length and
# its texture (randomly decided when the segment is created), as well as what obstacle(s) it has in it and their textures.
class Segment:
    def __init__(self, side, centre, offset_x, offset_y, obst, collision=True):
        self.ul = vec2(0, 0)
        self.ur = vec2(0, 0)
        self.ll = vec2(0, 0)
        self.lr = vec2(0, 0)
        self.offset_x = offset_x
        self.offset_y = offset_y
        self.centre = centre
        self.radius = side
        self.texture_l = random.randint(0, 7)
        self.texture_r = random.randint(0, 7)
        self.obst = obst
        self.collision = collision
        self.obst_texture_1, self.obst_texture_2 = pick_textures(obst)

    # Refreshing doesn't actually take any external parameters, they all do the
    # same thing, slowly get bigger over time.
    def refresh(self):
        self.radius += (self.radius * segment_multiplier * z_increment) / 2
        x_focus = screen.width - player.x
        y_focus = screen.height - player.y

        x_dist = x_focus - screen_centre.x
        y_dist = y_focus - screen_centre.y

        x_dist *= (self.radius) / 140
        y_dist *= (self.radius) / 140

        x_dist += self.radius * self.offset_x / 200
        y_dist += self.radius * self.offset_y / 200

        x = screen_centre.x + x_dist
        y = screen_centre.y + y_dist

        self.centre = vec2(x, y)
        self.ul = vec2(self.centre.x - self.radius, self.centre.y - self.radius)
        self.ur = vec2(self.centre.x + self.radius, self.centre.y - self.radius)
        self.ll = vec2(self.centre.x - self.radius, self.centre.y + self.radius)
        self.lr = vec2(self.centre.x + self.radius, self.centre.y + self.radius)

    # Draw just draws lines around the tunnel segment. We don't use it except for the floor.
    def draw(self):
        screen.pen = color.rgb(255, 255, 255, 50)
        # screen.line(self.ul, self.ur)
        # screen.line(self.ur, self.lr)
        screen.line(self.lr, self.ll)
        # screen.line(self.ll, self.ul)


# Sets up an initial array of segments for the start of the level.
@micropython.native
def create_centre_points():
    global segments
    segments = []
    side_length = start_side_length
    centre_point = screen_centre
    for i in range(num_segs):
        new_length = side_length * segment_multiplier * i
        segment = Segment(new_length, centre_point, 0, 0, 0, False)
        segments.append(segment)
        side_length = new_length

    return segments


# Basically just a slightly long winded way of picking a texture depending on which of the sixteen combinations of filled in squares
# a given segment has. It returns an index or two to the obstacles spritesheet. It's deciding randomly which of the multiple sprites
# to use for each combination of squares, as well as to use a single merged image or separate ones filling each quadrant.
@micropython.native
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


# The Player class. Position, physics, and a single-sprite-per-frame draw
# driven by player state (idle / banking / boost / recoil). Hexpress uses a
# 9-frame strip rather than 30m's runtime composite.
class Player:
    def __init__(self):
        self.x = screen_centre.x
        self.y = screen_centre.y + 40
        self.x_speed = 0
        self.y_speed = 0
        self.x_accel = 0
        self.y_accel = 0
        self.ul = False
        self.ur = False
        self.ll = False
        self.lr = False
        self.x_window = 12
        self.y_window = 15
        self.boost = False

        # Hexpress frame-state tracking
        self._idle_phase = 0       # counter for idle wing-flap cycle
        self._bank_timer = 0       # frames since last horizontal input (enter vs held bank)
        self._recoil_timer = 0     # frames remaining in hit/recoil pose
        self._hit_cooldown = 0     # frames where collisions are suppressed (anti-rehit)
        self._segment_was_clean = True  # set False on hit; used by cache-flush regen

    # Refresh moves the player on the screen according to the controls.
    def refresh(self):
        self.x_speed += self.x_accel
        self.y_speed += self.y_accel

        self.x += self.x_speed
        self.y += self.y_speed

        if self.x > 210 or self.x < 110:
            self.x_speed *= -1
            self.x_accel = 0

        if self.y > 160 or self.y < 80:
            self.y_speed *= -1
            self.y_accel = 0

        self.x_speed /= 2
        self.y_speed /= 2
        self.x_accel /= 2
        self.y_accel /= 2

        rocket_offset = (self.x - screen_centre.x) * 0.1
        self.x_window = 12 - abs(rocket_offset) * 0.4

        # Hexpress frame-state advance
        self._idle_phase = (self._idle_phase + 1) % 240
        if self._recoil_timer > 0:
            self._recoil_timer -= 1
        if self._hit_cooldown > 0:
            self._hit_cooldown -= 1
        if abs(self.x_speed) > 0.5:
            self._bank_timer += 1
        else:
            self._bank_timer = 0

    # This method just sets four flags to say whether you're overlapping each of the four
    # quadrants relative to the supplied segment.
    def calc_collision_boxes(self, segment):
        self.ul = self.x < segment.centre.x + self.x_window and self.y < segment.centre.y + self.y_window
        self.ur = self.x > segment.centre.x - self.x_window and self.y < segment.centre.y + self.y_window
        self.ll = self.x < segment.centre.x + self.x_window and self.y > segment.centre.y - self.y_window
        self.lr = self.x > segment.centre.x - self.x_window and self.y > segment.centre.y - self.y_window

    # Records a hit: drains latency, triggers recoil pose, opens an anti-rehit cooldown.
    # No-op if a cooldown is already in flight (prevents one obstacle pass from re-firing
    # across multiple frames).
    def register_hit(self):
        if self._hit_cooldown > 0:
            return
        global latency
        latency = max(0.0, latency - hit_drain_amount)
        self._recoil_timer = 10
        self._hit_cooldown = 13
        self._segment_was_clean = False

    # Pick a single frame from the 9-frame strip based on player state. Precedence:
    # recoil > boost > banking > idle. Banking has a brief "enter" pose (frames 3/5)
    # for the first few frames, then settles into the "held" pose (frames 4/6).
    # Idle is a 4-step wing-flap loop (0,1,2,1) advanced one pose every 6 frames.
    def draw(self):
        # Boost halo — translucent honey glow behind sprite while boosting.
        if self.boost:
            screen.pen = color.rgb(255, 176, 0, 120)  # Honey, alpha 120/255
            screen.rectangle(int(self.x - 22), int(self.y - 32), 44, 64)

        if self._recoil_timer > 0:
            frame = 8
        elif self.boost:
            frame = 7
        elif self.x_speed < -0.5:
            if self._bank_timer < 4:
                frame = 3
            else:
                frame = 4
        elif self.x_speed > 0.5:
            if self._bank_timer < 4:
                frame = 5
            else:
                frame = 6
        else:
            idle_pose = (self._idle_phase // 6) % 4
            frame = (0, 1, 2, 1)[idle_pose]

        screen.blit(player_sprites.sprite(frame, 0), rect(int(self.x - 20), int(self.y - 30), 40, 60))


# This checks the collision of the segment the player is flying through with their collision boxes.
def check_collision():
    segment = segments[-3]
    player.calc_collision_boxes(segment)

    if not segment.collision:
        return False
    if player.ul and segment.obst in (8, 9, 10, 11, 12, 13, 14):
        return True
    if player.ur and segment.obst in (4, 5, 6, 7, 12, 13, 14):
        return True
    if player.ll and segment.obst in (2, 3, 6, 7, 10, 11, 14):
        return True
    if player.lr and segment.obst in (1, 3, 5, 7, 9, 11, 13):
        return True
    return False


# Takes four points and draws vertical strips between them, sampling the texture for each one.
# It then also draws a semitransparent black line over it to darken the texture more toward the centre of the screen.
#
# BUG FIX vs. 30m: 30m indexes BRIGHTNESSES[x_pos] directly. At 30m's native 160 width
# that's safe; at Hexpress's 320 width, x_pos can reach 319 but BRIGHTNESSES has only
# 160 entries, which would IndexError and crash the renderer. We map x_pos // 2 onto
# the 0–159 brightness space, with a defensive min() clamp for floating-point edges.
@micropython.native
def draw_wall(image, topleft, bottomleft, topright, bottomright, tex):
    width = topright.x - topleft.x
    tile = wall_tex.sprite(tex, 0)
    for i in range(width):
        x_pos = math.floor(topleft.x + i)
        if x_pos > 0 and x_pos < screen.width:
            t = i / width
            toppoint = topleft.y + ((topright.y - topleft.y) * t)
            bottompoint = math.floor(bottomleft.y + ((bottomright.y - bottomleft.y) * t))
            image.blit_vspan(tile, x_pos, toppoint, bottompoint - toppoint, t, 0.0, t, 1.0)
            seg_brightness = BRIGHTNESSES[min(x_pos // 2, 159)]
            screen.pen = color.rgb(0, 0, 0, seg_brightness)
            screen.line(vec2(x_pos, toppoint), vec2(x_pos, bottompoint))


# Just calculates the time since the start of gameplay.
def calc_time():
    current_time = time.ticks_ms()
    elapsed = current_time - level_start_time
    ms = elapsed % 1000
    _, _, _, _, minute, sec, _, _ = time.gmtime(int(elapsed / 1000))
    return minute, sec, ms


# The loop to render the tunnel and obstacles.
# For each segment of the tunnel, we take the side walls of it and the segment behind it, draw_wall() between them with the texture,
# and blit that segment's obstacle, if any, to the screen.
@micropython.native
def render_gameplay():
    screen.blit(background, rect(0, 0, screen.width, screen.height))

    for segment in segments:
        segment.refresh()

    for i in range(len(segments) - 2):
        inner = segments[i]
        outer = segments[i + 1]
        inner.draw()

        if inner.ul.x > 0:
            draw_wall(screen, outer.ul, outer.ll, inner.ul, inner.ll, inner.texture_l)
        if inner.ur.x < screen.width:
            draw_wall(screen, inner.ur, inner.lr, outer.ur, outer.lr, inner.texture_r)

        if i == 0:
            screen.pen = color.rgb(0, 0, 0)
            horizon = shape.custom([inner.ul, inner.ur, inner.lr, inner.ll])
            screen.shape(horizon)

        if inner.obst_texture_1 > 0:
            screen.blit(get_sprite(obst_tex, 5, inner.obst_texture_1), rect(inner.ul.x, inner.ul.y, inner.radius * 2, inner.radius * 2))
        if inner.obst_texture_2 > 0:
            screen.blit(get_sprite(obst_tex, 5, inner.obst_texture_2), rect(inner.ul.x, inner.ul.y, inner.radius * 2, inner.radius * 2))

    player.draw()

    draw_hud()


# Hexpress HUD: blit the goggle-bezel asset over the top of the gameplay frame,
# then code-paint the latency bar (top of cutout), time readout (bottom of cutout),
# and course-progress bar (bottom band). Bezel surround is opaque RGBA so any
# wall/obstacle pixels that bled into bezel territory get correctly hidden.
def draw_hud():
    # 1. Bezel overlay — covers the full screen; transparent in the gameplay window.
    screen.blit(hud, rect(0, 0, screen.width, screen.height))

    # 2. Latency bar (top of cutout). 240px wide, 6px tall, at (40, 32).
    #    Background is Slate; foreground color ramps by latency percentage.
    screen.pen = color.rgb(37, 48, 62)  # Slate #25303E
    screen.rectangle(40, 32, 240, 6)

    fill_width = int((latency / latency_max) * 240)
    if fill_width > 0:
        latency_pct = (latency / latency_max) * 100
        if latency_pct >= 75:
            screen.pen = color.rgb(100, 186, 0)   # Lime
        elif latency_pct >= 50:
            screen.pen = color.rgb(255, 176, 0)   # Honey
        elif latency_pct >= 25:
            screen.pen = color.rgb(249, 110, 16)  # Tango
        else:
            screen.pen = color.rgb(196, 45, 14)   # deep red
        # Boost pulse: alternate to white every other tick-pair while boosting.
        if player.boost and (badge.ticks // 60) % 2 == 0:
            screen.pen = color.rgb(255, 255, 255)
        screen.rectangle(40, 32, fill_width, 6)

    # 3. Time readout, Honey, centered at y=210 (above the bottom bezel band).
    minute, sec, ms = calc_time()
    minute = str(minute)
    sec = str(sec)
    minute = ("0" * (2 - len(minute))) + minute
    sec = ("0" * (2 - len(sec))) + sec
    text = f"Time {minute}:{sec}"

    screen.font = ark_font
    screen.pen = color.rgb(255, 176, 0)  # Honey
    w, _ = screen.measure_text(text)
    screen.text(text, vec2((screen.width - w) / 2, 38))

    # 4. Course-progress bar (bottom band). 240px wide, 2px tall, at (40, 234).
    #    Background Slate, foreground always Lime (distance is a positive metric).
    screen.pen = color.rgb(37, 48, 62)  # Slate
    screen.rectangle(40, 234, 240, 2)

    if level_segments_total > 0:
        course_progress = int((level_segments_passed / level_segments_total) * 240)
        screen.pen = color.rgb(100, 186, 0)  # Lime
        screen.rectangle(40, 234, course_progress, 2)


def draw_speed_lines():
    # 8 horizontal cyan-white streaks at varying Y positions and lengths,
    # scrolling across the screen. Active only during boost.
    screen.pen = color.rgb(150, 220, 255, 180)  # Pacific-ish cyan, semi-transparent
    base = badge.ticks // 30
    for i in range(8):
        y = 40 + ((base * 17 + i * 23) % 140)
        length = 30 + ((base * 7 + i * 13) % 50)
        x = ((base * 11 + i * 37) % 320) - length
        screen.rectangle(int(x), int(y), int(length), 2)


# Just checks whether we're in the black "good luck" screen or the fade from black.
def check_start():
    return fade_counter <= 0 and start_screen > num_segs


# GAME_OVER glitch animation state. Reset to 0 every time we transition into
# GAME_OVER (in the latency-zero branch of update()).
_over_anim_frame = 0
_over_anim_counter = 0


# Per-frame state machine. Four branches: INTRO, PLAYING, GAME_OVER, WIN_SCREEN.
# PLAYING is where the latency stamina mechanics live (boost drain + cache-flush regen).
def update():
    global game_state, z_offset, z_increment, include_obstacle, level_start_time, level_segments_passed, final_time, start_screen, fade_counter, latency, _over_anim_frame, _over_anim_counter

    try:
        # ---------- INTRO ------------------------------------------------------
        if game_state == GameState.INTRO:
            screen.pen = color.rgb(0, 0, 0)
            screen.clear()
            screen.pen = color.rgb(255, 255, 255)
            intro_cutscene.draw()

            if badge.pressed(BUTTON_A):
                scene = intro_cutscene.screens[intro_cutscene.index]
                if not scene.is_revealed():
                    # Snap past the image-alone delay so panel and text appear immediately.
                    scene.start_time_ms = time.ticks_ms() - 1000
                else:
                    # Advance to next scene.
                    if not intro_cutscene.advance():
                        game_state = GameState.PLAYING
                        level_start_time = time.ticks_ms()

        # ---------- PLAYING ----------------------------------------------------
        elif game_state == GameState.PLAYING:
            # Controls and boost are gated on check_start() so they're disabled
            # during fade-in. Same gate 30m uses for directional input; we extend
            # the gate to cover boost as well.
            if check_start():
                # Directional controls (verbatim 30m: A/C left/right, Up/Down vertical).
                if badge.held(BUTTON_A) and player.x > 110:
                    player.x_accel -= 8
                elif badge.held(BUTTON_C) and player.x < 210:
                    player.x_accel += 8
                if badge.held(BUTTON_DOWN) and player.y < 160:
                    player.y_accel += 8
                if badge.held(BUTTON_UP) and player.y > 80:
                    player.y_accel -= 8

                # Boost — three branches: press / held / release.
                # Press is gated on latency > 0 to prevent activation when empty.
                # Held drains latency and force-releases on zero.
                # Release is gated on player.boost so a force-release upstream
                # doesn't get double-divided here.
                if badge.pressed(BUTTON_B) and latency > 0:
                    z_increment *= 2
                    player.boost = True
                if badge.held(BUTTON_B) and player.boost:
                    latency = max(0.0, latency - boost_drain_rate)
                    if latency <= 0:
                        z_increment /= 2
                        player.boost = False
                if badge.released(BUTTON_B) and player.boost:
                    z_increment /= 2
                    player.boost = False

            # These three run every frame regardless of fade state — verbatim 30m.
            player.refresh()
            render_gameplay()
            if player.boost:
                draw_speed_lines()
            z_offset = z_offset + z_increment

            # Collision — drains latency via register_hit instead of 30m's instant kill.
            # The cooldown guard is doubled-up at the call site to avoid the function-call
            # overhead on cooldown frames.
            if check_collision() and z_offset >= 0.9 and player._hit_cooldown <= 0:
                player.register_hit()
                if latency <= 0:
                    z_increment = 0
                    game_state = GameState.GAME_OVER
                    _over_anim_frame = 0
                    _over_anim_counter = 0

            # Segment pass — pop the deepest segment, advance the pass counter,
            # cache-flush regen if the segment was clean, then either win or spawn.
            if z_offset >= 1:
                z_offset = 0
                segments.pop()

                if check_start():
                    level_segments_passed += 1
                    if player._segment_was_clean:
                        latency = min(latency_max, latency + cache_flush_rate)
                    player._segment_was_clean = True

                if level_segments_passed >= level_segments_total:
                    z_increment = 0
                    final_time = calc_time()
                    game_state = GameState.WIN_SCREEN
                else:
                    xo = random.randint(-wall_variation, wall_variation)
                    yo = random.randint(-wall_variation, wall_variation)
                    if check_start() and include_obstacle:
                        # Whitelist obstacle indices that render unambiguously.
                        # Avoids "single spike in middle" patterns (3, 5, 10, 12, 14)
                        # where the texture shows a small shape but the collision
                        # covers an entire half of the screen.
                        # Includes: 0 (none), 1/2/4/8 (single quadrant), 6/9 (clean diagonals).
                        obst = random.choice([0, 1, 2, 4, 8, 6, 9])
                    else:
                        obst = 0
                    include_obstacle = not include_obstacle
                    segments.insert(0, Segment(start_side_length, screen_centre, xo, yo, obst))
                    start_screen += 1

            # Get-ready overlay (still during pre-fade segment fill).
            if start_screen <= num_segs:
                screen.pen = color.rgb(0, 0, 0)
                screen.clear()
                screen.blit(hud, rect(0, 0, screen.width, screen.height))
                screen.pen = color.rgb(255, 255, 255)

                dist_text = f"{level_segments_total} segments to"
                w, _ = screen.measure_text(dist_text)
                screen.text(dist_text, vec2((screen.width - w) / 2, 120))

                dist_text = "Kybernia delivery zone..."
                w, _ = screen.measure_text(dist_text)
                screen.text(dist_text, vec2((screen.width - w) / 2, 140))

                ready_text = "Cache primed. Go!"
                w, _ = screen.measure_text(ready_text)
                screen.text(ready_text, vec2((screen.width - w) / 2, 160))

            # Fade-in alpha overlay after the get-ready phase.
            elif fade_counter > 0:
                screen.pen = color.rgb(0, 0, 0, fade_counter)
                screen.rectangle(0, 0, screen.width, screen.height)
                screen.blit(hud, rect(0, 0, screen.width, screen.height))
                fade_counter -= 16
                if fade_counter <= 0:
                    level_start_time = time.ticks_ms()

        # ---------- GAME_OVER --------------------------------------------------
        elif game_state == GameState.GAME_OVER:
            # Clean static end-screen: Slate background, GAME OVER in Tango,
            # final time in white, retry hint in Honey. Replaces the cycling
            # glitch animation that was unreadable on hardware.
            screen.pen = color.rgb(37, 48, 62)  # Slate
            screen.rectangle(0, 0, screen.width, screen.height)

            screen.font = ark_font

            screen.pen = color.rgb(249, 110, 16)  # Tango
            title_text = "GAME OVER"
            w, _ = screen.measure_text(title_text)
            screen.text(title_text, vec2((screen.width - w) / 2, 80))

            # Final time, MM:SS format matching draw_hud
            minute, sec, _ms = calc_time()
            minute = str(minute)
            sec = str(sec)
            minute = ("0" * (2 - len(minute))) + minute
            sec = ("0" * (2 - len(sec))) + sec
            time_str = f"Time {minute}:{sec}"

            screen.pen = color.rgb(255, 255, 255)  # White
            w, _ = screen.measure_text(time_str)
            screen.text(time_str, vec2((screen.width - w) / 2, 130))

            screen.pen = color.rgb(255, 176, 0)  # Honey
            hint = "Press B to retry"
            w, _ = screen.measure_text(hint)
            screen.text(hint, vec2((screen.width - w) / 2, 180))

            if badge.pressed(BUTTON_B):
                init_game()
                game_state = GameState.INTRO
                _over_anim_frame = 0
                _over_anim_counter = 0

        # ---------- WIN_SCREEN -------------------------------------------------
        elif game_state == GameState.WIN_SCREEN:
            screen.blit(win, rect(0, 0, screen.width, screen.height))
            # Translucent Slate panel behind stats text for readability over win image.
            screen.pen = color.rgb(37, 48, 62, 210)  # Slate, alpha 210/255
            screen.rectangle(20, 100, 280, 110)
            screen.font = ark_font
            screen.pen = color.rgb(255, 176, 0)  # Honey for all win-screen text

            w, _ = screen.measure_text(congrat_choice)
            screen.text(congrat_choice, vec2((screen.width - w) / 2, 120))

            minute, sec, ms = final_time
            timetotal = (minute * 60 * 1000) + (sec * 1000) + ms
            scoretotal = int((level_segments_total / timetotal) * 751734)

            minute = str(minute)
            sec = str(sec)
            ms = str(ms)
            minute = ("0" * (2 - len(minute))) + minute
            sec = ("0" * (2 - len(sec))) + sec
            ms = ("0" * (3 - len(ms))) + ms

            time_text = f"Final time: {minute}:{sec}"
            w, _ = screen.measure_text(time_text)
            screen.text(time_text, vec2((screen.width - w) / 2, 140))

            time_text = f"Over {level_segments_total} segments"
            w, _ = screen.measure_text(time_text)
            screen.text(time_text, vec2((screen.width - w) / 2, 160))

            time_text = f"Cache flushed: {scoretotal} latency credits!"
            w, _ = screen.measure_text(time_text)
            screen.text(time_text, vec2((screen.width - w) / 2, 180))

            screen.pen = color.rgb(255, 255, 255)  # White for hint
            hint = "Press B to retry"
            w, _ = screen.measure_text(hint)
            screen.text(hint, vec2((screen.width - w) / 2, 200))

            if badge.pressed(BUTTON_B):
                init_game()
                game_state = GameState.INTRO

    except Exception as e:
        import sys as _sys
        try:
            with open("/error.log", "w") as _f:
                _f.write("=== UPDATE-TIME EXCEPTION ===\n")
                _f.write(f"Type: {type(e).__name__}\n")
                _f.write(f"Message: {str(e)}\n")
                _f.write("\nTraceback:\n")
                _sys.print_exception(e, _f)
        except Exception:
            pass
        raise


# ---------- Boot sequence ---------------------------------------------------
# init() pre-fills player and segments and calls init_game() to load level
# assets and randomize per-run state. The launcher imports this module,
# init() runs once, then run(update) hands control to the frame loop.
# on_exit() is a no-op stub matching the bee_amazed convention.
#
# Any exception during init() is caught and written to /error.log via the
# top-level helper for diagnosis, then re-raised.
def init():
    global player, segments
    player = Player()
    segments = create_centre_points()
    init_game()


def on_exit():
    pass


try:
    init()
except Exception as e:
    _write_top_level_error("BOOT-TIME EXCEPTION", e)
    raise

run(update)
