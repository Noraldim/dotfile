#!/usr/bin/env bash
# Brightness presets menu
cur=$(brightnessctl -m | cut -d, -f4)
choice=$(printf "󰃞  10%%\n󰃟  25%%\n󰃟  50%%\n󰃠  75%%\n󰃠  100%%\n" | rofi -dmenu -i -p "󰃠 " -mesg "Current: $cur" -theme ~/.config/rofi/themes/menu.rasi -theme-str 'window{width:300px;}')
[ -z "$choice" ] && exit
brightnessctl -q set "$(echo "$choice" | grep -o '[0-9]*%')"
~/.config/i3/osd.sh bri-show
