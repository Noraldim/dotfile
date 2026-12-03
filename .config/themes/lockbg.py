#!/usr/bin/env python3
"""
Render the lock-screen background for the current theme.

  lockbg.py              -> prints path of the cached background (renders it if missing)
  lockbg.py --overlay    -> also draws clock/date/greeting into it (for plain i3lock,
                            which can't draw text itself); prints that path

The theme wallpaper is fitted to every monitor, blurred, darkened and vignetted.
Cached in ~/.cache/lock/ per theme + monitor layout, so locking is instant.
"""
import hashlib, os, re, subprocess, sys, time
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

HOME = os.path.expanduser('~')
ENV = f'{HOME}/.config/themes/current.env'
CACHE = f'{HOME}/.cache/lock'
FONT_DIR = f'{HOME}/.local/share/fonts'


def env():
    d = {}
    for line in open(ENV):
        m = re.match(r'(\w+)=(.*)', line.strip())
        if m:
            d[m[1]] = m[2].strip('"')
    return d


def monitors():
    out = subprocess.run(['xrandr', '--listactivemonitors'], capture_output=True, text=True).stdout
    mons = []
    for m in re.finditer(r'(\d+)/\d+x(\d+)/\d+\+(\d+)\+(\d+)', out):
        w, h, x, y = map(int, m.groups())
        mons.append((x, y, w, h))
    return mons or [(0, 0, 1920, 1080)]


def rgb(hexc):
    h = hexc.lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def font(size, bold=False):
    for name in (['JetBrainsMonoNerdFont-ExtraBold.ttf', 'JetBrainsMonoNerdFont-Bold.ttf'] if bold else []) + \
                ['JetBrainsMonoNerdFont-Regular.ttf']:
        p = os.path.join(FONT_DIR, name)
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def render_bg(e, mons):
    W = max(x + w for x, y, w, h in mons)
    H = max(y + h for x, y, w, h in mons)
    src = ImageOps.exif_transpose(Image.open(e['WALLPAPER'])).convert('RGB')
    canvas = Image.new('RGB', (W, H), rgb(e['C_CRUST']))
    tint = Image.new('RGB', (1, 1), rgb(e['C_CRUST']))
    for x, y, w, h in mons:
        im = ImageOps.fit(src, (w, h), Image.LANCZOS)
        # cheap strong blur: shrink, blur, grow
        small = im.resize((w // 4, h // 4), Image.BILINEAR).filter(ImageFilter.GaussianBlur(5))
        im = small.resize((w, h), Image.BICUBIC)
        # darken towards the theme's darkest colour
        # (bright pictures get darkened more so the clock stays readable)
        from PIL import ImageStat
        bright = sum(ImageStat.Stat(im.convert('L')).mean) / 255
        im = Image.blend(im, tint.resize((w, h)), min(0.7, 0.45 + max(0, bright - 0.35) * 0.8))
        # vignette
        mask = Image.new('L', (w, h), 0)
        ImageDraw.Draw(mask).ellipse([-w * 0.15, -h * 0.25, w * 1.15, h * 1.25], fill=255)
        mask = mask.filter(ImageFilter.GaussianBlur(min(w, h) // 6))
        im = Image.composite(im, Image.blend(im, tint.resize((w, h)), 0.6), mask)
        canvas.paste(im, (x, y))
    return canvas


def overlay(img, e, mons):
    """clock / date / greeting / ring drawn into the image (plain i3lock fallback)"""
    d = ImageDraw.Draw(img)
    text, acc, sub = rgb(e['C_TEXT']), rgb(e['C_MAUVE']), rgb(e['C_SUBTEXT'])
    hour = time.localtime().tm_hour
    greet = 'Good morning' if hour < 12 else 'Good afternoon' if hour < 18 else 'Good evening'
    user = os.environ.get('USER', '')
    for x, y, w, h in mons:
        cx, cy = x + w // 2, y + h // 2
        # plain i3lock draws its typing ring at the exact screen centre: put ours there too
        d.text((cx, cy - 215), time.strftime('%H:%M'), font=font(110, True), fill=text, anchor='mm')
        d.text((cx, cy - 135), time.strftime('%A, %d %B'), font=font(26), fill=acc, anchor='mm')
        r = 90
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=acc, width=7)
        d.text((cx, cy), '\uf023', font=font(44), fill=acc, anchor='mm')
        d.text((cx, cy + 150), f'{greet}, {user}', font=font(22), fill=sub, anchor='mm')
        d.text((cx, cy + 185), 'type your password to unlock', font=font(16), fill=sub, anchor='mm')
    return img


def main():
    e = env()
    mons = monitors()
    os.makedirs(CACHE, exist_ok=True)
    st = os.stat(e['WALLPAPER'])
    key = hashlib.sha1(f"3:{e['THEME']}:{e['WALLPAPER']}:{st.st_mtime}:{mons}".encode()).hexdigest()[:12]
    path = f"{CACHE}/{e['THEME']}-{key}.png"
    if not os.path.exists(path):
        for old in os.listdir(CACHE):            # keep the cache small: one file per theme
            if old.startswith(e['THEME'] + '-'):
                os.remove(os.path.join(CACHE, old))
        render_bg(e, mons).save(path, compress_level=1)
    if '--overlay' in sys.argv:
        out = f'/tmp/lock-overlay-{os.getuid()}.png'
        overlay(Image.open(path).convert('RGB'), e, mons).save(out, compress_level=1)
        path = out
    print(path)


if __name__ == '__main__':
    main()
