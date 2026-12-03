#!/usr/bin/env bash

# only one launch at a time (theme switch + i3 restart can overlap)
exec 9>"/tmp/polybar-launch-$UID.lock"
flock 9

# Terminate already running bar instances and wait for them to exit
killall -q polybar
while pgrep -u "$UID" -x polybar >/dev/null; do sleep 0.2; done

# Primary monitor gets the full bar (with tray), the others get "secondary"
primary=$(xrandr --query | awk '/ connected primary/ {print $1}')
for m in $(xrandr --query | awk '/ connected/ {print $1}'); do
  bar=secondary
  [ "$m" = "$primary" ] && bar=main
  MONITOR=$m polybar "$bar" >>"/tmp/polybar-$m.log" 2>&1 9>&- & disown
done
