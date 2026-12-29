# hyprland-sunset

My Hyprland setup on Arch Linux: a dark blue desktop with sunset pinks and yellows.

![Desktop](screenshot.png)

Menus, labels and code comments are in European Portuguese.

## What's in it

- **Hyprland** configured in Lua (`hyprland.lua`), with a lock screen, idle lock and a power menu
- **Waybar** with clickable network and sound panels, and CPU/RAM warnings that only show above 85%
- **Notification bell** in the bar, with a counter, a notification centre and Do Not Disturb
- **Clickable notifications**: clicking one takes you to the app's window, or opens the app if it's closed
- **On-screen indicator** for volume, microphone and brightness keys (SwayOSD)
- **wofi**, **kitty** and **starship** themes to match
- **Shortcut list** you can search, read live from the Hyprland config
- **Night light** from 21:00 to 7:30, with a shortcut to toggle it
- **Battery saving** when idle on battery: screen off after 6 minutes, suspend after 15 (not while audio is playing)
- **Low battery warnings** at 15%, then every 5 minutes from 5%

## Install

Made for Hyprland 0.57, which reads `hyprland.lua`. Older versions that only read `hyprland.conf` won't work.

```bash
sudo pacman -S --needed hyprland hypridle hyprlock hyprpaper hyprshot hyprsunset waybar swaync swayosd wofi kitty starship \
  networkmanager network-manager-applet wireplumber libpulse brightnessctl playerctl wl-clipboard libnotify \
  jq python-gobject gtk4 gtk4-layer-shell libnm gsimplecal polkit-gnome gnome-keyring dolphin \
  ttf-cascadia-code-nerd ttf-meslo-nerd
git clone https://github.com/Forreca05/hyprland-sunset.git
cd hyprland-sunset
./install.sh
```

The installer copies the files to `~/.config` and `~/.local/bin`. Anything it would replace is moved to `~/.config-backup-<date>` first.

`pwvucontrol` (AUR) is optional: it opens when you right-click the volume. For the starship prompt, add `eval "$(starship init zsh)"` to your `.zshrc`.

## Change these for your machine

- **Keyboard layout:** `kb_layout = "pt"` in `config/hypr/hyprland.lua`
- **Default apps:** `terminal`, `fileManager` and `menu` in the same file; `F10` opens Firefox
- **Battery:** `bin/battery-alert.sh` reads `BAT0`
- **Wallpaper:** `~/.config/backgrounds/sunset-drive.png`. The installer adds the one in the screenshot if you have none
- **VPNs:** NetworkManager VPNs show up in the network panel by themselves. If yours needs its own script, save it as `~/.local/bin/vpn-toggle.sh` and it appears as "Extra"

## Main shortcuts

| Keys | Action |
| --- | --- |
| `Super` + `A` | Searchable list of every shortcut |
| `Super` + `Q` / `E` / `R` | Terminal / files / app menu |
| `Super` + `C` / `V` | Close / float window |
| `Super` + `N` | Notification centre |
| `Super` + `Shift` + `N` | Night light on/off |
| `Super` + `X` | Power menu |
| `Super` + `Shift` + `L` | Lock |
| `Super` + `Shift` + `S` | Screenshot of an area |
| `Super` + `H` `J` `K` `L` | Move focus |
| `Super` + `1`–`9` | Go to workspace (`Shift` moves the window) |

On the bell, left click opens the notification centre and right click toggles Do Not Disturb. On a notification, right click dismisses it.

## Credits

- [Catppuccin](https://github.com/catppuccin) Mocha palette and the kitty and hyprlock themes (MIT)
- [Starship](https://starship.rs/presets/gruvbox-rainbow) Gruvbox Rainbow preset (ISC), recoloured
- [typecraft-dev/dotfiles](https://github.com/typecraft-dev/dotfiles), which this setup started from

The MIT licence here covers my own changes. The projects above keep their own terms.
