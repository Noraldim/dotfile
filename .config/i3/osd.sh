#!/usr/bin/env bash
# Volume / brightness / mic keys with a dunst progress-bar popup
# usage: osd.sh vol-up|vol-down|vol-mute|mic-mute|bri-up|bri-down
osd() { notify-send -a OSD -t 1200 -h string:x-dunst-stack-tag:osd -h int:value:"$2" "$1" "$3"; }
vol() { pactl get-sink-volume @DEFAULT_SINK@ | grep -Po '[0-9]+(?=%)' | head -1; }
muted() { pactl get-sink-mute @DEFAULT_SINK@ | grep -q yes; }
bl=/sys/class/backlight/$(ls /sys/class/backlight | head -1)

case "$1" in
  vol-up)   pactl set-sink-mute @DEFAULT_SINK@ 0; [ "$(vol)" -lt 150 ] && pactl set-sink-volume @DEFAULT_SINK@ +5% ;;
  vol-down) pactl set-sink-volume @DEFAULT_SINK@ -5% ;;
  vol-mute) pactl set-sink-mute @DEFAULT_SINK@ toggle ;;
  mic-mute) pactl set-source-mute @DEFAULT_SOURCE@ toggle
            if pactl get-source-mute @DEFAULT_SOURCE@ | grep -q yes; then osd "󰍭  Microphone muted" 0; else osd "󰍬  Microphone on" 100; fi; exit ;;
  bri-up)   brightnessctl -q set 5%+ ;;
  bri-down) brightnessctl -q -n 1 set 5%- ;;
  bri-show) ;;
esac

case "$1" in
  vol-*) v=$(vol)
         if muted; then osd "󰝟  Muted" 0; else
           icon=󰕿; [ "$v" -gt 33 ] && icon=󰖀; [ "$v" -gt 66 ] && icon=󰕾
           osd "$icon  Volume  $v%" "$v"; fi ;;
  bri-*) b=$(( $(cat $bl/brightness) * 100 / $(cat $bl/max_brightness) ))
         osd "󰃠  Brightness  $b%" "$b" ;;
esac
