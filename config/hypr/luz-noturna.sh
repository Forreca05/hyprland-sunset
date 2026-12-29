#!/bin/bash
# Liga ou desliga a luz noturna à mão (SUPER+SHIFT+N).
# O que for escolhido vale até à próxima hora marcada no hyprsunset.conf.
# A cor é a primeira "temperature" desse ficheiro.
cor=$(sed -nE 's/^[[:space:]]*temperature[[:space:]]*=[[:space:]]*([0-9]+).*/\1/p' ~/.config/hypr/hyprsunset.conf | head -1)

case $(hyprctl hyprsunset identity get) in
  false) hyprctl hyprsunset identity true >/dev/null
         icone=weather-clear-symbolic texto="Luz noturna desligada" ;;
  true)  hyprctl hyprsunset temperature "${cor:-4500}" >/dev/null
         icone=weather-clear-night-symbolic texto="Luz noturna ligada" ;;
  *)     notify-send -a "Luz noturna" "Luz noturna" "O hyprsunset não está a correr."; exit 1 ;;
esac
pgrep -x swayosd-server >/dev/null && swayosd-client --custom-icon "$icone" --custom-message "$texto" &>/dev/null
