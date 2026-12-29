#!/bin/bash
# Menu de energia (SUPER+X)
choice=$(printf '%s\n' \
  "󰌾  Bloquear" \
  "󰒲  Suspender" \
  "󰍃  Terminar sessão" \
  "󰜉  Reiniciar" \
  "󰐥  Desligar" |
  wofi --dmenu --cache-file /dev/null --hide-search --width 300 --lines 5)

case "$choice" in
  *"Bloquear") loginctl lock-session ;;
  *"Suspender") loginctl lock-session; sleep 1; systemctl suspend ;;
  *"Terminar sessão") hyprctl dispatch 'hl.dsp.exit()' ;;
  *"Reiniciar") systemctl reboot ;;
  *"Desligar") systemctl poweroff ;;
esac
