#!/bin/bash
# Poupança de bateria quando o PC está parado (chamado pelo hypridle).
#   parado.sh ecra       apaga o ecrã
#   parado.sh suspender  suspende, se também não houver som a tocar
#   parado.sh voltei     cancela o que estiver à espera e acende o ecrã
# Só atua a bateria. Com o carregador ligado fica à espera e atua se o tirares.

psu=${PSU:-/sys/class/power_supply}
dir=${XDG_RUNTIME_DIR:-/tmp}

carregador() { grep -qx 1 "$psu"/*/online 2>/dev/null; }
som() { LC_ALL=C pactl list short sinks 2>/dev/null | grep -q 'RUNNING$'; }
ecra() { hyprctl dispatch "hl.dsp.dpms({action = \"$1\"})" >/dev/null; }

case $1 in
  ecra)
    echo $$ > "$dir/parado-ecra.pid"
    while carregador; do sleep "${PASSO:-30}"; done
    ecra off ;;
  suspender)
    echo $$ > "$dir/parado-suspender.pid"
    while carregador || som; do sleep "${PASSO:-30}"; done
    systemctl suspend ;;
  voltei)
    for f in "$dir"/parado-{ecra,suspender}.pid; do
      [ -e "$f" ] || continue
      pid=$(<"$f"); rm -f "$f"
      grep -qa parado.sh "/proc/$pid/cmdline" 2>/dev/null && kill "$pid"
    done
    ecra on ;;
  *) echo "Uso: parado.sh ecra|suspender|voltei" >&2; exit 2 ;;
esac
