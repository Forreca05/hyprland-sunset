-------------------------------------------------------------------------------
-- HYPRLAND CONFIG (Lua) — migrado de hyprland.conf
-- (Corrigido + IntelliJ + VS Code + Keyring)
-- Wiki: https://wiki.hypr.land/Configuring/Start/
-------------------------------------------------------------------------------


--------------------------------
---- WINDOWS AND WORKSPACES ----
--------------------------------

-- Suprimir maximize events (para todas)
hl.window_rule({
    name  = "suppress-maximize-events",
    match = { class = ".*" },

    suppress_event = "maximize",
})

-- Fix xwayland drag issues (JetBrains / IntelliJ: flutuante, clicável e arrastável)
hl.window_rule({
    name  = "fix-xwayland-drags",
    match = { xwayland = true },

    float    = true,
    no_focus = false,
})

hl.window_rule({
    name  = "move-hyprland-run",
    match = { class = "hyprland-run" },

    move  = "21 monitor_h-120",
    float = true,
})


-- Menu (wofi): desfoca o fundo por trás e escurece o resto do ecrã
hl.layer_rule({
    name         = "wofi-blur",
    match        = { namespace = "wofi" },
    blur         = true,
    ignore_alpha = 0.5,
    dim_around   = true,
})


-- Painéis de rede e som da barra: aparecem com fade
hl.layer_rule({
    name      = "waybar-painel-fade",
    match     = { namespace = "waybar-painel" },
    animation = "fade",
})


-- Notificações (swaync): fundo desfocado
hl.layer_rule({
    name         = "swaync-blur",
    match        = { namespace = "^(swaync-.*)$" },
    blur         = true,
    ignore_alpha = 0.5,
})


-- Indicador de volume e brilho (swayosd): aparece com fade
hl.layer_rule({
    name      = "swayosd",
    match     = { namespace = "swayosd" },
    animation = "fade",
})


------------------
---- MONITORS ----
------------------

hl.monitor({
    output   = "",
    mode     = "preferred",
    position = "auto",
    scale    = "auto",
})


---------------------
---- MY PROGRAMS ----
---------------------

local terminal    = "kitty"
local fileManager = "dolphin"
local menu        = "wofi --show drun"


-------------------------------
---- ENVIRONMENT VARIABLES ----
-------------------------------

hl.env("XDG_CURRENT_DESKTOP", "Hyprland")
hl.env("XDG_SESSION_TYPE", "wayland")
hl.env("XDG_SESSION_DESKTOP", "Hyprland")
hl.env("DESKTOP_SESSION", "Hyprland")
hl.env("XDG_MENU_PREFIX", "arch-")

hl.env("XCURSOR_SIZE", "25")
hl.env("HYPRCURSOR_SIZE", "25")
hl.env("_JAVA_AWT_WM_NONREPARENTING", "1")
hl.env("JDK_JAVA_OPTIONS", "--add-opens=java.desktop/sun.awt=ALL-UNNAMED")


-------------------
---- AUTOSTART ----
-------------------

hl.on("hyprland.start", function()
    -- Keyring (também usado pelo VS Code)
    hl.exec_cmd("/usr/bin/gnome-keyring-daemon --start --components=pkcs11,secrets,ssh")
    hl.exec_cmd("dbus-update-activation-environment --systemd DISPLAY WAYLAND_DISPLAY XDG_CURRENT_DESKTOP XDG_SESSION_TYPE")
    hl.exec_cmd("systemctl --user import-environment DISPLAY WAYLAND_DISPLAY XDG_CURRENT_DESKTOP XDG_SESSION_TYPE")

    -- deixa o systemd tratar do start do portal, não forces aqui
    hl.exec_cmd("waybar & swaync & hypridle & hyprpaper & swayosd-server & hyprsunset")
    hl.exec_cmd("~/.local/bin/battery-alert.sh")
    hl.exec_cmd("nm-applet --indicator")

    -- Janela de password para apps que pedem permissões de administrador
    hl.exec_cmd("/usr/lib/polkit-gnome/polkit-gnome-authentication-agent-1")


end)


-----------------------
---- LOOK AND FEEL ----
-----------------------

hl.config({
    general = {
        gaps_in     = 2,
        gaps_out    = 9,
        border_size = 3,

        col = {
            active_border   = { colors = { "rgba(ff5c85ff)", "rgba(ffc46bff)" }, angle = 45 },
            inactive_border = "rgba(343c6eaa)",
        },

        resize_on_border = false,
        allow_tearing    = false,
        layout           = "dwindle",
    },

    decoration = {
        rounding       = 11,
        rounding_power = 3,

        active_opacity   = 1.0,
        inactive_opacity = 0.9,

        shadow = {
            enabled      = true,
            range        = 5,
            render_power = 4,
            color        = "rgba(2a1a1aee)",
        },

        blur = {
            enabled  = true,
            size     = 4,
            passes   = 2,
            vibrancy = 1.0,
        },
    },

    animations = {
        enabled = true,
    },

    dwindle = {
        preserve_split = true,
        force_split    = 2,
    },

    master = {
        new_status = "master",
    },

    misc = {
        force_default_wallpaper = 0,
        disable_hyprland_logo   = false,
    },
})

hl.curve("easeOutQuint", { type = "bezier", points = { {0.23, 1}, {0.32, 1} } })

-- speed é em decisegundos (10 = 1s). O .conf antigo tinha "global, 2, 10" (on/off inválido),
-- por isso a linha era ignorada e ficavam as animações rápidas por defeito.
hl.animation({ leaf = "global",     enabled = true, speed = 3,    bezier = "default" })
hl.animation({ leaf = "border",     enabled = true, speed = 5.39, bezier = "easeOutQuint" })
hl.animation({ leaf = "windows",    enabled = true, speed = 3,    bezier = "easeOutQuint" })
hl.animation({ leaf = "windowsOut", enabled = true, speed = 1.5,  bezier = "easeOutQuint" })
hl.animation({ leaf = "fade",       enabled = true, speed = 2,    bezier = "easeOutQuint" })
hl.animation({ leaf = "layers",     enabled = true, speed = 2,    bezier = "easeOutQuint" })
hl.animation({ leaf = "workspaces", enabled = true, speed = 2,    bezier = "easeOutQuint" })


---------------
---- INPUT ----
---------------

hl.config({
    input = {
        kb_layout = "pt",
    },
})

hl.gesture({
    fingers   = 4,
    direction = "horizontal",
    action    = "workspace",
})

hl.device({
    name        = "epic-mouse-v2",
    sensitivity = 1.0, -- máximo permitido (o .conf tinha 1.5, que era cortado para 1.0)
})


---------------------
---- KEYBINDINGS ----
---------------------

local mainMod = "SUPER"

-- Terminal / Apps
hl.bind(mainMod .. " + Q", hl.dsp.exec_cmd(terminal), { desc = "Apps: Abrir o terminal" })
hl.bind(mainMod .. " + E", hl.dsp.exec_cmd(fileManager), { desc = "Apps: Abrir os ficheiros" })
hl.bind(mainMod .. " + R", hl.dsp.exec_cmd(menu), { desc = "Apps: Procurar e abrir uma app" })
hl.bind(mainMod .. " + M", hl.dsp.exec_cmd("command -v hyprshutdown >/dev/null 2>&1 && hyprshutdown || hyprctl dispatch 'hl.dsp.exit()'"), { desc = "Sistema: Terminar a sessão (fecha tudo)" })

-- Window management
hl.bind(mainMod .. " + C", hl.dsp.window.close(), { desc = "Janelas: Fechar a janela" })
hl.bind(mainMod .. " + V", hl.dsp.window.float({ action = "toggle" }), { desc = "Janelas: Soltar a janela ou voltar a encaixá-la" })
hl.bind(mainMod .. " + P", hl.dsp.window.pseudo(), { desc = "Janelas: Manter o tamanho próprio da janela" })
-- (era SUPER+J, que também muda o foco para baixo: corriam os dois)
hl.bind(mainMod .. " + Tab", hl.dsp.window.cycle_next(), { desc = "Janelas: Passar à janela seguinte" })

-- Print Screen
hl.bind("XF86SelectiveScreenshot",         hl.dsp.exec_cmd("hyprshot -m output -o ~/Pictures/Screenshots"), { desc = "Capturas: Capturar o ecrã inteiro" })
hl.bind("SHIFT + XF86SelectiveScreenshot", hl.dsp.exec_cmd("hyprshot -m region -o ~/Pictures/Screenshots"), { desc = "Capturas: Capturar uma zona" })
hl.bind("CTRL + XF86SelectiveScreenshot",  hl.dsp.exec_cmd("hyprshot -m window -o ~/Pictures/Screenshots"), { desc = "Capturas: Capturar uma janela" })

-- Teclado HP (dongle Unifying): a tecla de "print screen" nao manda PrtScn nenhum,
-- manda um macro de hardware que simula o atalho nativo do Windows Win+Shift+S
-- (Recorte e Esboço). Por isso basta vincular esse combo a um screenshot de regiao.
hl.bind("SUPER + SHIFT + S", hl.dsp.exec_cmd("hyprshot -m region -o ~/Pictures/Screenshots"), { desc = "Capturas: Capturar uma zona" })

-- F10 abre o Firefox, exceto no teclado do portátil (onde o F10 fica livre para as apps)
hl.bind("F10", hl.dsp.exec_cmd("firefox"), { device = { inclusive = false, list = { "at-translated-set-2-keyboard" } }, desc = "Apps: Abrir o Firefox (só em teclado externo)" })

-- Lock
hl.bind(mainMod .. " + SHIFT + L", hl.dsp.exec_cmd("hyprlock"), { desc = "Sistema: Bloquear o ecrã" })


-- Centro de notificações
hl.bind(mainMod .. " + N", hl.dsp.exec_cmd("swaync-client -t -sw"), { desc = "Sistema: Abrir ou fechar as notificações" })

-- Luz noturna: liga/desliga à mão (o horário está no hyprsunset.conf)
hl.bind(mainMod .. " + SHIFT + N", hl.dsp.exec_cmd("~/.config/hypr/luz-noturna.sh"), { desc = "Sistema: Ligar ou desligar a luz noturna" })

-- Lista de todos os atalhos. Lê o "desc" de cada hl.bind: ao criares um atalho,
-- escreve lá "Grupo: o que faz" e ele aparece na lista
hl.bind(mainMod .. " + A", hl.dsp.exec_cmd("~/.config/hypr/atalhos.py"), { desc = "Sistema: Ver esta lista de atalhos" })

-- Power menu
hl.bind(mainMod .. " + X", hl.dsp.exec_cmd("~/.config/hypr/power.sh"), { desc = "Sistema: Menu de energia (suspender, desligar...)" })

-- Volume (o osd.sh muda o valor e mostra o indicador no ecrã)
hl.bind("XF86AudioRaiseVolume", hl.dsp.exec_cmd("~/.local/bin/osd.sh vol+"),      { locked = true, repeating = true, desc = "Som: Aumentar o volume" })
hl.bind("XF86AudioLowerVolume", hl.dsp.exec_cmd("~/.local/bin/osd.sh vol-"),      { locked = true, repeating = true, desc = "Som: Baixar o volume" })
hl.bind("XF86AudioMute",        hl.dsp.exec_cmd("~/.local/bin/osd.sh mudo"),     { locked = true, repeating = true, desc = "Som: Tirar ou pôr o som" })
hl.bind("XF86AudioMicMute",     hl.dsp.exec_cmd("~/.local/bin/osd.sh mic"),   { locked = true, repeating = true, desc = "Som: Ligar ou desligar o microfone" })

-- Brightness
hl.bind("XF86MonBrightnessUp",   hl.dsp.exec_cmd("~/.local/bin/osd.sh brilho+"), { locked = true, repeating = true, desc = "Sistema: Aumentar o brilho" })
hl.bind("XF86MonBrightnessDown", hl.dsp.exec_cmd("~/.local/bin/osd.sh brilho-"), { locked = true, repeating = true, desc = "Sistema: Baixar o brilho" })

-- Media keys
hl.bind("XF86AudioNext",  hl.dsp.exec_cmd("playerctl next"),       { locked = true, desc = "Som: Música seguinte" })
hl.bind("XF86AudioPause", hl.dsp.exec_cmd("playerctl play-pause"), { locked = true, desc = "Som: Tocar ou parar a música" })
hl.bind("XF86AudioPlay",  hl.dsp.exec_cmd("playerctl play-pause"), { locked = true, desc = "Som: Tocar ou parar a música" })
hl.bind("XF86AudioPrev",  hl.dsp.exec_cmd("playerctl previous"),   { locked = true, desc = "Som: Música anterior" })

-- Focus
hl.bind(mainMod .. " + h", hl.dsp.focus({ direction = "left" }), { desc = "Janelas: Ir para a janela da esquerda" })
hl.bind(mainMod .. " + j", hl.dsp.focus({ direction = "down" }), { desc = "Janelas: Ir para a janela de baixo" })
hl.bind(mainMod .. " + k", hl.dsp.focus({ direction = "up" }), { desc = "Janelas: Ir para a janela de cima" })
hl.bind(mainMod .. " + l", hl.dsp.focus({ direction = "right" }), { desc = "Janelas: Ir para a janela da direita" })

-- Workspaces: mainMod + [1-9] muda, mainMod + SHIFT + [1-9] move a janela
for i = 1, 9 do
    hl.bind(mainMod .. " + " .. i,         hl.dsp.focus({ workspace = i }), { desc = "Ecrãs: Ir para o ecrã com esse número" })
    hl.bind(mainMod .. " + SHIFT + " .. i, hl.dsp.window.move({ workspace = i }), { desc = "Ecrãs: Levar a janela para esse ecrã" })
end
