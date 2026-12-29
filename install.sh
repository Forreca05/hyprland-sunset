#!/bin/bash
# Copies the configs into place. Anything it would replace is moved to a backup first.
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"
backup=~/.config-backup-$(date +%Y%m%d-%H%M%S)

put() { # source destination
  if [ -e "$2" ] || [ -L "$2" ]; then
    mkdir -p "$backup/$(dirname "${2#"$HOME"/}")"
    mv "$2" "$backup/${2#"$HOME"/}"
  fi
  mkdir -p "$(dirname "$2")"
  cp -r "$1" "$2"
}

for f in config/*; do put "$f" ~/.config/"$(basename "$f")"; done
for f in bin/*; do put "$f" ~/.local/bin/"$(basename "$f")"; done
chmod +x ~/.local/bin/{notificacao-abrir.py,waybar-painel.py,waybar-vpn.sh,battery-alert.sh,osd.sh} ~/.config/hypr/power.sh

wall=~/.config/backgrounds/sunset-drive.png
[ -e "$wall" ] || { mkdir -p "$(dirname "$wall")"; cp wallpaper.png "$wall"; }

echo "Done. Log out and back in to Hyprland."
if [ -d "$backup" ]; then echo "Your previous files are in $backup"; fi
