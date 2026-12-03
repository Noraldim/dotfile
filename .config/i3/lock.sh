#!/usr/bin/env bash
# Themed lock screen.
#  * background = current theme's wallpaper, blurred + darkened (cached, instant)
#  * with i3lock-color (~/.local/bin/i3lock-color): live clock, date, greeting,
#    a ring in the theme's colours that reacts to typing / wrong password
#  * without it: plain i3lock with clock + greeting drawn into the picture
#
#  LOCK_BG=screenshot ~/.config/i3/lock.sh   -> blur the current screen instead

. ~/.config/themes/current.env
lockbg=~/.config/themes/lockbg.py

LOCK=""
for c in "$HOME/.local/bin/i3lock-color" i3lock-color; do
  command -v "$c" >/dev/null 2>&1 && { LOCK=$c; break; }
done

if [ "$LOCK_BG" = screenshot ]; then
  img=/tmp/lock-$UID.png
  res=$(xdpyinfo | awk '/dimensions/{print $2}')
  ffmpeg -loglevel quiet -y -f x11grab -video_size "$res" -i "$DISPLAY" -frames:v 1 \
    -vf "scale=iw/6:-1,gblur=sigma=4,scale=iw*6:-1,eq=brightness=-0.15" "$img"
elif [ -n "$LOCK" ]; then
  img=$(python3 "$lockbg")
else
  img=$(python3 "$lockbg" --overlay)
fi

# 3D effect: picom draws the lock window through ~/.config/picom/lock3d.glsl.
# If monitors were plugged/unplugged since, rebuild it and restart picom behind the lock screen.
(
  if [ "$(python3 ~/.config/themes/lock3d.py 2>/dev/null)" = changed ]; then
    pkill -x picom
    for _ in $(seq 30); do pgrep -x picom >/dev/null || break; sleep 0.1; done
    /usr/bin/picom --config ~/.config/picom/picom.conf -b
  fi
) >/dev/null 2>&1 &

# With a second monitor connected the 3D scene can't hold 144 fps and stutters, but 60 is perfectly even.
# So run the laptop panel at 60Hz while locked, and put the old rate back on unlock.
panel=""; mode=""; rate=""; hz=""
if [ "$(xrandr --listactivemonitors | grep -c '^ ')" -gt 1 ]; then
  read -r panel mode rate < <(xrandr | awk '
    /^[^ ]/ { out = $1; on = ($1 ~ /^eDP/) }
    on && /\*/ { for (i = 2; i <= NF; i++) { if ($i ~ /\*/) { cur = $i; gsub(/[*+]/, "", cur) } if ($i ~ /^60\.00/) ok = 1 }
                 if (ok && cur + 0 > 61) print out, $1, cur }')
fi
restore() {
  [ -n "$hz" ] && { kill "$hz" 2>/dev/null; wait "$hz" 2>/dev/null; }
  [ -n "$rate" ] && xrandr --output "$panel" --mode "$mode" --rate "$rate"
  rate=""; hz=""
  dunstctl set-paused false
}
trap restore EXIT
trap 'exit 1' INT TERM HUP
if [ -n "$rate" ]; then
  ( sleep 0.6; exec xrandr --output "$panel" --mode "$mode" --rate 60 ) &     # after the lock is up, so locking is never delayed
  hz=$!
fi

# pause media + notifications while locked
playerctl -a pause 2>/dev/null
dunstctl set-paused true

if [ -n "$LOCK" ]; then
  hour=$(date +%H)
  if   [ "$hour" -lt 12 ]; then greet="Good morning"
  elif [ "$hour" -lt 18 ]; then greet="Good afternoon"
  else greet="Good evening"; fi

  F="JetBrainsMono Nerd Font"
  N=00000000
  "$LOCK" -n -i "$img" \
    --force-clock --indicator \
    --radius=110 --ring-width=8 \
    --ind-pos="x+w/2:y+h/2+60" \
    --time-str="%H:%M" --time-pos="x+w/2:y+h/2-165" --time-font="JetBrainsMono NF ExtraBold" --time-size=110 --time-color=${C_TEXT}ff \
    --date-str="%A, %d %B" --date-pos="x+w/2:y+h/2-118" --date-font="$F" --date-size=24 --date-color=${C_MAUVE}ff \
    --greeter-text="$greet, $USER" --greeter-pos="x+w/2:y+h/2+285" --greeter-font="$F" --greeter-size=20 --greeter-color=${C_SUBTEXT}ff \
    --inside-color=$N --insidever-color=$N --insidewrong-color=$N \
    --ring-color=${C_SURFACE1}ff --ringver-color=${C_BLUE}ff --ringwrong-color=${C_RED}ff \
    --line-uses-inside --separator-color=$N \
    --keyhl-color=${C_MAUVE}ff --bshl-color=${C_RED}ff \
    --verif-text="checking…" --wrong-text="󰅙 nope" --noinput-text="󰌌 empty" --lock-text="locking…" --lockfailed-text="lock failed" \
    --verif-font="$F" --wrong-font="$F" --verif-size=20 --wrong-size=20 \
    --verif-pos="x+w/2:y+h/2+325" --wrong-pos="x+w/2:y+h/2+325" --status-pos="x+w/2:y+h/2+325" --modif-pos="x+w/2:y+h/2+355" \
    --verif-color=${C_BLUE}ff --wrong-color=${C_RED}ff \
    --modif-color=${C_SUBTEXT}ff --layout-color=${C_SUBTEXT}ff \
    --pass-media-keys --pass-volume-keys --pass-screen-keys \
    --ignore-empty-password --show-failed-attempts
else
  # plain i3lock: picture already contains clock/date/greeting
  i3lock -n -e -f -i "$img"
fi
