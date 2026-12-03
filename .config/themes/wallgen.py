#!/usr/bin/env python3
"""Generate one wallpaper per theme (1920x1080) into ~/.config/themes/walls/<name>.png"""
import json, math, os, random, sys
from PIL import Image, ImageDraw, ImageFilter

W, H = 1920, 1080
HERE = os.path.dirname(os.path.abspath(__file__))


def rgb(h, a=255):
    h = h.lstrip('#')
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


def mix(a, b, t):
    return tuple(int(x + (y - x) * t) for x, y in zip(a, b))


def vgrad(top, bottom, h=H):
    img = Image.new('RGBA', (W, h))
    d = ImageDraw.Draw(img)
    for y in range(h):
        d.line([(0, y), (W, y)], fill=mix(top, bottom, y / max(1, h - 1)))
    return img


def glow(img, blobs, blur=160):
    g = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(g)
    for x, y, r, col in blobs:
        d.ellipse([x - r, y - r, x + r, y + r], fill=col)
    return Image.alpha_composite(img, g.filter(ImageFilter.GaussianBlur(blur)))


def stars(img, n, col, rnd, ymax=H):
    s = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(s)
    for _ in range(n):
        x, y = rnd.randrange(W), rnd.randrange(ymax)
        r = rnd.choice([1, 1, 1, 2])
        d.ellipse([x - r, y - r, x + r, y + r], fill=col[:3] + (rnd.randint(40, 170),))
    return Image.alpha_composite(img, s)


def ridge(rnd, base_y, amp, rough):
    pts, y = [], base_y
    freqs = [(rnd.uniform(0.002, 0.004), rnd.uniform(0, 6)), (rnd.uniform(0.006, 0.01), rnd.uniform(0, 6)),
             (rnd.uniform(0.02, 0.03), rnd.uniform(0, 6))]
    for x in range(0, W + 8, 8):
        y = base_y + amp * math.sin(x * freqs[0][0] + freqs[0][1]) \
            + amp * 0.5 * math.sin(x * freqs[1][0] + freqs[1][1]) \
            + rough * math.sin(x * freqs[2][0] + freqs[2][1])
        pts.append((x, y))
    return pts + [(W, H), (0, H)]


# ---------------- styles ----------------
def waves(t, rnd):
    img = vgrad(rgb(t['crust']), rgb(t['base']))
    img = glow(img, [(1500, 250, 420, rgb(t['mauve'], 70)), (350, 850, 480, rgb(t['blue'], 60)),
                     (1100, 700, 300, rgb(t['pink'], 45)), (200, 150, 250, rgb(t['sapphire'], 35))])
    l = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(l)
    for i in range(14):
        off, amp, ph = 380 + i * 22, 90 + i * 6, i * 0.25
        pts = [(x, off + amp * math.sin(x / 320 + ph) + 40 * math.sin(x / 130 + ph * 2)) for x in range(-10, W + 10, 6)]
        d.line(pts, fill=rgb(t['mauve'] if i % 2 else t['blue'], 25 + i * 5), width=2)
    img = Image.alpha_composite(img, l.filter(ImageFilter.GaussianBlur(0.8)))
    return stars(img, 160, rgb(t['text']), rnd)


def city(t, rnd):
    img = vgrad(rgb(t['crust']), mix(rgb(t['mauve']), rgb(t['base']), 0.55))
    img = glow(img, [(960, 900, 700, rgb(t['pink'], 70)), (300, 1000, 400, rgb(t['blue'], 60)),
                     (1650, 950, 420, rgb(t['mauve'], 60))], 200)
    img = stars(img, 220, rgb(t['text']), rnd, ymax=600)
    # three layers of skyline, far -> near
    for layer, (col, hmin, hmax, wmin, wmax) in enumerate([
            (mix(rgb(t['surface1']), rgb(t['mauve']), 0.25), 220, 480, 40, 90),
            (rgb(t['surface0']), 160, 400, 50, 120),
            (rgb(t['crust']), 90, 300, 60, 150)]):
        lay = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(lay)
        x = -20
        while x < W:
            w, h = rnd.randint(wmin, wmax), rnd.randint(hmin, hmax)
            top = H - h - layer * 10
            d.rectangle([x, top, x + w, H], fill=col)
            if rnd.random() < 0.3:  # antenna
                d.rectangle([x + w // 2 - 1, top - 30, x + w // 2 + 1, top], fill=col)
            # lit windows
            for wy in range(top + 10, H - 10, 16):
                for wx in range(x + 6, x + w - 8, 12):
                    if rnd.random() < (0.10 + layer * 0.06):
                        wc = rnd.choice([t['yellow'], t['sapphire'], t['pink'], t['mauve']])
                        d.rectangle([wx, wy, wx + 4, wy + 6], fill=rgb(wc, 120 + layer * 50))
            x += w + rnd.randint(0, 8)
        img = Image.alpha_composite(img, lay.filter(ImageFilter.GaussianBlur(2 - layer * 0.8)))
    # neon horizon line
    l = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(l).line([(0, H - 2), (W, H - 2)], fill=rgb(t['mauve'], 200), width=3)
    return Image.alpha_composite(img, l.filter(ImageFilter.GaussianBlur(3)))


def moon(t, rnd):
    img = vgrad(rgb(t['crust']), rgb(t['surface0']))
    img = glow(img, [(1400, 330, 330, rgb(t['pink'], 60)), (400, 900, 500, rgb(t['mauve'], 55)),
                     (1000, 1100, 600, rgb(t['blue'], 30))], 180)
    img = stars(img, 260, rgb(t['text']), rnd)
    m = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(m)
    cx, cy, r = 1400, 330, 130
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=rgb(t['pink'], 255))
    d.ellipse([cx - r + 55, cy - r - 25, cx + r + 55, cy + r - 25], fill=(0, 0, 0, 0))  # crescent cut
    cut = Image.new('L', (W, H), 0)
    ImageDraw.Draw(cut).ellipse([cx - r + 55, cy - r - 25, cx + r + 55, cy + r - 25], fill=255)
    m.putalpha(Image.composite(Image.new('L', (W, H), 0), m.getchannel('A'), cut))
    img = Image.alpha_composite(img, m.filter(ImageFilter.GaussianBlur(1)))
    # soft rolling hills
    for i, (col, by, amp) in enumerate([(rgb(t['surface1']), 820, 60), (rgb(t['surface0']), 900, 50), (rgb(t['crust']), 980, 40)]):
        hl = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(hl).polygon(ridge(rnd, by, amp, 4), fill=col)
        img = Image.alpha_composite(img, hl.filter(ImageFilter.GaussianBlur(1.5)))
    return img


def sunset(t, rnd):
    img = vgrad(rgb(t['crust']), mix(rgb(t['peach']), rgb(t['base']), 0.35), h=H)
    img = glow(img, [(960, 700, 520, rgb(t['peach'], 70)), (960, 700, 300, rgb(t['yellow'], 60))], 150)
    img = stars(img, 120, rgb(t['text']), rnd, ymax=450)
    s = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(s)
    cx, cy, r = 960, 700, 260
    for y in range(cy - r, cy + 1):  # striped retro sun
        k = (y - (cy - r)) / r
        col = mix(rgb(t['yellow']), rgb(t['red']), k)
        half = int(math.sqrt(max(0, r * r - (y - cy) ** 2)))
        gap = k > 0.45 and (y // max(3, int(14 * (1 - k) + 3))) % 3 == 0
        if not gap:
            d.line([(cx - half, y), (cx + half, y)], fill=col)
    img = Image.alpha_composite(img, s)
    for col, by, amp, rough in [(mix(rgb(t['surface1']), rgb(t['peach']), 0.2), 690, 90, 18),
                                (rgb(t['surface0']), 780, 70, 14), (rgb(t['crust']), 880, 50, 10)]:
        m = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(m).polygon(ridge(rnd, by, amp, rough), fill=col)
        img = Image.alpha_composite(img, m)
    return img


def aurora(t, rnd):
    img = vgrad(rgb(t['crust']), rgb(t['base']))
    img = stars(img, 300, rgb(t['text']), rnd, ymax=750)
    a = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(a)
    for band, col in enumerate([t['green'], t['teal'], t['mauve'], t['pink']]):
        base = 260 + band * 70
        for x in range(0, W, 3):
            y = base + 120 * math.sin(x / 380 + band) + 40 * math.sin(x / 150 + band * 2)
            hgt = 140 + 80 * math.sin(x / 210 + band * 1.7)
            for k in range(0, int(hgt), 6):
                alpha = int(150 * (1 - k / hgt) ** 1.5)
                d.line([(x, y - k), (x + 3, y - k)], fill=rgb(col, alpha), width=4)
    img = Image.alpha_composite(img, a.filter(ImageFilter.GaussianBlur(14)))
    for col, by, amp, rough in [(rgb(t['surface1']), 720, 110, 22), (rgb(t['surface0']), 820, 80, 16),
                                (rgb(t['crust']), 930, 50, 10)]:
        m = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(m).polygon(ridge(rnd, by, amp, rough), fill=col)
        img = Image.alpha_composite(img, m)
    return img


STYLES = dict(waves=waves, city=city, moon=moon, sunset=sunset, aurora=aurora)

if __name__ == '__main__':
    themes = {k: v for k, v in json.load(open(os.path.join(HERE, 'themes.json'))).items() if not k.startswith('_')}
    only = sys.argv[1:]
    os.makedirs(os.path.join(HERE, 'walls'), exist_ok=True)
    for name, t in themes.items():
        if only and name not in only:
            continue
        img = STYLES[t['wall']](t, random.Random(name)).convert('RGB')
        out = os.path.join(HERE, 'walls', f'{name}.png')
        img.save(out)
        img.resize((320, 180), Image.LANCZOS).save(os.path.join(HERE, 'walls', f'{name}.thumb.png'))
        print(out)
