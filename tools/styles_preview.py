"""Draw every SuperCover style as a sample cover and write one HTML page to compare them.
   uv run -q --with pillow==11.3.0 --with numpy==2.3.4 python -I tools/styles_preview.py OUT.html
Uses the pictures already made by make_styles.py. Mirrors the plugin's own drawing
(SuperCoverModule.java): same sizes, label band/box and text placement."""
import base64, io, os, sys
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_styles as ms
FONTS = os.path.join(HERE, '..', 'assets', 'fonts')


def text(d, s, path, size, spacing, cx, baseline, colour, max_w):
    font = ImageFont.truetype(path, size)
    total = sum(font.getlength(ch) for ch in s) + spacing * len(s)
    if total > max_w:
        k = max_w / total; size, spacing = size * k, spacing * k
        font = ImageFont.truetype(path, round(size))
    widths = [font.getlength(ch) for ch in s]
    x = cx - (sum(widths) + spacing * len(s)) / 2 + spacing / 2
    for ch, cw in zip(s, widths):
        d.text((x, baseline), ch, font=font, fill=colour, anchor='ls'); x += cw + spacing


def cover(bg, txt, label, t1='WORK', t2='NOTES', l1='Digital Memo Book', l2='Made for Ideas'):
    img = bg.convert('RGB') if isinstance(bg, Image.Image) else Image.new('RGB', (1920, 2560), (bg,) * 3)
    d = ImageDraw.Draw(img)
    fg = (255, 255, 255) if txt == 'white' else (0, 0, 0)
    ground = (0, 0, 0) if txt == 'white' else (255, 255, 255)
    max_w = 1640
    if label == 'band':
        d.rectangle((0, 390, 1920, 1450), fill=ground)
    elif label == 'box':
        d.rectangle((200, 370, 1720, 1470), fill=ground, outline=fg, width=8)
        d.rectangle((222, 392, 1698, 1448), outline=fg, width=3)
        max_w = 1380
    bold, semi = os.path.join(FONTS, 'Jost-Bold.ttf'), os.path.join(FONTS, 'Jost-SemiBold.ttf')
    # both title lines share one size: shrink by the wider of the two
    f = ImageFont.truetype(bold, 270)
    widest = max(sum(f.getlength(c) for c in t) + 80 * len(t) for t in (t1, t2))
    k = min(1, max_w / widest)
    text(d, t1, bold, round(270 * k), 80 * k, 960, 700, fg, 1e9)
    text(d, t2, bold, round(270 * k), 80 * k, 960, 1000, fg, 1e9)
    text(d, l1, semi, 70, 6, 960, 1225, fg, max_w)
    text(d, l2, semi, 70, 6, 960, 1330, fg, max_w)
    return img


def uri(img):
    b = io.BytesIO(); img.resize((480, 640), Image.LANCZOS).save(b, 'PNG')
    return 'data:image/png;base64,' + base64.b64encode(b.getvalue()).decode()


def main(out_path):
    plain = [(name, uri(cover(shade, 'white' if shade <= 153 else 'black', 'none'))) for _, name, shade in ms.PLAIN]
    pat = []
    for sid, name, _, txt, label in ms.PATTERNS:
        bg = Image.open(os.path.join(HERE, '..', 'assets', 'bg', f'{sid}.png'))
        pat.append((name, uri(cover(bg, txt, label))))

    css = ('body{background:#fff;color:#000;font:17px system-ui,sans-serif;margin:0;padding:24px}'
           'h1{font-size:28px;margin:0 0 6px}h2{font-size:22px;margin:32px 0 12px}p{margin:0 0 16px;max-width:62em}'
           '.g{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:22px}'
           'figure{margin:0}img{width:100%;border:1px solid #888;display:block}'
           'figcaption{margin-top:8px;font-size:17px}b{font-size:19px;margin-right:8px}')
    out = [f'<!doctype html><meta charset="utf-8"><title>SuperCover styles</title><style>{css}</style>',
           '<h1>SuperCover styles</h1>',
           f'<p>{len(plain)} plain and {len(pat)} patterned backgrounds, every one snapped to the tablet\'s 16 greys. '
           'Patterns get a solid band or label box behind the words so they stay readable; in the plugin you can switch '
           'the band, box or nothing, and white or black text, on any style.</p>']
    n = 0
    for title, items in (('Plain', plain), ('Patterns', pat)):
        out.append(f'<h2>{title}</h2><div class="g">')
        for name, u in items:
            n += 1
            out.append(f'<figure><img src="{u}" alt=""><figcaption><b>{n}</b>{name}</figcaption></figure>')
        out.append('</div>')
    open(out_path, 'w').write('\n'.join(out))


if __name__ == '__main__':
    main(sys.argv[1])
