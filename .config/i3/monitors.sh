#!/usr/bin/env bash
# Laptop screen on the left (primary), external monitor(s) to its right.
# Finds the names itself, because they depend on the display driver (eDP / eDP-1, HDMI-1-1 / ...).
#   monitors.sh --dry-run   just print the xrandr command
mapfile -t con < <(xrandr --query | awk '/ connected/{print $1}')
laptop=""; ext=()
for o in "${con[@]}"; do
  case "$o" in eDP*|LVDS*) [ -z "$laptop" ] && laptop=$o ;; *) ext+=("$o") ;; esac
done
[ -z "$laptop" ] && { laptop=${ext[0]}; ext=("${ext[@]:1}"); }
[ -z "$laptop" ] && exit 0

args=(--output "$laptop" --auto --primary); prev=$laptop
for o in "${ext[@]}"; do args+=(--output "$o" --auto --right-of "$prev"); prev=$o; done
# screens that were unplugged
while read -r o; do args+=(--output "$o" --off); done < <(xrandr --query | awk '/ disconnected.*[0-9]+x[0-9]+\+/{print $1}')

if [ "$1" = --dry-run ]; then echo xrandr "${args[@]}"; else exec xrandr "${args[@]}"; fi
