#!/usr/bin/env bash
# Power menu: lock / suspend / logout / reboot / shutdown
up=$(uptime -p | sed 's/up //')
opts="\n󰤄\n󰍃\n󰜉\n⏻"
chosen=$(echo -e "$opts" | rofi -dmenu -i -p "  up $up" -theme ~/.config/rofi/themes/power.rasi -selected-row 0)

confirm() {
  [ "$(echo -e "Yes\nNo" | rofi -dmenu -p "$1?" -theme ~/.config/rofi/themes/menu.rasi -theme-str 'window{width:300px;} listview{lines:2;}')" = "Yes" ]
}
case "$chosen" in
  "")  ~/.config/i3/lock.sh ;;
  "󰤄")  ~/.config/i3/lock.sh & sleep 1; systemctl suspend ;;
  "󰍃")  confirm "Log out" && i3-msg exit ;;
  "󰜉")  confirm "Reboot" && systemctl reboot ;;
  "⏻")  confirm "Shut down" && systemctl poweroff ;;
esac
