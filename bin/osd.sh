#!/bin/bash
# Teclas de volume, microfone e brilho: muda o valor e mostra o indicador.
# O valor muda sempre, mesmo que o SwayOSD não esteja a correr.
# Uso: osd.sh vol+ | vol- | mudo | mic | brilho+ | brilho-

mostra() { # ícone fração texto
  pgrep -x swayosd-server >/dev/null || return 0
  if [ -z "$2" ]; then
    swayosd-client --custom-icon "$1" --custom-message "$3" &>/dev/null; return
  fi
  swayosd-client --custom-icon "$1" --custom-progress "$2" --custom-progress-text "$3" &>/dev/null
}

volume() { # sink|source → "0.65" e, se estiver sem som, "mudo"
  LC_ALL=C wpctl get-volume "$1" | awk '{print $2, ($3 ? "mudo" : "")}'
}

case $1 in
  vol+) wpctl set-volume -l 1.0 @DEFAULT_AUDIO_SINK@ 5%+ ;;
  vol-) wpctl set-volume @DEFAULT_AUDIO_SINK@ 5%- ;;
  mudo) wpctl set-mute @DEFAULT_AUDIO_SINK@ toggle ;;
  mic) wpctl set-mute @DEFAULT_AUDIO_SOURCE@ toggle ;;
  brilho+) brightnessctl -q set 5%+ ;;
  brilho-) brightnessctl -q --min-value=1 set 5%- ;;
  *) echo "Uso: osd.sh vol+|vol-|mudo|mic|brilho+|brilho-" >&2; exit 2 ;;
esac

case $1 in
  vol+ | vol- | mudo)
    read -r v m < <(volume @DEFAULT_AUDIO_SINK@)
    p=$(LC_ALL=C awk -v v="$v" 'BEGIN{printf "%.0f", v*100}')
    if [ -n "$m" ]; then i=audio-volume-muted-symbolic
    elif [ "$p" -ge 67 ]; then i=audio-volume-high-symbolic
    elif [ "$p" -ge 34 ]; then i=audio-volume-medium-symbolic
    else i=audio-volume-low-symbolic; fi
    mostra "$i" "$v" "$([ -n "$m" ] && echo Mute || echo "$p%")" ;;
  mic)
    read -r v m < <(volume @DEFAULT_AUDIO_SOURCE@)
    if [ -n "$m" ]; then mostra microphone-sensitivity-muted-symbolic "" "Microfone desligado"
    else mostra audio-input-microphone-symbolic "" "Microfone ligado"; fi ;;
  brilho*)
    p=$(brightnessctl -m | cut -d, -f4 | tr -d %)
    mostra display-brightness-symbolic "$(LC_ALL=C awk -v p="$p" 'BEGIN{print p/100}')" "$p%" ;;
esac
