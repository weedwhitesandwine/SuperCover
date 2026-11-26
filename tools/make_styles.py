"""Draw every SuperCover background style.

   uv run -q --with pillow==11.3.0 --with numpy==2.2.6 python -I tools/make_styles.py   (from the plugin folder)

Writes assets/bg/<id>.png (1920 x 2560, 16 greys), assets/thumbs/<id>.png (240 x 320)
and src/styles.ts (the list the plugin shows). Plain colours need no picture.
Everything is drawn here from code; no outside images.
"""
import math, os, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = 1920, 2560
SS = 2                                     # draw at 2x, then shrink, for smooth edges
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')


def q16(a):
    """Snap to the tablet's 16 grey steps (0, 17, ... 255)."""
    return (np.clip(np.round(np.asarray(a, np.float32) / 17), 0, 15) * 17).astype(np.uint8)


def finish(img):
    if img.size != (W, H):
        img = img.resize((W, H), Image.LANCZOS)
    return Image.fromarray(q16(np.asarray(img.convert('L'), np.float32)))


def grid(ss=SS):
    y, x = np.mgrid[0:H * ss, 0:W * ss].astype(np.float32)
    return x / ss, y / ss                  # in page pixels


def noise(seed, scale, octaves=5, ss=1):
    """Smooth fractal noise 0..1 at page size, built from upscaled random grids."""
    rng = np.random.default_rng(seed)
    out = np.zeros((H * ss, W * ss), np.float32)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        cells = max(2, int(W / scale * 2 ** o))
        small = rng.random((int(cells * H / W) + 2, cells + 2)).astype(np.float32)
        big = Image.fromarray(small).resize((W * ss, H * ss), Image.BICUBIC)
        out += amp * np.asarray(big, np.float32); tot += amp; amp *= 0.5
    out /= tot
    return (out - out.min()) / (out.max() - out.min())


def from_mask(mask, fg, bg):
    return Image.fromarray(np.where(mask, fg, bg).astype(np.uint8))


# ---------------------------------------------------------------- patterns
def marble(dark=True, seed=7):
    x, y = grid(1)
    n1, n2 = noise(seed, 900, 6), noise(seed + 1, 500, 5)
    t = (x * 0.6 + y * 0.8) / 260 + 5.0 * n1 + 2.0 * n2
    vein = np.abs(np.sin(t * math.pi))
    v = (1 - vein) ** 7                        # thin bright veins
    fine = (1 - np.abs(np.sin((t * 2.7 + 3 * n2) * math.pi))) ** 18 * 0.6
    s = np.clip(v + fine, 0, 1)
    if dark:
        a = 10 + s * 200 + (n2 - 0.5) * 20     # black ground, light grey swirls
    else:
        a = 250 - s * 200 - (n2 - 0.5) * 15
    return finish(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)))


def composition():
    x, y = grid(1)
    n = noise(11, 60, 4)
    w = noise(12, 300, 3)
    n = 0.6 * n + 0.4 * noise(13, 30, 3) + (w - 0.5) * 0.3
    return finish(from_mask(n > np.median(n), 255, 0))


def bez(p0, p1, p2, p3, n=40):
    return [((1-t)**3*p0[0]+3*(1-t)**2*t*p1[0]+3*(1-t)*t*t*p2[0]+t**3*p3[0],
             (1-t)**3*p0[1]+3*(1-t)**2*t*p1[1]+3*(1-t)*t*t*p2[1]+t**3*p3[1]) for t in np.linspace(0, 1, n)]


# Boteh outline in unit space (y down): round body at the bottom, tip hooking over to the left.
BOTEH = (bez((-0.05, -1.05), (0.55, -0.85), (0.85, 0.35), (0.1, 0.62))
         + bez((0.1, 0.62), (-0.55, 0.85), (-0.85, -0.05), (-0.35, -0.45))
         + bez((-0.35, -0.45), (-0.1, -0.65), (0.15, -0.75), (-0.05, -1.05)))


def paisley_motif(d, cx, cy, s, ang, ink, ground, lw):
    c, si = math.cos(ang), math.sin(ang)
    def place(pts, k=1.0, ox=0.08, oy=0.2):
        out = []
        for px, py in pts:
            px, py = ox + (px - ox) * k, oy + (py - oy) * k
            out.append((cx + (px * c - py * si) * s, cy + (px * si + py * c) * s))
        return out
    d.polygon(place(BOTEH), fill=ground)
    for k, w in ((1.0, lw * 1.5), (0.74, lw), (0.5, lw * 0.8)):
        p = place(BOTEH, k); d.line(p + p[:1], fill=ink, width=max(1, int(w)), joint='curve')
    ring = place(BOTEH, 1.18)
    for i in range(0, len(ring), 5):
        rx, ry = ring[i]; r = lw * 0.9
        d.ellipse((rx - r, ry - r, rx + r, ry + r), fill=ink)
    hx, hy = place([(0.08, 0.2)])[0]
    for j in range(6):
        a = j * math.pi / 3
        px, py = hx + math.cos(a) * s * 0.11, hy + math.sin(a) * s * 0.11
        r = s * 0.06
        d.ellipse((px - r, py - r, px + r, py + r), outline=ink, width=max(1, int(lw * 0.8)))
    r = s * 0.045
    d.ellipse((hx - r, hy - r, hx + r, hy + r), fill=ink)


def paisley(dark=True):
    ink, ground = (230, 0) if dark else (0, 255)
    img = Image.new('L', (W * SS, H * SS), ground)
    d = ImageDraw.Draw(img)
    s, step = 300 * SS, 360 * SS
    rng = random.Random(5)
    for row in range(-1, H * SS // step + 2):
        for col in range(-1, W * SS // step + 2):
            cx = col * step + (step / 2 if row % 2 else 0)
            cy = row * step * 0.9
            ang = math.radians(-35 if (row + col) % 2 == 0 else 145)
            paisley_motif(d, cx, cy, s * 0.55, ang, ink, ground, 5 * SS)
            # little four-dot sprigs in the gaps
            gx, gy = cx + step / 2, cy + step * 0.45
            for a in range(4):
                px, py = gx + math.cos(a * math.pi / 2) * 14 * SS, gy + math.sin(a * math.pi / 2) * 14 * SS
                d.ellipse((px - 6 * SS, py - 6 * SS, px + 6 * SS, py + 6 * SS), fill=ink)
    return finish(img)


def polka(dark=True, r=20, step=96):
    fg, bg = (255, 0) if dark else (0, 255)
    img = Image.new('L', (W * SS, H * SS), bg); d = ImageDraw.Draw(img)
    for j, yy in enumerate(range(0, H + step, step // 1)):
        off = step / 2 if j % 2 else 0
        for xx in np.arange(-step + off, W + step, step):
            d.ellipse(((xx - r) * SS, (yy - r) * SS, (xx + r) * SS, (yy + r) * SS), fill=fg)
    return finish(img)


def pinstripe():
    x, y = grid()
    return finish(from_mask((x % 64) < 5, 221, 34))


def stripes():
    x, y = grid()
    return finish(from_mask(((x + y) % 140) < 70, 0, 102))


def graph():
    x, y = grid()
    a = np.full(x.shape, 255, np.float32)
    a[((x % 64) < 2.5) | ((y % 64) < 2.5)] = 170
    a[((x % 320) < 5) | ((y % 320) < 5)] = 85
    return finish(Image.fromarray(a.astype(np.uint8)))


def houndstooth(cell=16):
    """True houndstooth: a 2/2 twill with four dark and four light threads each way."""
    x, y = grid()
    cx, cy = (x // cell).astype(int), (y // cell).astype(int)
    warp_on_top = ((cx + cy) % 4) < 2
    warp_dark, weft_dark = (cx % 8) < 4, (cy % 8) < 4
    return finish(from_mask(np.where(warp_on_top, warp_dark, weft_dark), 0, 255))


def herringbone():
    x, y = grid()
    col = (x // 80).astype(int)
    t = np.where(col % 2 == 0, y + x, y - x)
    return finish(from_mask((t % 56) < 28, 17, 136))


def chevron():
    x, y = grid()
    p = 160
    t = y + np.abs((x % p) - p / 2)
    return finish(from_mask((t % 100) < 50, 0, 204))


def waves():
    x, y = grid()
    t = y + 26 * np.sin(x / 70.0)
    return finish(from_mask((t % 60) < 8, 221, 17))


def contours():
    n = noise(21, 1100, 5, SS)
    f = (n * 22) % 1
    return finish(from_mask((f < 0.09), 221, 0))


def hexagons():
    img = Image.new('L', (W * SS, H * SS), 0); d = ImageDraw.Draw(img)
    r = 70 * SS; h = math.sqrt(3) * r
    for row in range(-1, int(H * SS / h) + 2):
        for col in range(-1, int(W * SS / (1.5 * r)) + 2):
            cx = col * 1.5 * r; cy = row * h + (h / 2 if col % 2 else 0)
            pts = [(cx + r * math.cos(math.radians(60 * i)), cy + r * math.sin(math.radians(60 * i))) for i in range(6)]
            d.line(pts + pts[:1], fill=204, width=5 * SS)
    return finish(img)


def scallops():
    img = Image.new('L', (W * SS, H * SS), 0); d = ImageDraw.Draw(img)
    r = 90 * SS
    rows = list(range(-1, int(H * SS / (r * 0.75)) + 2))
    for row in reversed(rows):                 # bottom rows first, upper ones overlap them
        cy = row * r * 0.75
        for col in range(-1, int(W * SS / (r * 2)) + 2):
            cx = col * 2 * r + (r if row % 2 else 0)
            for k, c in ((1.0, 221), (0.97, 0), (0.7, 153), (0.66, 0), (0.4, 153), (0.36, 0)):
                d.ellipse((cx - r * k, cy - r * k, cx + r * k, cy + r * k), fill=c)
    return finish(img)


def stars():
    img = Image.new('L', (W * SS, H * SS), 0); d = ImageDraw.Draw(img)
    rng = random.Random(9)
    for _ in range(260):
        cx, cy = rng.uniform(0, W * SS), rng.uniform(0, H * SS)
        R = rng.choice((10, 14, 20, 28)) * SS; a0 = rng.uniform(0, math.pi)
        pts = [(cx + (R if i % 2 == 0 else R * 0.42) * math.cos(a0 + i * math.pi / 5),
                cy + (R if i % 2 == 0 else R * 0.42) * math.sin(a0 + i * math.pi / 5)) for i in range(10)]
        d.polygon(pts, fill=rng.choice((153, 204, 255)))
    return finish(img)


def mosaic():
    img = Image.new('L', (W, H), 0); d = ImageDraw.Draw(img)
    rng = random.Random(4); s = 160
    for gy in range(0, H + s, s):
        for gx in range(0, W + s, s):
            a, b, c, e = (gx, gy), (gx + s, gy), (gx + s, gy + s), (gx, gy + s)
            g = [0, 34, 68, 102, 136]
            if rng.random() < 0.5:
                d.polygon([a, b, c], fill=rng.choice(g)); d.polygon([a, c, e], fill=rng.choice(g))
            else:
                d.polygon([a, b, e], fill=rng.choice(g)); d.polygon([b, c, e], fill=rng.choice(g))
    return finish(img)


def gingham():
    x, y = grid()
    a = ((x % 120) < 60).astype(np.float32) + ((y % 120) < 60).astype(np.float32)
    return finish(Image.fromarray((255 - a * 85).astype(np.uint8)))


def plaid():
    x, y = grid()
    def band(t):
        m = t % 300
        return (m < 90) * 1.0 + ((m > 150) & (m < 165)) * 0.8 + ((m > 200) & (m < 206)) * 0.6
    a = 200 - 70 * band(x) - 70 * band(y)
    return finish(Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)))


def weave():
    x, y = grid()
    c = 40
    cx, cy = (x // c).astype(int), (y // c).astype(int)
    fx, fy = (x % c) / c, (y % c) / c
    horiz = (cx + cy) % 2 == 0
    shade = np.where(horiz, np.sin(fy * math.pi), np.sin(fx * math.pi))
    return finish(Image.fromarray((20 + shade * 110).astype(np.uint8)))


def deco_fans():
    img = Image.new('L', (W * SS, H * SS), 0); d = ImageDraw.Draw(img)
    r = 120 * SS
    for row in range(-1, int(H * SS / r) + 2):
        for col in range(-1, int(W * SS / (2 * r)) + 2):
            cx = col * 2 * r + (r if row % 2 else 0); cy = row * r
            for k in range(1, 7):
                rr = r * k / 6
                d.arc((cx - rr, cy - rr, cx + rr, cy + rr), 180, 360, fill=204, width=3 * SS)
            for k in range(0, 13):
                a = math.pi + k * math.pi / 12
                d.line((cx, cy, cx + r * math.cos(a), cy + r * math.sin(a)), fill=204, width=2 * SS)
    return finish(img)


# ---------------------------------------------------------------- scattered motifs
def heart_pts(cx, cy, s, ang=0.0, flip=False):
    pts = []
    for i in range(120):
        t = i / 120 * 2 * math.pi
        hx = 16 * math.sin(t) ** 3 / 17
        hy = -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)) / 17
        if flip:
            hy = -hy
        c, si = math.cos(ang), math.sin(ang)
        pts.append((cx + (hx * c - hy * si) * s, cy + (hx * si + hy * c) * s))
    return pts


def m_heart(d, cx, cy, s, ink, ang):
    d.polygon(heart_pts(cx, cy, s, ang), fill=ink)


def m_shamrock(d, cx, cy, s, ink, ang):
    for k in range(3):                                 # three heart leaves, points to the centre
        a = ang + k * 2 * math.pi / 3
        lx, ly = cx + math.sin(a) * s * 0.5, cy - math.cos(a) * s * 0.5
        d.polygon(heart_pts(lx, ly, s * 0.55, a, flip=False), fill=ink)
    a = ang + math.pi                                  # curved stem between the lower leaves
    pts = [(cx + math.sin(a + 0.35 * u) * s * 1.1 * u, cy - math.cos(a + 0.35 * u) * s * 1.1 * u) for u in np.linspace(0, 1, 12)]
    d.line(pts, fill=ink, width=max(2, int(s * 0.12)), joint='curve')


def m_club(d, cx, cy, s, ink, ang):
    r = s * 0.32
    for ox, oy in ((0, -0.38), (-0.36, 0.08), (0.36, 0.08)):
        d.ellipse((cx + ox * s - r, cy + oy * s - r, cx + ox * s + r, cy + oy * s + r), fill=ink)
    d.polygon([(cx, cy), (cx - s * 0.25, cy + s * 0.75), (cx + s * 0.25, cy + s * 0.75)], fill=ink)


def m_spade(d, cx, cy, s, ink, ang):
    d.polygon(heart_pts(cx, cy, s * 0.85, math.pi), fill=ink)
    d.polygon([(cx, cy + s * 0.2), (cx - s * 0.25, cy + s * 0.85), (cx + s * 0.25, cy + s * 0.85)], fill=ink)


def m_diamond(d, cx, cy, s, ink, ang):
    d.polygon([(cx, cy - s * 0.8), (cx + s * 0.55, cy), (cx, cy + s * 0.8), (cx - s * 0.55, cy)], fill=ink)


def m_daisy(d, cx, cy, s, ink, ang, ground=0):
    for k in range(8):
        a = ang + k * math.pi / 4
        pts = []
        for i in range(40):
            t = i / 40 * 2 * math.pi
            px, py = math.cos(t) * 0.42, math.sin(t) * 0.16
            px += 0.5
            pts.append((cx + (px * math.cos(a) - py * math.sin(a)) * s, cy + (px * math.sin(a) + py * math.cos(a)) * s))
        d.polygon(pts, fill=ink)
    r = s * 0.2
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=ground)
    r = s * 0.13
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=ink)


def m_snowflake(d, cx, cy, s, ink, ang):
    w = max(2, int(s * 0.07))
    for k in range(6):
        a = ang + k * math.pi / 3
        ex, ey = cx + math.cos(a) * s, cy + math.sin(a) * s
        d.line((cx, cy, ex, ey), fill=ink, width=w)
        for f in (0.45, 0.7):
            bx, by = cx + math.cos(a) * s * f, cy + math.sin(a) * s * f
            for sgn in (-1, 1):
                b = a + sgn * math.pi / 4
                d.line((bx, by, bx + math.cos(b) * s * 0.3, by + math.sin(b) * s * 0.3), fill=ink, width=w)


def m_moon(d, cx, cy, s, ink, ang, ground=0):
    r = s * 0.7
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=ink)
    ox, oy = math.cos(ang) * r * 0.45, math.sin(ang) * r * 0.45
    d.ellipse((cx + ox - r * 0.85, cy + oy - r * 0.85, cx + ox + r * 0.85, cy + oy + r * 0.85), fill=ground)


def m_leaf(d, cx, cy, s, ink, ang, ground=0):
    pts = []
    for i in range(60):
        t = i / 60 * 2 * math.pi
        px, py = math.cos(t) * 0.8, math.sin(t) * 0.35 * (1 - 0.3 * math.cos(t))
        pts.append((cx + (px * math.cos(ang) - py * math.sin(ang)) * s, cy + (px * math.sin(ang) + py * math.cos(ang)) * s))
    d.polygon(pts, fill=ink)
    d.line((cx - math.cos(ang) * s * 0.95, cy - math.sin(ang) * s * 0.95, cx + math.cos(ang) * s * 0.7, cy + math.sin(ang) * s * 0.7), fill=ground, width=max(2, int(s * 0.06)))


def scatter(motif, dark=True, size=60, step=170, tilt=25, ground_needed=False, mix=None):
    """Repeat a motif in a half-drop grid, alternating tilt; mix = list of motifs to cycle."""
    ink, ground = (221, 0) if dark else (0, 255)
    img = Image.new('L', (W * SS, H * SS), ground); d = ImageDraw.Draw(img)
    st = step * SS
    for row in range(-1, int(H * SS / st * 2) + 2):
        for col in range(-1, int(W * SS / st) + 2):
            cx = col * st + (st / 2 if row % 2 else 0); cy = row * st / 2
            ang = math.radians(tilt if (row + col) % 2 else -tilt)
            m = mix[(row * 3 + col) % len(mix)] if mix else motif
            kw = {'ground': ground} if m in (m_daisy, m_moon, m_leaf) else {}
            m(d, cx, cy, size * SS, ink, ang, **kw)
    return finish(img)


# ---------------------------------------------------------------- the list
# label: 'none' | 'band' | 'box'; text: 'white' | 'black'
PLAIN = [
    ('black', 'Black', 0), ('grey17', 'Charcoal 1', 17), ('grey34', 'Charcoal 2', 34),
    ('grey51', 'Charcoal 3', 51), ('grey68', 'Dark grey', 68), ('grey85', 'Slate 1', 85),
    ('grey102', 'Slate 2', 102), ('grey119', 'Mid grey', 119), ('grey136', 'Stone 1', 136),
    ('grey153', 'Stone 2', 153), ('grey187', 'Light grey', 187), ('grey221', 'Pale grey', 221),
    ('white', 'White', 255),
]
PATTERNS = [
    ('marble-black', 'Marble (black)', lambda: marble(True), 'white', 'band'),
    ('marble-white', 'Marble (white)', lambda: marble(False), 'black', 'band'),
    ('composition', 'Composition book', composition, 'black', 'box'),
    ('paisley-black', 'Paisley (black)', lambda: paisley(True), 'white', 'band'),
    ('paisley-white', 'Paisley (white)', lambda: paisley(False), 'black', 'band'),
    ('polka-black', 'Polka dots (black)', lambda: polka(True), 'white', 'band'),
    ('polka-white', 'Polka dots (white)', lambda: polka(False), 'black', 'band'),
    ('pinstripe', 'Pinstripe', pinstripe, 'white', 'band'),
    ('stripes', 'Diagonal stripes', stripes, 'white', 'band'),
    ('graph', 'Graph paper', graph, 'black', 'box'),
    ('houndstooth', 'Houndstooth', houndstooth, 'black', 'box'),
    ('herringbone', 'Herringbone', herringbone, 'white', 'band'),
    ('chevron', 'Chevron', chevron, 'white', 'band'),
    ('waves', 'Waves', waves, 'white', 'band'),
    ('contours', 'Contour map', contours, 'white', 'band'),
    ('hexagons', 'Honeycomb', hexagons, 'white', 'band'),
    ('scallops', 'Fish scales', scallops, 'white', 'band'),
    ('deco', 'Art deco fans', deco_fans, 'white', 'band'),
    ('stars', 'Stars', stars, 'white', 'band'),
    ('mosaic', 'Mosaic', mosaic, 'white', 'band'),
    ('gingham', 'Gingham', gingham, 'black', 'box'),
    ('plaid', 'Plaid', plaid, 'black', 'box'),
    ('weave', 'Carbon weave', weave, 'white', 'band'),
    ('shamrocks-black', 'Shamrocks (black)', lambda: scatter(m_shamrock, True), 'white', 'band'),
    ('shamrocks-white', 'Shamrocks (white)', lambda: scatter(m_shamrock, False), 'black', 'band'),
    ('hearts-black', 'Hearts (black)', lambda: scatter(m_heart, True, 55), 'white', 'band'),
    ('hearts-white', 'Hearts (white)', lambda: scatter(m_heart, False, 55), 'black', 'band'),
    ('suits', 'Card suits', lambda: scatter(None, True, 55, mix=[m_heart, m_club, m_diamond, m_spade], tilt=0), 'white', 'band'),
    ('daisies', 'Daisies', lambda: scatter(m_daisy, True, 70, 190), 'white', 'band'),
    ('snowflakes', 'Snowflakes', lambda: scatter(m_snowflake, True, 55, 180, 15), 'white', 'band'),
    ('moons', 'Moons and stars', lambda: scatter(None, True, 50, 170, 30, mix=[m_moon, lambda d, cx, cy, s, ink, ang: star(d, cx, cy, s * 0.6, ink, ang)]), 'white', 'band'),
    ('leaves', 'Leaves', lambda: scatter(m_leaf, True, 70, 180, 40), 'white', 'band'),
]


def star(d, cx, cy, R, ink, a0):
    pts = [(cx + (R if i % 2 == 0 else R * 0.42) * math.cos(a0 + i * math.pi / 5),
            cy + (R if i % 2 == 0 else R * 0.42) * math.sin(a0 + i * math.pi / 5)) for i in range(10)]
    d.polygon(pts, fill=ink)


def thumb(img):
    """Preview = a close-up: the middle 960 x 1280 of the page at half size, so thin lines stay visible."""
    l, t = (W - 960) // 2, (H - 1280) // 2
    return img.crop((l, t, l + 960, t + 1280)).resize((480, 640), Image.LANCZOS)


def main():
    if os.environ.get('THUMBS_ONLY') == '1':          # remake previews from the pictures already drawn
        for sid, *_r in PATTERNS:
            im = Image.open(os.path.join(ROOT, 'assets', 'bg', f'{sid}.png')).convert('L')
            thumb(im).save(os.path.join(ROOT, 'assets', 'thumbs', f'{sid}.png'), optimize=True)
        return
    import sys
    only = set(sys.argv[1:])
    os.makedirs(os.path.join(ROOT, 'assets', 'bg'), exist_ok=True)
    os.makedirs(os.path.join(ROOT, 'assets', 'thumbs'), exist_ok=True)
    lines = ['/** Generated by tools/make_styles.py. Do not edit by hand. */',
             'export type Style = {id: string; name: string; group: "plain" | "pattern"; shade?: number; bg?: any; thumb?: any; text: "white" | "black"; label: "none" | "band" | "box"};',
             'export const STYLES: Style[] = [']
    for sid, name, shade in PLAIN:
        lines.append(f"  {{id: '{sid}', name: '{name}', group: 'plain', shade: {shade}, text: '{'white' if shade <= 153 else 'black'}', label: 'none'}},")
    for sid, name, fn, text, label in PATTERNS:
        bg = os.path.join(ROOT, 'assets', 'bg', f'{sid}.png')
        if not only or sid in only:
            print('drawing', sid, flush=True)
            img = fn()
            img.convert('P', palette=Image.ADAPTIVE, colors=16).save(bg, optimize=True)
            thumb(img).save(os.path.join(ROOT, 'assets', 'thumbs', f'{sid}.png'), optimize=True)
        lines.append(f"  {{id: '{sid}', name: '{name}', group: 'pattern', bg: require('../assets/bg/{sid}.png'), thumb: require('../assets/thumbs/{sid}.png'), text: '{text}', label: '{label}'}},")
    lines.append('];')
    open(os.path.join(ROOT, 'src', 'styles.ts'), 'w').write('\n'.join(lines) + '\n')


if __name__ == '__main__':
    main()
