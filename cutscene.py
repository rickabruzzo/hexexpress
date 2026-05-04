# Cutscene system for Hexpress Delivery. Ported near-verbatim from
# 30 Minutes to Alpha Centauri's cutscene.py, with all layout box
# dimensions scaled 2x for native 320x240 rendering.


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

        if layout == CutsceneLayout.img_full:
            self.text_box = rect(2, 2, 316, 236)
            self.img_box = rect(0, 0, 320, 240)
        elif layout == CutsceneLayout.img_btm:
            self.text_box = rect(2, 2, 316, 116)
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

    def draw(self, screen_image):
        screen.blit(screen_image, self.img_box)
        draw_wrapped_text(self.text, self.font, self.text_box)


class Cutscene:
    def __init__(self, screens):
        self.screens = screens
        self.index = 0

    def advance(self):
        self.index += 1
        if self.index >= len(self.screens):
            return False
        return True

    def draw(self):
        screen_image = image.load(f"assets/{self.screens[self.index].image}.png")
        self.screens[self.index].draw(screen_image)
