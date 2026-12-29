#!/bin/bash
# Avisa aos 15% e de 5 em 5 minutos a partir dos 5%.
# "critical" = a notificação fica no ecrã até a fechares ou ligares o carregador.
B=/sys/class/power_supply/BAT0
warned=0 next=0 id=""

alert() { id=$(notify-send -p ${id:+-r "$id"} -a Bateria -u critical "$1" "$2"); }

while true; do
    read -r BAT < $B/capacity
    read -r STATUS < $B/status

    if [ "$STATUS" != "Discharging" ]; then
        if [ -n "$id" ]; then
            notify-send -r "$id" -a Bateria -t 3000 "Carregador ligado" "Bateria a ${BAT}%."
        fi
        warned=0 next=0 id=""
    elif [ "$BAT" -le 5 ]; then
        if [ "$SECONDS" -ge "$next" ]; then
            alert "⚠️ Bateria muito fraca" "Só ${BAT}%! Liga já o carregador!"
            next=$((SECONDS + 300))
        fi
    elif [ "$BAT" -le 15 ] && [ "$warned" = 0 ]; then
        alert "⚠️ Bateria fraca" "Bateria a ${BAT}%. Liga o carregador."
        warned=1
    fi

    sleep 10
done
