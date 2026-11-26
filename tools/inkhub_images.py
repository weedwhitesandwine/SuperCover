"""Make the InkHub listing pictures (hero + previews), 1920 x 2560, 16 greys.
   uv run -q --with pillow==11.3.0 --with numpy==2.3.4 python -I tools/inkhub_images.py OUTDIR"""
import os, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_styles as ms
import styles_preview as sp

W, H = 1920, 2560
FONTS = os.path.join(HERE, '..', 'assets', 'fonts')
BOLD, SEMI = os.path.join(FONTS, 'Jost-Bold.ttf'), os.path.join(FONTS, 'Jost-SemiBold.ttf')
PAT = {sid: (txt, label) for sid, _, _, txt, label in ms.PATTERNS}


def bg(sid):
    return Image.open(os.path.join(HERE, '..', 'assets', 'bg', f'{sid}.png'))


def make(sid, t1, t2, l1='', l2='', text=None, label=None):
    if sid in PAT:
        txt, lab = PAT[sid]
        return sp.cover(bg(sid), text or txt, label or lab, t1, t2, l1, l2)
    shade = dict((s, v) for s, _, v in ms.PLAIN)[sid]
    return sp.cover(shade, text or ('white' if shade <= 153 else 'black'), label or 'none', t1, t2, l1, l2)


def spaced(d, s, path, size, spacing, cx, y, fill):
    f = ImageFont.truetype(path, size)
    ws = [f.getlength(c) for c in s]
    x = cx - (sum(ws) + spacing * (len(s) - 1)) / 2
    for c, w in zip(s, ws):
        d.text((x, y), c, font=f, fill=fill, anchor='ls'); x += w + spacing


def centred(d, s, path, size, cx, y, fill):
    d.text((cx, y), s, font=ImageFont.truetype(path, size), fill=fill, anchor='ms')


def place(canvas, cover, w, cx, cy, angle=0, shadow=True):
    h = round(w * 4 / 3)
    c = cover.convert('RGB').resize((w, h), Image.LANCZOS)
    framed = Image.new('RGBA', (w + 6, h + 6), (0, 0, 0, 255))
    framed.paste(c, (3, 3))
    if angle:
        framed = framed.rotate(angle, resample=Image.BICUBIC, expand=True)
    x, y = round(cx - framed.width / 2), round(cy - framed.height / 2)
    if shadow:
        sh = Image.new('RGBA', framed.size, (0, 0, 0, 0))
        sh.paste((0, 0, 0, 110), mask=framed.split()[3])
        sh = sh.filter(ImageFilter.GaussianBlur(14))
        canvas.paste(sh, (x + 18, y + 22), sh)
    canvas.paste(framed, (x, y), framed)


def q16(img):
    return img.convert('L').point(lambda v: round(v / 17) * 17)


def thumb(sid, w):
    if sid in PAT:
        im = bg(sid).convert('RGB')
    else:
        v = dict((s, v) for s, _, v in ms.PLAIN)[sid]
        im = Image.new('RGB', (1920, 2560), (v, v, v))
    return im.resize((w, round(w * 4 / 3)), Image.LANCZOS)


def step(d, n, title, x, y):
    r = 52
    d.ellipse((x - r, y - r, x + r, y + r), fill=(0, 0, 0))
    centred(d, str(n), BOLD, 64, x, y + 23, (255, 255, 255))
    d.text((x + 90, y + 22), title, font=ImageFont.truetype(BOLD, 72), fill=(0, 0, 0), anchor='ls')


def field(d, x, y, w, label, value):
    d.text((x, y), label, font=ImageFont.truetype(SEMI, 38), fill=(0, 0, 0), anchor='ls')
    d.rounded_rectangle((x, y + 18, x + w, y + 118), radius=16, outline=(0, 0, 0), width=4)
    d.text((x + 26, y + 88), value, font=ImageFont.truetype(SEMI, 54), fill=(0, 0, 0), anchor='ls')
    tx = x + 26 + ImageFont.truetype(SEMI, 54).getlength(value) + 6
    d.line((tx, y + 38, tx, y + 100), fill=(0, 0, 0), width=4)       # text cursor


def arrow(d, x, y0, y1):
    d.line((x, y0, x, y1 - 30), fill=(0, 0, 0), width=10)
    d.polygon([(x - 34, y1 - 40), (x + 34, y1 - 40), (x, y1)], fill=(0, 0, 0))


def hero():
    img = Image.new('RGB', (W, H), (255, 255, 255))
    d = ImageDraw.Draw(img)
    spaced(d, 'SUPERCOVER', BOLD, 180, 44, W / 2, 300, (0, 0, 0))
    centred(d, 'Make your own notebook covers, right on your Supernote', SEMI, 62, W / 2, 420, (0, 0, 0))

    L = 150
    # 1: type
    step(d, 1, 'Type your title', L, 600)
    field(d, L + 90, 730, 640, 'Title', 'Work')
    field(d, L + 90 + 700, 730, 640, 'Second line', 'Notes')
    arrow(d, L, 680, 1000)

    # 2: pick
    step(d, 2, 'Pick a background', L, 1060)
    picks = ['black', 'grey119', 'white', 'marble-black', 'paisley-black', 'houndstooth', 'hearts-white', 'plaid']
    tw, gap = 165, 22
    for i, sid in enumerate(picks):
        x, y = L + 90 + i * (tw + gap), 1150
        img.paste(thumb(sid, tw), (x, y))
        sel = sid == 'marble-black'
        d.rectangle((x - (9 if sel else 2), y - (9 if sel else 2), x + tw + (8 if sel else 1), y + round(tw * 4 / 3) + (8 if sel else 1)),
                    outline=(0, 0, 0), width=10 if sel else 2)
    centred(d, '37 built in, or use your own pictures', SEMI, 44, L + 90 + (len(picks) * (tw + gap) - gap) / 2, 1460, (0, 0, 0))
    arrow(d, W / 2, 1490, 1580)

    cov = make('marble-black', 'WORK', 'NOTES', 'Digital Memo Book', 'Made for Ideas')
    place(img, cov, 600, W / 2, 2000, 0)
    d.rectangle((0, H - 110, W, H), fill=(0, 0, 0))
    centred(d, 'White or black letters  ·  band, box or nothing behind  ·  Manta and Nomad', SEMI, 44, W / 2, H - 42, (255, 255, 255))
    return q16(img)


def grid(title, sub, ids, cols):
    img = Image.new('RGB', (W, H), (255, 255, 255))
    d = ImageDraw.Draw(img)
    spaced(d, title, BOLD, 120, 24, W / 2, 250, (0, 0, 0))
    centred(d, sub, SEMI, 56, W / 2, 360, (0, 0, 0))
    rows = (len(ids) + cols - 1) // cols
    gap = 28
    top, bottom = 440, H - 60
    cw = min((W - 120 - gap * (cols - 1)) / cols, ((bottom - top - gap * (rows - 1)) / rows) * 3 / 4)
    ch = cw * 4 / 3
    x0 = (W - (cols * cw + (cols - 1) * gap)) / 2
    y0 = top + ((bottom - top) - (rows * ch + (rows - 1) * gap)) / 2
    for i, (sid, t1, t2) in enumerate(ids):
        r, c = divmod(i, cols)
        cov = make(sid, t1, t2, 'Digital Memo Book', 'Made for Ideas').convert('RGB').resize((round(cw), round(ch)), Image.LANCZOS)
        x, y = round(x0 + c * (cw + gap)), round(y0 + r * (ch + gap))
        img.paste(cov, (x, y))
        d.rectangle((x - 2, y - 2, x + round(cw) + 1, y + round(ch) + 1), outline=(0, 0, 0), width=2)
    return q16(img)


WORDS = ['WORK', 'IDEA', 'TRAVEL', 'MEETING', 'READING', 'STUDY', 'MUSIC', 'HEALTH', 'DAILY', 'GYM', 'LYRICS', 'CLIENT', 'SCHOOL', 'PHOTO', 'RUNNING', 'LANGUAGE']


def labels():
    img = Image.new('RGB', (W, H), (255, 255, 255))
    d = ImageDraw.Draw(img)
    spaced(d, 'YOUR LOOK', BOLD, 120, 24, W / 2, 250, (0, 0, 0))
    centred(d, 'White or black letters, with a band, a box or nothing behind', SEMI, 52, W / 2, 360, (0, 0, 0))
    items = [
        (make('marble-black', 'WORK', 'NOTES', 'Digital Memo Book', 'Made for Ideas', 'white', 'band'), 'Band'),
        (make('plaid', 'TRAVEL', 'NOTES', 'Digital Memo Book', 'Made for Ideas', 'black', 'box'), 'Box'),
        (make('grey119', 'IDEA', 'NOTES', 'Digital Memo Book', 'Made for Ideas', 'white', 'none'), 'Nothing'),
        (make('white', 'STUDY', 'NOTES', 'Digital Memo Book', 'Made for Ideas', 'black', 'none'), 'Black letters'),
    ]
    cw = 620
    for i, (cov, cap) in enumerate(items):
        r, c = divmod(i, 2)
        cx, cy = W / 2 + (c - 0.5) * (cw + 160), 960 + r * 1000
        place(img, cov, cw, cx, cy, 0, shadow=False)
        centred(d, cap, SEMI, 54, cx, cy + cw * 2 / 3 + 85, (0, 0, 0))
    return q16(img)


def main(out):
    os.makedirs(out, exist_ok=True)
    hero().save(os.path.join(out, 'SuperCover 1 hero.png'), optimize=True)
    plain = [(sid, WORDS[i % len(WORDS)], 'NOTES') for i, (sid, _, _) in enumerate(ms.PLAIN)]
    grid('PLAIN', '5 shades from black to white', plain, 3).save(os.path.join(out, 'SuperCover 2 plain.png'), optimize=True)
    pats = [(sid, WORDS[i % len(WORDS)], 'NOTES') for i, (sid, *_r) in enumerate(ms.PATTERNS)]
    grid('PATTERNS', '32 patterns, from marble and paisley to hearts and plaid', pats, 6).save(os.path.join(out, 'SuperCover 3 patterns.png'), optimize=True)
    labels().save(os.path.join(out, 'SuperCover 4 your look.png'), optimize=True)


if __name__ == '__main__':
    main(sys.argv[1])
