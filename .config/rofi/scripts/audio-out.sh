#!/usr/bin/env bash
# Pick the default audio output (speakers / headphones / HDMI ...)
default=$(pactl get-default-sink)
mapfile -t names < <(pactl list sinks | awk -F': ' '/^\s*Name:/{print $2}')
mapfile -t descs < <(pactl list sinks | awk -F': ' '/^\s*Description:/{print $2}')
menu=""; sel=0
for i in "${!names[@]}"; do
  mark="  "; [ "${names[$i]}" = "$default" ] && { mark="󰄬 "; sel=$i; }
  menu+="$mark ${descs[$i]}\n"
done
idx=$(echo -ne "$menu" | rofi -dmenu -i -format i -p "󰓃 " -selected-row "$sel" -theme ~/.config/rofi/themes/menu.rasi)
[ -z "$idx" ] && exit
sink=${names[$idx]}
pactl set-default-sink "$sink"
# move currently playing streams too
for s in $(pactl list short sink-inputs | cut -f1); do pactl move-sink-input "$s" "$sink"; done
notify-send -a "Audio" -i audio-speakers "Output" "${descs[$idx]}"
