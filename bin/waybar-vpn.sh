#!/bin/bash
# Bloco de ligação da waybar: ícone do sinal + nome da rede.
# Com VPN: escudo + nome da VPN.
active=$(nmcli -t -e no -f NAME,TYPE connection show --active)
wifi=$(sed -nE 's/^(.*):802-11-wireless$/\1/p' <<<"$active" | head -1)
wired=$(sed -nE 's/^(.*):802-3-ethernet$/\1/p' <<<"$active" | head -1)
net=${wired:+Cabo}; net=${net:-${wifi:-Sem rede}}

if pgrep -x gpclient &>/dev/null; then
  vpn="Extra VPN"
else
  vpn=$(sed -nE 's/^(.*):vpn$/\1/p' <<<"$active" | head -1)
fi

# Ícone: cabo, sem rede, ou Wi-Fi com 0 a 4 barras
if [ -n "$wired" ]; then icon=$'\U000f0200'
elif [ -z "$wifi" ]; then icon=$'\U000f092d'
else
  sig=$(nmcli -t -f IN-USE,SIGNAL device wifi list --rescan no | sed -n 's/^\*://p' | head -1)
  bars=($'\U000f092f' $'\U000f091f' $'\U000f0922' $'\U000f0925' $'\U000f0928')
  lvl=$(( (${sig:-60} + 15) / 25 )); icon=${bars[$(( lvl > 4 ? 4 : lvl ))]}
fi

jq -nc --arg n "$net" --arg v "$vpn" --arg i "$icon" '
  # Só o início do nome (NOS-C1B6-5 → NOS); o nome completo fica na dica
  def short: ([splits("[-_ ]+")][0]) as $p
    | (if ($p | length) >= 3 then $p else . end)
    | if length > 8 then .[0:7] + "…" else . end;
  if $v != "" then
    {text: ("󰕥 " + ($v | sub(" VPN$"; "") | short | @html)), class: "connected",
     tooltip: ("Rede: \($n | @html)\nVPN: \($v | @html)\nClica para ver redes e VPNs")}
  else
    {text: ("<span size=\"130%\" foreground=\"" + (if $n == "Sem rede" then "#ff5c85" else "#ffc46b" end) + "\">" + $i + " </span>" + if $n == "Sem rede" then $n else ($n | short | @html) end), class: (if $n == "Sem rede" then "offline" else "disconnected" end),
     tooltip: ("Rede: \($n | @html)\nVPN desligada\nClica para ver redes e VPNs")}
  end'
