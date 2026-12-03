#!/usr/bin/env bash
# Rofi Wi-Fi menu (nmcli based)
notify() { notify-send -a "Wi-Fi" -i network-wireless "$@"; }
theme=~/.config/rofi/themes/menu.rasi

state=$(nmcli -t -f WIFI g)
if [ "$state" = "disabled" ]; then
  [ "$(echo "󰖩  Turn Wi-Fi on" | rofi -dmenu -p "󰖪 " -theme $theme)" ] && nmcli radio wifi on && notify "Wi-Fi enabled"
  exit
fi

notify-send -a "Wi-Fi" -t 1200 -h string:x-dunst-stack-tag:wifi "Scanning…"
mapfile -t rows < <(nmcli -t -f IN-USE,SIGNAL,SECURITY,SSID device wifi list --rescan auto | awk -F: '$4!="" && !seen[$4]++')
ssids=(); menu="󰖪  Turn Wi-Fi off\n󰑓  Rescan\n"; secure=()
for r in "${rows[@]}"; do
  IFS=: read -r inuse sig sec ssid <<<"$r"
  icon=󰤟; ((sig>25)) && icon=󰤢; ((sig>50)) && icon=󰤥; ((sig>75)) && icon=󰤨
  lock="  "; [ -n "$sec" ] && [ "$sec" != "--" ] && lock=" "
  cur=""; [ "$inuse" = "*" ] && cur="  (connected)"
  ssids+=("$ssid"); secure+=("$lock"); menu+="$icon $lock $ssid$cur\n"
done

current=$(nmcli -t -f active,ssid dev wifi | awk -F: '$1=="yes"{print $2}')
idx=$(echo -ne "$menu" | rofi -dmenu -i -format i -p "󰖩 " -mesg "Connected: ${current:-none}" -theme $theme)
[ -z "$idx" ] && exit
case "$idx" in
  0) nmcli radio wifi off; notify "Wi-Fi disabled"; exit ;;
  1) nmcli device wifi rescan; exec "$0" ;;
esac
ssid=${ssids[$((idx-2))]}
if nmcli -g NAME connection show | grep -Fxq "$ssid"; then
  nmcli connection up id "$ssid" >/dev/null && notify "Connected to $ssid" || notify -u critical "Failed to connect to $ssid"
else
  pass=""
  if [ "${secure[$((idx-2))]}" = " " ]; then
    pass=$(rofi -dmenu -password -p " " -mesg "Password for $ssid" -theme $theme -theme-str 'listview{lines:0;}')
    [ -z "$pass" ] && exit
  fi
  nmcli device wifi connect "$ssid" ${pass:+password "$pass"} >/dev/null \
    && notify "Connected to $ssid" || notify -u critical "Failed to connect to $ssid"
fi
