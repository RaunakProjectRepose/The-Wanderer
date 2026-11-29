"""
Wanderer art generator.

Builds every starter texture for the project from code, so all art is
original and can be regenerated or restyled by editing the palette below.

Usage (from the project root):
    python Tools/ArtGen/generate_art.py

Requires: Python 3.9+, Pillow, numpy.
Outputs go to Assets/_Project/Art/...
"""

import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if len(sys.argv) > 1:
    ROOT = os.path.abspath(sys.argv[1])

ART = os.path.join(ROOT, "Assets", "_Project", "Art")
BLOCK_DIR = os.path.join(ART, "Textures", "Blocks")
ATLAS_DIR = os.path.join(ART, "Textures", "Atlas")
ICON_DIR = os.path.join(ART, "Icons", "Items")
HUD_DIR = os.path.join(ART, "Icons", "HUD")
UI_DIR = os.path.join(ART, "UI")

TILE = 16          # block texture size in pixels
ATLAS_COLS = 16    # atlas is 16 x 16 tiles = 256 x 256 px
ICON = 32          # item icon size

# ---------------------------------------------------------------------------
# Palette: warm, slightly desaturated "travelling at golden hour" look.
# Each material has 4 shades, darkest -> lightest.
# ---------------------------------------------------------------------------
PAL = {
    "grass":   [(62, 102, 52), (82, 128, 62), (104, 150, 74), (130, 172, 88)],
    "dirt":    [(92, 64, 44), (116, 82, 56), (138, 100, 68), (158, 118, 82)],
    "stone":   [(88, 88, 96), (108, 108, 116), (128, 127, 134), (150, 148, 152)],
    "cobble":  [(70, 70, 78), (98, 97, 104), (124, 122, 128), (150, 147, 150)],
    "sand":    [(190, 164, 112), (208, 184, 130), (224, 202, 150), (236, 218, 172)],
    "gravel":  [(96, 90, 86), (120, 112, 106), (146, 138, 130), (170, 162, 152)],
    "bark":    [(70, 50, 34), (90, 66, 44), (110, 82, 54), (128, 98, 66)],
    "wood":    [(150, 112, 70), (172, 132, 84), (192, 152, 100), (210, 172, 120)],
    "plank":   [(128, 90, 54), (154, 112, 68), (176, 132, 82), (196, 152, 98)],
    "leaves":  [(40, 82, 46), (54, 104, 56), (70, 126, 64), (92, 148, 76)],
    "snow":    [(206, 218, 230), (222, 232, 240), (236, 242, 248), (248, 251, 255)],
    "ice":     [(132, 176, 210), (152, 194, 224), (176, 212, 236), (204, 230, 246)],
    "water":   [(34, 118, 170), (44, 140, 192), (62, 164, 212), (170, 226, 246)],
    "clay":    [(140, 132, 140), (156, 148, 158), (172, 164, 174), (188, 180, 190)],
    "brick":   [(96, 62, 52), (124, 80, 64), (146, 98, 76), (164, 116, 90)],
    "mortar":  [(150, 140, 122), (170, 160, 140), (186, 176, 156), (200, 192, 172)],
    "moss":    [(54, 92, 48), (72, 112, 56), (92, 132, 66), (110, 150, 78)],
    "iron":    [(122, 58, 34), (186, 96, 54), (226, 140, 86), (250, 196, 150)],
    "coal":    [(10, 10, 12), (24, 24, 28), (40, 40, 46), (96, 96, 108)],
    "copper":  [(20, 110, 96), (34, 160, 130), (70, 206, 164), (160, 244, 210)],
    "amber":   [(186, 108, 28), (214, 138, 40), (236, 170, 64), (250, 204, 110)],
    "steel":   [(120, 128, 140), (150, 158, 170), (182, 190, 200), (214, 220, 228)],
    "red":     [(130, 30, 36), (170, 44, 48), (206, 66, 62), (232, 104, 92)],
    "flame":   [(200, 70, 30), (236, 120, 40), (250, 176, 60), (255, 228, 140)],
    "leather": [(92, 52, 36), (118, 70, 46), (142, 90, 60), (166, 112, 78)],
    "paper":   [(200, 184, 150), (220, 206, 172), (234, 222, 192), (246, 238, 214)],
    "gold":    [(170, 120, 30), (204, 156, 44), (232, 190, 70), (250, 222, 120)],
}
OUTLINE = (24, 20, 22, 255)


def rng_for(name):
    seed = sum((i + 1) * ord(c) for i, c in enumerate(name)) % (2 ** 32)
    return np.random.default_rng(seed)


def value_noise(rng, size, cell):
    """Smooth-ish value noise in [0,1], tileable."""
    n = max(1, size // cell)
    grid = rng.random((n, n))
    out = np.zeros((size, size))
    for y in range(size):
        for x in range(size):
            gx, gy = x / cell, y / cell
            x0, y0 = int(gx) % n, int(gy) % n
            x1, y1 = (x0 + 1) % n, (y0 + 1) % n
            fx, fy = gx - int(gx), gy - int(gy)
            fx = fx * fx * (3 - 2 * fx)
            fy = fy * fy * (3 - 2 * fy)
            a = grid[y0, x0] * (1 - fx) + grid[y0, x1] * fx
            b = grid[y1, x0] * (1 - fx) + grid[y1, x1] * fx
            out[y, x] = a * (1 - fy) + b * fy
    return out


def shade_map(name, mat, cell=4, grain=0.35, bias=0.0):
    """Pick one of 4 palette shades per pixel from noise + grain."""
    rng = rng_for(name)
    base = value_noise(rng, TILE, cell)
    v = base * (1 - grain) + rng.random((TILE, TILE)) * grain + bias
    idx = np.clip((v * 4).astype(int), 0, 3)
    pal = PAL[mat]
    img = np.zeros((TILE, TILE, 4), dtype=np.uint8)
    for i in range(4):
        img[idx == i, :3] = pal[i]
    img[..., 3] = 255
    return img, rng


def put(img, x, y, color):
    if 0 <= x < img.shape[1] and 0 <= y < img.shape[0]:
        img[y, x, :3] = color[:3]
        img[y, x, 3] = color[3] if len(color) > 3 else 255


def flecks(img, rng, mat, count, size=2):
    pal = PAL[mat]
    for _ in range(count):
        cx, cy = rng.integers(1, TILE - 1), rng.integers(1, TILE - 1)
        for dy in range(size):
            for dx in range(size):
                if rng.random() < 0.8:
                    shade = pal[3] if (dx + dy) == 0 else pal[rng.integers(0, 3)]
                    put(img, cx + dx, cy + dy, shade)
    return img


# ---------------------------------------------------------------------------
# Block textures
# ---------------------------------------------------------------------------
def tex_grass_top():
    img, _ = shade_map("grass_top", "grass", cell=4, grain=0.5)
    return img


def tex_dirt():
    img, rng = shade_map("dirt", "dirt", cell=4, grain=0.45)
    flecks(img, rng, "gravel", 4, 1)
    return img


def tex_grass_side():
    img = tex_dirt().copy()
    rng = rng_for("grass_side")
    pal = PAL["grass"]
    for x in range(TILE):
        depth = 3 + int(rng.integers(0, 3))
        for y in range(depth):
            put(img, x, y, pal[3 - min(3, y)] if y < 2 else pal[1])
        if rng.random() < 0.25:
            put(img, x, depth, pal[0])
    return img


def tex_stone():
    img, rng = shade_map("stone", "stone", cell=8, grain=0.3)
    pal = PAL["stone"]
    for _ in range(3):  # cracks
        x, y = int(rng.integers(0, TILE)), int(rng.integers(0, TILE))
        for _ in range(int(rng.integers(3, 7))):
            put(img, x, y, pal[0])
            x += int(rng.integers(-1, 2))
            y += 1
    return img


def tex_cobble():
    img = np.zeros((TILE, TILE, 4), dtype=np.uint8)
    img[..., :3] = PAL["cobble"][0]
    img[..., 3] = 255
    rng = rng_for("cobble")
    stones = [(2, 2, 5, 4), (9, 1, 6, 5), (1, 8, 6, 6), (8, 8, 4, 4), (12, 9, 4, 6), (6, 13, 6, 3), (0, 14, 4, 2)]
    for sx, sy, w, h in stones:
        for y in range(sy, sy + h):
            for x in range(sx, sx + w):
                edge = y == sy or x == sx
                shade = PAL["cobble"][3] if edge else PAL["cobble"][int(rng.integers(1, 3))]
                put(img, x % TILE, y % TILE, shade)
    return img


def tex_sand():
    img, rng = shade_map("sand", "sand", cell=4, grain=0.55, bias=0.05)
    return img


def tex_gravel():
    img, rng = shade_map("gravel", "gravel", cell=2, grain=0.6)
    flecks(img, rng, "stone", 6, 2)
    return img


def tex_log_side():
    img = np.zeros((TILE, TILE, 4), dtype=np.uint8)
    img[..., 3] = 255
    rng = rng_for("log_side")
    pal = PAL["bark"]
    col_shade = [int(rng.integers(1, 4)) for _ in range(TILE)]
    for x in range(TILE):
        for y in range(TILE):
            s = col_shade[x]
            if (x % 4 == 0) or rng.random() < 0.12:
                s = 0
            put(img, x, y, pal[s])
    return img


def tex_log_top():
    img = np.zeros((TILE, TILE, 4), dtype=np.uint8)
    img[..., 3] = 255
    c = (TILE - 1) / 2
    for y in range(TILE):
        for x in range(TILE):
            # square growth rings (Chebyshev distance), 1 px bark edge
            d = max(abs(x - c), abs(y - c))
            if d > 7:
                put(img, x, y, PAL["bark"][1])
            else:
                ring = int(d)
                put(img, x, y, PAL["wood"][1] if ring % 2 == 0 else PAL["wood"][3])
    return img


def tex_planks():
    img = np.zeros((TILE, TILE, 4), dtype=np.uint8)
    img[..., 3] = 255
    rng = rng_for("planks")
    pal = PAL["plank"]
    for y in range(TILE):
        row = y // 4
        offset = 0 if row % 2 == 0 else 8
        for x in range(TILE):
            if y % 4 == 3:
                s = 0
            elif (x + offset) % 16 == 0:
                s = 0
            else:
                s = 2 if rng.random() > 0.3 else int(rng.integers(1, 4))
            put(img, x, y, pal[s])
    return img


def tex_leaves():
    img, rng = shade_map("leaves", "leaves", cell=4, grain=0.6)
    for _ in range(14):  # cutout holes
        x, y = int(rng.integers(0, TILE)), int(rng.integers(0, TILE))
        img[y, x, 3] = 0
    return img


def tex_snow():
    img, _ = shade_map("snow", "snow", cell=8, grain=0.25, bias=0.15)
    return img


def tex_snow_side():
    img = tex_dirt().copy()
    rng = rng_for("snow_side")
    for x in range(TILE):
        depth = 3 + int(rng.integers(0, 3))
        for y in range(depth):
            put(img, x, y, PAL["snow"][3 if y < depth - 1 else 1])
    return img


def tex_ice():
    img, rng = shade_map("ice", "ice", cell=8, grain=0.2, bias=0.1)
    for i in range(4, 12):
        put(img, i, i - 2, PAL["ice"][3])
        put(img, i - 3, i + 2, PAL["ice"][3])
    img[..., 3] = 220
    return img


def tex_water():
    """Clear blue-teal water with short light ripples; semi-transparent."""
    img, rng = shade_map("water", "water", cell=8, grain=0.15, bias=0.1)
    img[img[..., 0] == PAL["water"][3][0]] = list(PAL["water"][2]) + [255]  # keep base calm
    for (x0, y) in ((2, 3), (9, 6), (4, 10), (11, 13)):
        for dx in range(3):
            put(img, (x0 + dx) % TILE, y, PAL["water"][3])
        put(img, (x0 + 3) % TILE, y + 1, PAL["water"][2])
    img[..., 3] = 205
    return img


def tex_clay():
    img, _ = shade_map("clay", "clay", cell=8, grain=0.2)
    return img


def tex_ruin_brick():
    img = np.zeros((TILE, TILE, 4), dtype=np.uint8)
    img[..., 3] = 255
    rng = rng_for("ruin_brick")
    for y in range(TILE):
        row = y // 4
        offset = 0 if row % 2 == 0 else 4
        for x in range(TILE):
            if y % 4 == 3 or (x + offset) % 8 == 7:
                put(img, x, y, PAL["mortar"][int(rng.integers(0, 3))])
            else:
                put(img, x, y, PAL["brick"][int(rng.integers(1, 4))])
    return img


def tex_mossy_ruin_brick():
    img = tex_ruin_brick().copy()
    rng = rng_for("mossy")
    noise = value_noise(rng, TILE, 4)
    for y in range(TILE):
        for x in range(TILE):
            if noise[y, x] + (TILE - y) / TILE * 0.3 > 0.75:
                put(img, x, y, PAL["moss"][int(rng.integers(0, 4))])
    return img


ORE_CLUSTERS = [  # (x, y) top-left of each 4x4 cluster, spread over the tile
    (1, 1), (8, 2), (4, 7), (11, 8), (1, 11), (8, 12),
]
ORE_SHAPE = [  # 0 = stone, 1 = dark rim, 2 = body, 3 = highlight
    [0, 1, 1, 0],
    [1, 3, 2, 1],
    [1, 2, 2, 1],
    [0, 1, 1, 0],
]


def ore(name, mat, count):
    """Stone with chunky, saturated mineral clusters so each ore reads at a glance."""
    def make():
        img = tex_stone().copy()
        rng = rng_for(name)
        pal = PAL[mat]
        picks = rng.permutation(len(ORE_CLUSTERS))[:count]
        for i in picks:
            ox, oy = ORE_CLUSTERS[i]
            ox += int(rng.integers(0, 2))
            oy += int(rng.integers(0, 2))
            for dy, row in enumerate(ORE_SHAPE):
                for dx, v in enumerate(row):
                    if v == 0 and rng.random() < 0.6:
                        continue
                    shade = {0: pal[1], 1: pal[0], 2: pal[2], 3: pal[3]}[v]
                    put(img, ox + dx, oy + dy, shade)
        return img
    return make


def tex_amber_lamp():
    """Glowing block for camp lights / ruins (emissive-friendly)."""
    img, rng = shade_map("amber_lamp", "amber", cell=4, grain=0.3, bias=0.2)
    pal = PAL["bark"]
    for i in range(TILE):
        for j in (0, TILE - 1):
            put(img, i, j, pal[0])
            put(img, j, i, pal[0])
    return img


BLOCKS = [
    ("grass_top", tex_grass_top),
    ("grass_side", tex_grass_side),
    ("dirt", tex_dirt),
    ("stone", tex_stone),
    ("cobblestone", tex_cobble),
    ("sand", tex_sand),
    ("gravel", tex_gravel),
    ("log_side", tex_log_side),
    ("log_top", tex_log_top),
    ("planks", tex_planks),
    ("leaves", tex_leaves),
    ("snow", tex_snow),
    ("snow_side", tex_snow_side),
    ("ice", tex_ice),
    ("water", tex_water),
    ("clay", tex_clay),
    ("ore_iron", ore("ore_iron", "iron", 4)),
    ("ore_coal", ore("ore_coal", "coal", 5)),
    ("ore_copper", ore("ore_copper", "copper", 4)),
    ("ruin_brick", tex_ruin_brick),
    ("ruin_brick_mossy", tex_mossy_ruin_brick),
    ("amber_lamp", tex_amber_lamp),
]


# ---------------------------------------------------------------------------
# Item icons: draw a mask per colour region, then shade and outline.
# ---------------------------------------------------------------------------
class Icon:
    def __init__(self, size=ICON):
        self.size = size
        self.layers = []  # (mask Image 'L', material)

    def layer(self, mat):
        m = Image.new("L", (self.size, self.size), 0)
        self.layers.append((m, mat))
        return ImageDraw.Draw(m)

    def render(self, name):
        rng = rng_for(name)
        s = self.size
        out = np.zeros((s, s, 4), dtype=np.uint8)
        union = np.zeros((s, s), dtype=bool)
        for mask_img, mat in self.layers:
            mask = np.array(mask_img) > 0
            pal = PAL[mat]
            for y in range(s):
                for x in range(s):
                    if not mask[y, x]:
                        continue
                    # light from top-left: pixels near the top/left edge of the
                    # shape are lighter, bottom/right darker
                    up = y > 0 and mask[y - 1, x]
                    left = x > 0 and mask[y, x - 1]
                    down = y < s - 1 and mask[y + 1, x]
                    right = x < s - 1 and mask[y, x + 1]
                    if not up or not left:
                        k = 3
                    elif not down or not right:
                        k = 0
                    else:
                        k = 2 if rng.random() > 0.25 else 1
                    out[y, x, :3] = pal[k]
                    out[y, x, 3] = 255
            union |= mask
        # 1px dark outline around everything
        outline = np.zeros_like(union)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if dx == 0 and dy == 0:
                    continue
                shifted = np.roll(np.roll(union, dy, axis=0), dx, axis=1)
                outline |= shifted
        outline &= ~union
        out[outline] = OUTLINE
        return out


def thick_line(d, p0, p1, w):
    d.line([p0, p1], fill=255, width=w)
    r = w / 2 - 0.5
    for (x, y) in (p0, p1):
        d.ellipse([x - r, y - r, x + r, y + r], fill=255)


def blob(d, cx, cy, r, rng, points=9):
    pts = []
    for i in range(points):
        a = 2 * math.pi * i / points
        rr = r * (0.8 + 0.35 * rng.random())
        pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
    d.polygon(pts, fill=255)


def icon_log():
    ic = Icon()
    thick_line(ic.layer("bark"), (8, 23), (22, 9), 10)
    d = ic.layer("wood")
    d.ellipse([18, 4, 27, 13], fill=255)
    return ic


def icon_planks():
    ic = Icon()
    d = ic.layer("plank")
    d.rectangle([5, 9, 26, 13], fill=255)
    d.rectangle([5, 15, 26, 19], fill=255)
    d.rectangle([5, 21, 26, 25], fill=255)
    return ic


def icon_stick():
    ic = Icon()
    thick_line(ic.layer("bark"), (9, 24), (23, 8), 3)
    return ic


def icon_stone():
    ic = Icon()
    blob(ic.layer("stone"), 16, 17, 9, rng_for("i_stone"))
    return ic


def icon_ore(mat, name):
    def make():
        ic = Icon()
        rng = rng_for(name)
        blob(ic.layer("stone"), 16, 17, 9, rng)
        d = ic.layer(mat)
        for _ in range(4):
            x, y = int(rng.integers(10, 20)), int(rng.integers(11, 21))
            d.rectangle([x, y, x + 2, y + 2], fill=255)
        return ic
    return make


def icon_coal():
    ic = Icon()
    blob(ic.layer("coal"), 16, 17, 8, rng_for("i_coal"))
    return ic


def icon_ingot(mat):
    def make():
        ic = Icon()
        d = ic.layer(mat)
        d.polygon([(6, 20), (12, 13), (26, 13), (26, 19), (20, 25), (6, 25)], fill=255)
        return ic
    return make


def icon_fiber():
    ic = Icon()
    d = ic.layer("grass")
    for (x0, x1) in ((9, 13), (14, 16), (19, 22)):
        d.line([(x0, 26), (x1, 6)], fill=255, width=2)
    d.line([(8, 18), (24, 18)], fill=255, width=2)
    return ic


def icon_axe(head):
    def make():
        ic = Icon()
        thick_line(ic.layer("bark"), (8, 26), (21, 8), 3)
        d = ic.layer(head)
        d.polygon([(17, 7), (21, 3), (28, 5), (29, 13), (22, 13)], fill=255)
        return ic
    return make


def icon_pickaxe(head):
    def make():
        ic = Icon()
        thick_line(ic.layer("bark"), (8, 26), (20, 10), 3)
        d = ic.layer(head)
        d.arc([7, 3, 29, 21], start=200, end=340, fill=255, width=4)
        return ic
    return make


def icon_shovel(head):
    def make():
        ic = Icon()
        thick_line(ic.layer("bark"), (8, 26), (19, 11), 3)
        d = ic.layer(head)
        d.ellipse([18, 2, 28, 12], fill=255)
        return ic
    return make


def icon_campfire():
    ic = Icon()
    d = ic.layer("bark")
    thick_line(d, (6, 26), (26, 20), 4)
    thick_line(d, (6, 20), (26, 26), 4)
    f = ic.layer("flame")
    f.polygon([(16, 4), (22, 14), (21, 20), (11, 20), (10, 14)], fill=255)
    return ic


def icon_chest():
    ic = Icon()
    d = ic.layer("plank")
    d.rectangle([5, 10, 26, 26], fill=255)
    g = ic.layer("gold")
    g.rectangle([5, 15, 26, 16], fill=255)
    g.rectangle([14, 14, 17, 19], fill=255)
    return ic


def icon_journal():
    ic = Icon()
    d = ic.layer("leather")
    d.rectangle([7, 5, 24, 27], fill=255)
    p = ic.layer("paper")
    p.rectangle([24, 7, 26, 25], fill=255)
    g = ic.layer("gold")
    g.rectangle([10, 10, 21, 11], fill=255)
    g.rectangle([10, 14, 18, 15], fill=255)
    return ic


def icon_wheel():
    ic = Icon()
    d = ic.layer("plank")
    d.ellipse([4, 4, 27, 27], outline=255, width=3)
    for a in range(0, 180, 45):
        r = math.radians(a)
        dx, dy = math.cos(r) * 10, math.sin(r) * 10
        d.line([(15.5 - dx, 15.5 - dy), (15.5 + dx, 15.5 + dy)], fill=255, width=2)
    s = ic.layer("steel")
    s.ellipse([13, 13, 18, 18], fill=255)
    return ic


def icon_berries():
    ic = Icon()
    g = ic.layer("leaves")
    g.polygon([(14, 6), (22, 4), (18, 10)], fill=255)
    d = ic.layer("red")
    for (x, y) in ((10, 14), (17, 12), (14, 20), (21, 19)):
        d.ellipse([x, y, x + 6, y + 6], fill=255)
    return ic


def icon_torch():
    ic = Icon()
    thick_line(ic.layer("bark"), (12, 27), (18, 13), 3)
    f = ic.layer("flame")
    f.ellipse([15, 5, 23, 14], fill=255)
    return ic


def icon_map():
    ic = Icon()
    d = ic.layer("paper")
    d.polygon([(5, 8), (12, 5), (19, 8), (26, 5), (26, 24), (19, 27), (12, 24), (5, 27)], fill=255)
    r = ic.layer("red")
    r.line([(9, 21), (13, 16), (17, 18), (22, 11)], fill=255, width=1)
    return ic


ITEMS = [
    ("log", icon_log), ("planks", icon_planks), ("stick", icon_stick),
    ("stone", icon_stone), ("coal", icon_coal),
    ("iron_ore", icon_ore("iron", "i_iron")), ("copper_ore", icon_ore("copper", "i_copper")),
    ("iron_ingot", icon_ingot("steel")), ("copper_ingot", icon_ingot("copper")),
    ("fiber", icon_fiber), ("berries", icon_berries),
    ("stone_axe", icon_axe("stone")), ("iron_axe", icon_axe("steel")),
    ("stone_pickaxe", icon_pickaxe("stone")), ("iron_pickaxe", icon_pickaxe("steel")),
    ("stone_shovel", icon_shovel("stone")), ("iron_shovel", icon_shovel("steel")),
    ("campfire", icon_campfire), ("chest", icon_chest), ("torch", icon_torch),
    ("journal", icon_journal), ("map", icon_map), ("cart_wheel", icon_wheel),
]


# ---------------------------------------------------------------------------
# HUD icons (16 px) and UI frames
# ---------------------------------------------------------------------------
def hud_heart():
    ic = Icon(16)
    d = ic.layer("red")
    d.ellipse([1, 2, 8, 9], fill=255)
    d.ellipse([7, 2, 14, 9], fill=255)
    d.polygon([(1, 6), (14, 6), (7.5, 14)], fill=255)
    return ic


def hud_hunger():
    ic = Icon(16)
    d = ic.layer("wood")
    d.ellipse([2, 4, 14, 13], fill=255)
    b = ic.layer("bark")
    b.line([(5, 7), (7, 9)], fill=255)
    b.line([(9, 6), (11, 8)], fill=255)
    return ic


def hud_temperature():
    ic = Icon(16)
    d = ic.layer("paper")
    d.rectangle([6, 1, 9, 11], fill=255)
    r = ic.layer("red")
    r.ellipse([4, 9, 11, 15], fill=255)
    r.rectangle([7, 5, 8, 10], fill=255)
    return ic


def hud_stamina():
    ic = Icon(16)
    d = ic.layer("amber")
    d.polygon([(9, 1), (3, 9), (8, 9), (6, 15), (13, 6), (8, 6)], fill=255)
    return ic


HUD = [("heart", hud_heart), ("hunger", hud_hunger), ("temperature", hud_temperature), ("stamina", hud_stamina)]


# UI style: "Traveller's journal" -- parchment, brown ink, red wax accents.
INK = (92, 64, 40, 255)
INK_DARK = (60, 40, 26, 255)
PARCH = (236, 222, 188, 248)
PARCH_SHADE = (214, 196, 156, 255)
WAX = (170, 52, 40, 255)
WAX_LIGHT = (204, 78, 60, 255)
LEATHER = (110, 70, 46, 250)


def paper_grain(img, name, strength=10):
    """Add subtle per-pixel grain to opaque-ish pixels so fills feel like paper."""
    rng = rng_for(name)
    arr = np.array(img).astype(int)
    mask = arr[..., 3] > 0
    noise = rng.integers(-strength, strength + 1, size=arr.shape[:2])
    for c in range(3):
        arr[..., c] = np.where(mask, np.clip(arr[..., c] + noise, 0, 255), arr[..., c])
    return Image.fromarray(arr.astype(np.uint8), "RGBA")


def ui_frame(name, size, fill, edge, radius=4, edge_w=2, shade=None, grain=8):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, size - 1, size - 1], radius=radius, fill=edge)
    d.rounded_rectangle([edge_w, edge_w, size - 1 - edge_w, size - 1 - edge_w],
                        radius=max(1, radius - edge_w), fill=fill)
    if shade:  # inked shadow along the bottom and right, like a printed box
        d.line([(edge_w + 2, size - edge_w - 3), (size - edge_w - 3, size - edge_w - 3)], fill=shade, width=2)
        d.line([(size - edge_w - 3, edge_w + 2), (size - edge_w - 3, size - edge_w - 3)], fill=shade, width=2)
    return paper_grain(img, name, grain) if grain else img


def ui_crosshair():
    img = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for (a, b) in (((15, 8), (16, 13)), ((15, 18), (16, 23)), ((8, 15), (13, 16)), ((18, 15), (23, 16))):
        d.rectangle([a[0] - 1, a[1] - 1, b[0] + 1, b[1] + 1], fill=(236, 222, 188, 200))
        d.rectangle([a, b], fill=INK_DARK)
    return img


def ui_bar(fill_color):
    img = Image.new("RGBA", (64, 12), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, 63, 11], radius=3, fill=INK)
    d.rounded_rectangle([2, 2, 61, 9], radius=2, fill=fill_color)
    d.line([(4, 3), (59, 3)], fill=(255, 255, 255, 60))
    return img


def ui_divider():
    """Hand-inked line with a small diamond, for separating journal sections."""
    img = Image.new("RGBA", (128, 8), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.line([(4, 4), (56, 4)], fill=INK, width=1)
    d.line([(72, 4), (124, 4)], fill=INK, width=1)
    d.polygon([(64, 0), (68, 4), (64, 8), (60, 4)], fill=WAX)
    return img


def ui_wax_seal():
    """Round red wax seal, used for 'new entry' / quest markers."""
    img = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse([2, 3, 29, 30], fill=(120, 30, 24, 255))
    d.ellipse([3, 2, 28, 27], fill=WAX)
    d.ellipse([8, 7, 23, 22], outline=WAX_LIGHT, width=2)
    d.line([(12, 15), (19, 15)], fill=(120, 30, 24, 255), width=2)
    d.line([(15, 11), (15, 19)], fill=(120, 30, 24, 255), width=2)
    return img


UI_ITEMS = {
    "slot": lambda: ui_frame("slot", 64, PARCH, INK, radius=4, shade=PARCH_SHADE),
    "slot_selected": lambda: ui_frame("slot_selected", 64, PARCH, WAX, radius=4, edge_w=3, shade=PARCH_SHADE),
    "slot_disabled": lambda: ui_frame("slot_disabled", 64, (206, 192, 160, 200), (140, 116, 90, 255), radius=4),
    "panel": lambda: ui_frame("panel", 96, PARCH, INK, radius=6, edge_w=3, shade=PARCH_SHADE),
    "panel_leather": lambda: ui_frame("panel_leather", 96, LEATHER, INK_DARK, radius=8, edge_w=3, grain=12),
    "button": lambda: ui_frame("button", 64, WAX, INK_DARK, radius=6, shade=(130, 36, 28, 255), grain=6),
    "button_hover": lambda: ui_frame("button_hover", 64, WAX_LIGHT, INK_DARK, radius=6, shade=(150, 48, 36, 255), grain=6),
    "button_secondary": lambda: ui_frame("button_secondary", 64, PARCH_SHADE, INK, radius=6, shade=(180, 160, 120, 255)),
    "tooltip": lambda: ui_frame("tooltip", 48, PARCH, INK_DARK, radius=3, edge_w=2, grain=6),
    "crosshair": ui_crosshair,
    "divider": ui_divider,
    "wax_seal": ui_wax_seal,
    "bar_health": lambda: ui_bar((196, 62, 54, 255)),
    "bar_hunger": lambda: ui_bar((214, 138, 40, 255)),
    "bar_stamina": lambda: ui_bar((210, 176, 60, 255)),
    "bar_temperature": lambda: ui_bar((80, 140, 190, 255)),
}


# ---------------------------------------------------------------------------
def save_np(arr, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    Image.fromarray(arr, "RGBA").save(path)


def main():
    atlas = Image.new("RGBA", (TILE * ATLAS_COLS, TILE * ATLAS_COLS), (0, 0, 0, 0))
    atlas_map = {"tileSize": TILE, "columns": ATLAS_COLS, "tiles": {}}
    for i, (name, fn) in enumerate(BLOCKS):
        arr = fn()
        save_np(arr, os.path.join(BLOCK_DIR, f"{name}.png"))
        x, y = (i % ATLAS_COLS) * TILE, (i // ATLAS_COLS) * TILE
        atlas.paste(Image.fromarray(arr, "RGBA"), (x, y))
        atlas_map["tiles"][name] = i
    os.makedirs(ATLAS_DIR, exist_ok=True)
    atlas.save(os.path.join(ATLAS_DIR, "blocks_atlas.png"))
    with open(os.path.join(ATLAS_DIR, "blocks_atlas.json"), "w") as f:
        json.dump(atlas_map, f, indent=2)

    for name, fn in ITEMS:
        save_np(fn().render(name), os.path.join(ICON_DIR, f"{name}.png"))
    for name, fn in HUD:
        save_np(fn().render(name), os.path.join(HUD_DIR, f"{name}.png"))
    os.makedirs(UI_DIR, exist_ok=True)
    for name, fn in UI_ITEMS.items():
        fn().save(os.path.join(UI_DIR, f"{name}.png"))

    print(f"Blocks: {len(BLOCKS)}, items: {len(ITEMS)}, HUD: {len(HUD)}, UI: {len(UI_ITEMS)}")
    print("Output:", ART)


if __name__ == "__main__":
    main()
