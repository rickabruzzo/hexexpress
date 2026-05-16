# Cutscene system for Hexpress Delivery. Ported near-verbatim from
# 30 Minutes to Alpha Centauri's cutscene.py, with all layout box
# dimensions scaled 2x for native 320x240 rendering.

import time


def word_wrap(text, font, w, h):
    screen.font = font
    words = text.split()
    lines = []
    currentline = ""
    _, y_height = screen.measure_text(text)
    total_h = y_height + 0

    for word in words:
        newline = f"{currentline}{word} "
        text_w, text_h = screen.measure_text(newline)
        if text_w <= w:
            currentline = newline
        else:
            lines.append(currentline)
            currentline = f"{word} "
            total_h += 0 + text_h
        if total_h > h:
            break
    lines.append(currentline)

    return lines, y_height


def draw_wrapped_text(text, font, area):
    lines, y_height = word_wrap(text, font, area.w, area.h)
    y = area.y
    for line in lines:
        screen.text(line, area.x, y)
        y += y_height


class CutsceneLayout:
    img_top = 0
    img_btm = 1
    img_left = 2
    img_right = 3
    img_full = 4


class CutsceneScreen:
    def __init__(self, image, text, layout, font):
        self.image = image
        self.text = text
        self.font = font
        self.layout = layout

        if layout == CutsceneLayout.img_full:
            self.text_box = rect(2, 2, 316, 236)
            self.img_box = rect(0, 0, 320, 240)
        elif layout == CutsceneLayout.img_btm:
            self.text_box = rect(2, 22, 316, 86)
            self.img_box = rect(0, 120, 320, 120)
        elif layout == CutsceneLayout.img_top:
            self.text_box = rect(2, 122, 316, 116)
            self.img_box = rect(0, 0, 320, 120)
        elif layout == CutsceneLayout.img_left:
            self.text_box = rect(162, 2, 156, 236)
            self.img_box = rect(0, 0, 160, 240)
        elif layout == CutsceneLayout.img_right:
            self.text_box = rect(2, 2, 156, 236)
            self.img_box = rect(160, 0, 160, 240)

        self.start_time_ms = None  # set to time.ticks_ms() on first draw call

    def draw(self, screen_image):
        screen.blit(screen_image, self.img_box)

        # Start the scene's clock on first draw call.
        if self.start_time_ms is None:
            self.start_time_ms = time.ticks_ms()

        if not self.text:
            return  # no text to reveal (e.g. title scene)

        if self.layout == CutsceneLayout.img_full:
            # 1-second image-alone beat before the dialog panel appears, so the
            # player can take in the scene's art before it gets covered up.
            elapsed = time.ticks_diff(time.ticks_ms(), self.start_time_ms)
            if elapsed < 1000:
                return

            # Solid Slate panel from y=160 to y=240 with a 2px Honey border at top.
            screen.pen = color.rgb(255, 176, 0)  # Honey
            screen.rectangle(0, 158, 320, 2)  # top border
            screen.pen = color.rgb(37, 48, 62)  # Slate, full opacity
            screen.rectangle(0, 160, 320, 80)

            # Reset pen to white BEFORE drawing text — otherwise screen.text()
            # inherits the Slate pen from the panel draw above and renders
            # invisible Slate-on-Slate.
            screen.pen = color.rgb(255, 255, 255)

            # Full text appears in the panel all at once.
            text_box = rect(8, 168, 304, 64)
            draw_wrapped_text(self.text, self.font, text_box)
        else:
            # Non-img_full layouts use their existing static text_box.
            screen.pen = color.rgb(255, 255, 255)
            draw_wrapped_text(self.text, self.font, self.text_box)

    def is_revealed(self):
        if self.layout != CutsceneLayout.img_full:
            return True  # non-img_full reveals immediately
        if not self.text:
            return True
        if self.start_time_ms is None:
            return False  # scene hasn't started drawing yet
        elapsed = time.ticks_diff(time.ticks_ms(), self.start_time_ms)
        return elapsed >= 1000


class Cutscene:
    def __init__(self, screens):
        self.screens = screens
        self.index = 0

    def advance(self):
        self.index += 1
        if self.index >= len(self.screens):
            return False
        self.screens[self.index].start_time_ms = None
        return True

    def draw(self):
        screen_image = image.load(f"assets/{self.screens[self.index].image}.png")
        self.screens[self.index].draw(screen_image)

        # Hint only after text is fully revealed.
        if not self.screens[self.index].is_revealed():
            return

        # Hint overlay — appears on all cutscenes to advance through them.
        if self.index == 0:
            hint = "Press A to start"
        else:
            hint = "Press A to continue"
        w, _ = screen.measure_text(hint)
        # Honey border (2px) around fully opaque Slate panel for max contrast.
        panel_x = int((screen.width - w) / 2 - 4)
        panel_y = 4
        panel_w = w + 8
        panel_h = 14
        screen.pen = color.rgb(255, 176, 0)  # Honey border
        screen.rectangle(panel_x - 1, panel_y - 1, panel_w + 2, panel_h + 2)
        screen.pen = color.rgb(37, 48, 62)  # Slate fill, full opacity
        screen.rectangle(panel_x, panel_y, panel_w, panel_h)
        screen.pen = color.rgb(255, 255, 255)
        screen.text(hint, vec2((screen.width - w) / 2, 6))
