#!/usr/bin/env bash
# Rofi theme picker with wallpaper previews
dir=~/.config/themes
cur=$($dir/switch.py --current)
rows=(); names=(); sel=0; i=0
while IFS='|' read -r name title anim thumb; do
  mark=""; [ "$name" = "$cur" ] && { mark="  ●"; sel=$i; }
  rows+=("<b>$title</b>$mark
<span size='small' alpha='70%'>$anim</span>\0icon\x1f$thumb")
  names+=("$name"); i=$((i+1))
done < <($dir/switch.py --menu-rows)

# entries are two lines each, so separate them with "|" instead of newlines
idx=$(for r in "${rows[@]}"; do echo -en "$r|"; done | \
  rofi -dmenu -sep '|' -eh 2 -i -markup-rows -format i -selected-row "$sel" -p "󰏘  Theme" -mesg "Add pictures to ~/Wall/themes to create new themes" \
       -theme ~/.config/rofi/themes/theme-picker.rasi)
[ -n "$idx" ] && exec $dir/switch.py "${names[$idx]}"
