#!/usr/bin/env python3
"""
Build a theme from an image.

Drop pictures into ~/Wall/themes/ — each one becomes a theme named "img-<filename>".
The palette is pulled from the picture, then adjusted so text stays readable:
  * background slots (crust..surface1) = dark shades of the image's dominant hue
  * accent (mauve) = the image's most eye-catching colour, brightened for a dark UI
  * red/green/yellow/blue/... = the image's own colours closest to those hues,
    or synthesised in the image's "style" when the picture doesn't contain them
Results are cached in ~/.config/themes/cache/ and redone when the image changes.

Run directly to preview:  imagetheme.py ~/Wall/themes/foo.jpg
"""
import colorsys, hashlib, json, os, re, sys
from PIL import Image, ImageOps

IMG_DIR = os.path.expanduser('~/Wall/themes')
CACHE = os.path.expanduser('~/.config/themes/cache')
EXTS = ('.jpg', '.jpeg', '.png', '.webp', '.bmp')
VERSION = 4  # bump to invalidate caches when the algorithm changes


# ---------------------------------------------------------------- colour helpers
def to_hex(rgb):
    return '#%02x%02x%02x' % tuple(max(0, min(255, round(c * 255))) for c in rgb)


def hls(h, l, s):
    return to_hex(colorsys.hls_to_rgb(h % 1.0, max(0, min(1, l)), max(0, min(1, s))))


def lum(hexc):
    def ch(c):
        c = int(c, 16) / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    h = hexc.lstrip('#')
    r, g, b = ch(h[0:2]), ch(h[2:4]), ch(h[4:6])
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def readable(h, l, s, bg, ratio):
    """raise lightness until the colour reaches the contrast ratio against bg"""
    c = hls(h, l, s)
    while contrast(c, bg) < ratio and l < 0.95:
        l += 0.02
        c = hls(h, l, s)
    return c


def hue_dist(a, b):
    d = abs(a - b) % 1.0
    return min(d, 1 - d)


def ansi_from(t):
    return [t['surface1'], t['red'], t['green'], t['yellow'], t['blue'], t['pink'], t['teal'], t['subtext'],
            t['overlay0'], t['red'], t['green'], t['yellow'], t['blue'], t['pink'], t['teal'], t['text']]


# ---------------------------------------------------------------- extraction
def palette_of(path, n=24):
    im = Image.open(path)
    im = ImageOps.exif_transpose(im).convert('RGB')
    im.thumbnail((240, 240))
    q = im.quantize(colors=n, method=Image.Quantize.MEDIANCUT)
    pal = q.getpalette()[:n * 3]
    counts = sorted(q.getcolors(), reverse=True)
    total = sum(c for c, _ in counts)
    out = []
    for cnt, idx in counts:
        r, g, b = (pal[idx * 3 + i] / 255 for i in range(3))
        h, l, s = colorsys.rgb_to_hls(r, g, b)
        out.append(dict(h=h, l=l, s=s, w=cnt / total))
    return out


def build(path):
    cols = palette_of(path)
    # mood of the picture
    avg_l = sum(c['l'] * c['w'] for c in cols)
    avg_s = sum(c['s'] * c['w'] for c in cols)

    # dominant hue for the background: weight by area, ignore near-grey colours
    tinted = [c for c in cols if c['s'] > 0.12 and 0.05 < c['l'] < 0.9] or cols
    base = max(tinted, key=lambda c: c['w'] * (0.4 + c['s']))
    bh = base['h']
    bs = min(0.45, max(0.10, base['s'] * 0.6))      # keep backgrounds calm

    # accent = most vivid, reasonably present colour
    # (area matters more than a few bright specks; lightness near the middle is preferred)
    vivid = [c for c in cols if c['s'] > 0.18 and 0.15 < c['l'] < 0.9 and c['w'] > 0.004]
    if vivid:
        acc = max(vivid, key=lambda c: (c['s'] ** 1.3) * (c['w'] ** 0.6) * (1.2 - abs(c['l'] - 0.5)))
        ah, as_ = acc['h'], max(0.55, min(0.9, acc['s']))
    else:                                            # monochrome picture
        ah, as_ = (bh + 0.5) % 1.0, 0.45
    style_s = max(0.45, min(0.85, avg_s * 1.4 + 0.25))

    t = {}
    t['crust'] = hls(bh, 0.055, bs)
    t['mantle'] = hls(bh, 0.08, bs)
    t['base'] = hls(bh, 0.105, bs)
    t['surface0'] = hls(bh, 0.17, bs * 0.9)
    t['surface1'] = hls(bh, 0.24, bs * 0.8)
    t['overlay0'] = readable(bh, 0.42, bs * 0.6, t['base'], 3.0)
    t['text'] = readable(bh, 0.86, min(0.35, bs), t['base'], 10)
    t['subtext'] = readable(bh, 0.72, min(0.25, bs), t['base'], 6)
    t['mauve'] = readable(ah, 0.70, as_, t['base'], 6)

    # semantic colours: take the picture's own colour near that hue, else synthesise
    targets = dict(red=0.97, peach=0.06, yellow=0.12, green=0.30, teal=0.47,
                   sapphire=0.54, blue=0.60, pink=0.90)
    used_accent = vivid and True
    for slot, th in targets.items():
        near = [c for c in cols if c['s'] > 0.25 and hue_dist(c['h'], th) < 0.045]
        if near:
            c = max(near, key=lambda c: c['w'] * c['s'])
            h, s = c['h'], max(0.5, min(0.9, c['s']))
        else:
            h, s = th, style_s
        t[slot] = readable(h, 0.70, s, t['base'], 5.5)

    t['ansi'] = ansi_from(t)

    # pick an animation + shape from the mood of the picture
    if avg_s > 0.45:
        anim, radius, gaps = 'bouncy', 12, 10      # vivid, colourful
    elif avg_l > 0.55:
        anim, radius, gaps = 'zoom', 14, 12        # bright / airy
    elif avg_s < 0.18:
        anim, radius, gaps = 'gentle', 16, 14      # muted / moody
    elif avg_l < 0.25:
        anim, radius, gaps = 'snappy', 8, 8        # dark, high contrast
    else:
        anim, radius, gaps = 'smooth', 12, 10
    t.update(anim=anim, radius=radius, gaps=gaps, border=2)
    return t


# ---------------------------------------------------------------- folder scan
def slug(name):
    return 'img-' + (re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-') or 'image')


def thumb(path, out):
    im = ImageOps.exif_transpose(Image.open(path)).convert('RGB')
    ImageOps.fit(im, (320, 180), Image.LANCZOS).save(out)


def scan():
    """return {theme-name: theme-dict} for every image in IMG_DIR (cached)"""
    os.makedirs(IMG_DIR, exist_ok=True)
    os.makedirs(CACHE, exist_ok=True)
    themes = {}
    for fn in sorted(os.listdir(IMG_DIR)):
        if not fn.lower().endswith(EXTS):
            continue
        path = os.path.join(IMG_DIR, fn)
        name = slug(os.path.splitext(fn)[0])
        st = os.stat(path)
        key = hashlib.sha1(f'{VERSION}:{path}:{st.st_size}:{st.st_mtime}'.encode()).hexdigest()
        cfile = os.path.join(CACHE, name + '.json')
        tfile = os.path.join(CACHE, name + '.thumb.png')
        t = None
        if os.path.exists(cfile):
            try:
                c = json.load(open(cfile))
                if c.get('_key') == key and os.path.exists(tfile):
                    t = c
            except Exception:
                pass
        if t is None:
            try:
                t = build(path)
                thumb(path, tfile)
            except Exception as e:  # unreadable image: skip it
                print(f'imagetheme: skipping {fn}: {e}', file=sys.stderr)
                continue
            t['_key'] = key
            json.dump(t, open(cfile, 'w'), indent=1)
        t = dict(t)
        t.pop('_key', None)
        t.update(title='󰋩 ' + os.path.splitext(fn)[0].replace('_', ' ').replace('-', ' ').title(),
                 image=path, thumb=tfile)
        themes[name] = t
    return themes


if __name__ == '__main__':
    for p in sys.argv[1:]:
        t = build(p)
        print(json.dumps({k: v for k, v in t.items() if k != 'ansi'}, indent=1))
