#!/usr/bin/env python3
"""
Theme switcher for the i3 rice.

  switch.py <theme>      apply a theme (colours, wallpaper, animations, gaps, corners)
  switch.py --list       list theme names
  switch.py --current    print the active theme
  switch.py --next       cycle to the next theme

Every app reads a small generated file, so the main configs never change:
  i3       ~/.config/i3/theme.conf            (included by i3/config)
  polybar  ~/.config/polybar/colors.ini       (included by polybar/config.ini)
  rofi     ~/.config/rofi/themes/colors.rasi  (imported by rofi/config.rasi)
  dunst    ~/.config/dunst/dunstrc.d/50-theme.conf
  kitty    ~/.config/kitty/current-theme.conf
  picom    ~/.config/picom/picom.conf         (fully generated — edit picom.base.conf / this file)
  lock     ~/.config/themes/current.env
"""
import json, os, subprocess, sys, time

HOME = os.path.expanduser('~')
CFG = os.path.join(HOME, '.config')
HERE = os.path.join(CFG, 'themes')


def load():
    data = json.load(open(os.path.join(HERE, 'themes.json')))
    themes = {k: v for k, v in data.items() if not k.startswith(('_', 'img-')) and 'crust' in v}
    # themes built from the pictures in ~/Wall/themes/
    sys.path.insert(0, HERE)
    import imagetheme
    themes.update(imagetheme.scan())
    # partial entries in themes.json (no colours) override fields of image themes,
    # e.g.  "img-one": { "anim": "zoom", "radius": 6 }
    for k, v in data.items():
        if k.startswith('img-') and k in themes:
            themes[k] = {**themes[k], **v}
            if 'ansi' not in v and any(c in v for c in SLOTS):   # colours tuned -> redo terminal colours
                themes[k]['ansi'] = imagetheme.ansi_from(themes[k])
    return themes


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + '.tmp'
    with open(tmp, 'w') as f:
        f.write(text)
    os.replace(tmp, path)


def alpha(hexcol, a):
    """#rrggbb -> #aarrggbb for polybar"""
    return '#' + a + hexcol.lstrip('#')


SLOTS = ['crust', 'mantle', 'base', 'surface0', 'surface1', 'overlay0', 'text', 'subtext',
         'mauve', 'pink', 'blue', 'sapphire', 'teal', 'green', 'yellow', 'peach', 'red']

# ------------------------------------------------------------------ picom animations
FADE_IN = '''opacity = {{ curve = "cubic-bezier(0.25,0.1,0.25,1)"; duration = {d}; start = 0; end = "window-raw-opacity"; }};
      blur-opacity = "opacity"; shadow-opacity = "opacity";'''
FADE_OUT = '''opacity = {{ curve = "cubic-bezier(0.25,0.1,0.25,1)"; duration = {d}; start = "window-raw-opacity-before"; end = 0; }};
      blur-opacity = "opacity"; shadow-opacity = "opacity";'''
ZOOM = '''scale-x = {{ curve = "{curve}"; duration = {d}; start = {s0}; end = {s1}; }};
      scale-y = "scale-x";
      offset-x = "(1 - scale-x) / 2 * window-width";
      offset-y = "(1 - scale-y) / 2 * window-height";
      shadow-scale-x = "scale-x"; shadow-scale-y = "scale-y";
      shadow-offset-x = "offset-x"; shadow-offset-y = "offset-y";'''
BOUNCE = 'cubic-bezier(0.34,1.56,0.64,1)'
EASE = 'cubic-bezier(0.22,1,0.36,1)'


def a_preset(triggers, preset, **kw):
    extra = ' '.join(f'{k} = {json.dumps(v) if isinstance(v, str) else v};' for k, v in kw.items())
    return f'    {{ triggers = {json.dumps(triggers)}; preset = "{preset}"; {extra} }}'


def a_script(triggers, *parts):
    return '    {\n      triggers = %s;\n      %s\n    }' % (json.dumps(triggers), '\n      '.join(parts))


ANIMS = {
    # name: (global list, rofi, dunst, scratchpad) — description shown in the menu
    'smooth': ('zoom-in windows, sliding workspaces', lambda: [
        a_preset(['open'], 'appear', scale=0.85, duration=0.22),
        a_preset(['close'], 'disappear', scale=0.85, duration=0.16),
        a_preset(['show'], 'slide-in', direction='down', duration=0.22),
        a_preset(['hide'], 'slide-out', direction='up', duration=0.18),
        a_preset(['geometry'], 'geometry-change', duration=0.22)]),
    'snappy': ('fast fly-ins, sideways workspace swipe', lambda: [
        a_preset(['open'], 'fly-in', direction='down', duration=0.14),
        a_preset(['close'], 'fly-out', direction='down', duration=0.11),
        a_preset(['show'], 'slide-in', direction='left', duration=0.15),
        a_preset(['hide'], 'slide-out', direction='right', duration=0.12),
        a_preset(['geometry'], 'geometry-change', duration=0.12)]),
    'gentle': ('slow dreamy cross-fades', lambda: [
        a_script(['open', 'show'], FADE_IN.format(d=0.38),
                 ZOOM.format(curve=EASE, d=0.38, s0=0.97, s1=1)),
        a_script(['close', 'hide'], FADE_OUT.format(d=0.28)),
        a_preset(['geometry'], 'geometry-change', duration=0.35)]),
    'bouncy': ('springy pop-in with overshoot', lambda: [
        a_script(['open'], FADE_IN.format(d=0.15), ZOOM.format(curve=BOUNCE, d=0.42, s0=0.55, s1=1)),
        a_preset(['close'], 'disappear', scale=0.7, duration=0.15),
        a_script(['show'], FADE_IN.format(d=0.18), ZOOM.format(curve=BOUNCE, d=0.35, s0=0.9, s1=1)),
        a_script(['hide'], FADE_OUT.format(d=0.12)),
        a_preset(['geometry'], 'geometry-change', duration=0.28)]),
    'zoom': ('depth zoom between workspaces', lambda: [
        a_preset(['open'], 'appear', scale=0.5, duration=0.25),
        a_preset(['close'], 'disappear', scale=0.5, duration=0.18),
        a_script(['show'], FADE_IN.format(d=0.22), ZOOM.format(curve=EASE, d=0.3, s0=1.08, s1=1)),
        a_script(['hide'], FADE_OUT.format(d=0.18), ZOOM.format(curve=EASE, d=0.18, s0=1, s1=0.92)),
        a_preset(['geometry'], 'geometry-change', duration=0.22)]),
}


def picom_conf(t):
    anims = ',\n'.join(ANIMS[t['anim']][1]())
    r = t['radius']
    # 3D lock screen; left out if the shader is missing so picom can always start
    shader = 'shader = "lock3d.glsl";' if os.path.exists(f'{CFG}/picom/lock3d.glsl') else ''
    return f'''# GENERATED by ~/.config/themes/switch.py ({t["title"]}) — edits here are overwritten
backend = "glx";
vsync = true;
# must stay false: with true, picom replays old frames of the animated lock screen
use-damage = false;
detect-rounded-corners = true;
detect-client-opacity = true;
detect-transient = true;
detect-client-leader = true;
unredir-if-possible = false;

shadow = true;
shadow-radius = 18;
shadow-opacity = 0.45;
shadow-offset-x = -14;
shadow-offset-y = -10;
shadow-color = "{t["crust"]}";

fading = true;
fade-in-step = 0.07;
fade-out-step = 0.07;
fade-delta = 6;

corner-radius = {r};

blur-method = "dual_kawase";
blur-strength = 6;
blur-background = true;

animations = (
{anims}
);

rules = (
  {{ match = "window_type = 'normal' && !focused"; opacity = 0.94; }},
  {{
    match = "class_g = 'Polybar' || window_type = 'dock'";
    shadow = false; blur-background = false; corner-radius = 0;
    animations = ();
  }},
  {{
    match = "window_type = 'tooltip' || window_type = 'popup_menu' || window_type = 'dropdown_menu' || window_type = 'menu' || window_type = 'combo'";
    shadow = false; corner-radius = {min(r, 8)}; opacity = 0.97;
    animations = (
      {{ triggers = [ "open", "show" ]; preset = "appear"; scale = 0.95; duration = 0.1; }},
      {{ triggers = [ "close", "hide" ]; preset = "disappear"; scale = 0.95; duration = 0.08; }}
    );
  }},
  {{
    match = "class_g = 'Rofi'";
    corner-radius = {r + 2};
    animations = (
      {{ triggers = [ "open", "show" ]; preset = "appear"; scale = 0.9; duration = 0.15; }},
      {{ triggers = [ "close", "hide" ]; preset = "disappear"; scale = 0.9; duration = 0.1; }}
    );
  }},
  {{
    match = "class_g = 'Dunst'";
    corner-radius = {r};
    animations = (
      {{ triggers = [ "open", "show" ]; preset = "fly-in"; direction = "right"; duration = 0.25; }},
      {{ triggers = [ "close", "hide" ]; preset = "fly-out"; direction = "right"; duration = 0.2; }}
    );
  }},
  {{
    match = "class_i = 'scratchpad'";
    animations = (
      {{ triggers = [ "open", "show" ]; preset = "slide-in"; direction = "down"; duration = 0.25; }},
      {{ triggers = [ "close", "hide" ]; preset = "slide-out"; direction = "up"; duration = 0.2; }}
    );
  }},
  {{ match = "class_g = 'flameshot' || _GTK_FRAME_EXTENTS@"; blur-background = false; corner-radius = 0; shadow = false; }},
  # lock screen: always fully opaque, no fade/animation (nothing behind it may show through)
  {{
    match = "class_g = 'i3lock' || class_i = 'i3lock' || name = 'i3lock'";
    opacity = 1; fade = false; blur-background = false; corner-radius = 0; shadow = false;
    {shader}
    animations = ();
  }},
  {{ match = "fullscreen"; corner-radius = 0; }}
);
'''


# ------------------------------------------------------------------ other apps
def i3_conf(t):
    v = '\n'.join(f'set ${k:<9} {t[k]}' for k in SLOTS)
    return f'''# GENERATED by ~/.config/themes/switch.py ({t["title"]})
{v}

default_border pixel {t["border"]}
default_floating_border pixel {t["border"]}
gaps inner {t["gaps"]}
gaps outer {max(2, t["gaps"] // 3)}

# class                 border     bground    text       indicator  child_border
client.focused          $mauve     $base      $text      $pink      $mauve
client.focused_inactive $surface1  $base      $text      $surface1  $surface1
client.unfocused        $surface0  $base      $overlay0  $surface0  $surface0
client.urgent           $red       $base      $red       $red       $red
client.placeholder      $overlay0  $base      $text      $overlay0  $overlay0
client.background       $base
'''


def polybar_colors(t):
    v = '\n'.join(f'{k:<8} = {t[k]}' for k in SLOTS)
    return f'''; GENERATED by ~/.config/themes/switch.py ({t["title"]})
[colors]
{v}
pill     = {t["mantle"]}
none     = #00000000
'''


def rofi_colors(t):
    v = '\n'.join(f'    {k + ":":<10} {t[k]}ff;' for k in SLOTS)
    return f'''/* GENERATED by ~/.config/themes/switch.py ({t["title"]}) */
* {{
{v}
    radius:   {t["radius"] + 4}px;
    radius-s: {max(2, t["radius"] - 2)}px;
    background-color: transparent;
    text-color:       @text;
    font:             "JetBrainsMono Nerd Font 11";
}}
'''


def dunst_conf(t):
    return f'''# GENERATED by ~/.config/themes/switch.py ({t["title"]})
[global]
    frame_color = "{t["mauve"]}"
    highlight = "{t["mauve"]}"
    corner_radius = {t["radius"] + 2}
    progress_bar_corner_radius = {min(5, t["radius"])}
    icon_corner_radius = {min(8, t["radius"])}

[urgency_low]
    background = "{t["base"]}"
    foreground = "{t["text"]}"
    frame_color = "{t["surface1"]}"

[urgency_normal]
    background = "{t["base"]}"
    foreground = "{t["text"]}"
    frame_color = "{t["mauve"]}"

[urgency_critical]
    background = "{t["base"]}"
    foreground = "{t["text"]}"
    frame_color = "{t["red"]}"
    highlight = "{t["red"]}"

[osd]
    appname = OSD
    frame_color = "{t["blue"]}"
    highlight = "{t["blue"]}"

[calendar]
    appname = Calendar
    frame_color = "{t["pink"]}"
'''


def kitty_conf(t):
    a = t['ansi']
    cols = '\n'.join(f'color{i:<2} {c}' for i, c in enumerate(a))
    return f'''# GENERATED by ~/.config/themes/switch.py ({t["title"]})
foreground              {t["text"]}
background              {t["base"]}
selection_foreground    {t["base"]}
selection_background    {t["mauve"]}
cursor                  {t["mauve"]}
cursor_text_color       {t["base"]}
url_color               {t["blue"]}
active_border_color     {t["mauve"]}
inactive_border_color   {t["surface1"]}
active_tab_foreground   {t["crust"]}
active_tab_background   {t["mauve"]}
inactive_tab_foreground {t["subtext"]}
inactive_tab_background {t["mantle"]}
tab_bar_background      {t["crust"]}
mark1_foreground        {t["base"]}
mark1_background        {t["mauve"]}
{cols}
'''


def env_file(name, t):
    wall = os.path.expanduser(t['image']) if t.get('image') else f'{HERE}/walls/{name}.png'
    lines = [f'THEME={name}', f'THEME_TITLE="{t["title"]}"', f'WALLPAPER="{wall}"']
    lines += [f'C_{k.upper()}={t[k].lstrip("#")}' for k in SLOTS]
    return '# GENERATED by ~/.config/themes/switch.py\n' + '\n'.join(lines) + '\n'


# ------------------------------------------------------------------ apply
def sh(cmd):
    subprocess.Popen(cmd, shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     start_new_session=True)


def apply(name, themes, quiet=False):
    t = themes[name]
    # "image": "~/Pictures/x.jpg" in themes.json uses your own wallpaper instead of the generated one
    wall = os.path.expanduser(t['image']) if t.get('image') else os.path.join(HERE, 'walls', f'{name}.png')
    if not t.get('image') and not os.path.exists(wall):
        subprocess.run([sys.executable, os.path.join(HERE, 'wallgen.py'), name], check=True,
                       stdout=subprocess.DEVNULL)

    write(f'{CFG}/i3/theme.conf', i3_conf(t))
    write(f'{CFG}/polybar/colors.ini', polybar_colors(t))
    write(f'{CFG}/rofi/themes/colors.rasi', rofi_colors(t))
    write(f'{CFG}/dunst/dunstrc.d/50-theme.conf', dunst_conf(t))
    write(f'{CFG}/kitty/current-theme.conf', kitty_conf(t))
    write(f'{HERE}/current.env', env_file(name, t))
    subprocess.run([sys.executable, f'{HERE}/lock3d.py'], stdout=subprocess.DEVNULL)   # 3D lock shader in this theme's colours
    write(f'{CFG}/picom/picom.conf', picom_conf(t))
    write(f'{HERE}/current', name + '\n')

    # live reload everything
    subprocess.run(['feh', '--no-fehbg', '--bg-fill', wall])
    subprocess.run(['i3-msg', '-q', 'reload'])
    subprocess.run('~/.config/polybar/launch.sh', shell=True)
    sh('pkill -USR1 -x kitty')               # kitty re-reads its config on SIGUSR1
    subprocess.run('pkill -x dunst; while pgrep -x dunst >/dev/null; do sleep 0.1; done', shell=True)
    sh('dunst')
    # restart the compositor last, once the bars and dunst have settled
    time.sleep(1.0)
    subprocess.run('pkill -x picom; while pgrep -x picom >/dev/null; do sleep 0.1; done', shell=True)
    sh('/usr/bin/picom --config ~/.config/picom/picom.conf -b')
    sh(f'{sys.executable} {HERE}/lockbg.py')   # pre-render the lock screen background
    if not quiet:
        time.sleep(0.6)
        sh(f'notify-send -a Theme -i preferences-desktop-theme "{t["title"]}" '
           f'"Animations: {t["anim"]} — {ANIMS[t["anim"]][0]}"')


def main():
    themes = load()
    args = sys.argv[1:]
    cur = open(f'{HERE}/current').read().strip() if os.path.exists(f'{HERE}/current') else None
    if not args or args[0] in ('-h', '--help'):
        print(__doc__)
    elif args[0] == '--list':
        print('\n'.join(themes))
    elif args[0] == '--current':
        print(cur or '')
    elif args[0] == '--menu-rows':   # for the rofi picker: name|title|anim description
        for n, t in themes.items():
            th = t.get('thumb') or os.path.join(HERE, 'walls', f'{n}.thumb.png')
            print(f'{n}|{t["title"]}|{t["anim"]}: {ANIMS[t["anim"]][0]}|{th}')
    elif args[0] == '--next':
        names = list(themes)
        apply(names[(names.index(cur) + 1) % len(names)] if cur in names else names[0], themes)
    elif args[0] in themes:
        apply(args[0], themes, quiet='--quiet' in args)
    else:
        sys.exit(f'unknown theme {args[0]!r}; try --list')


if __name__ == '__main__':
    main()
