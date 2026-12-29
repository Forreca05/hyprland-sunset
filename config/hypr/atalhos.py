#!/usr/bin/python3
"""Lista de atalhos (SUPER+A), com pesquisa.

Os atalhos vêm do Hyprland, do campo "desc" de cada hl.bind, no formato
"Grupo: o que faz". Só os gestos e os cliques na barra estão escritos aqui.
"""
import json
import subprocess
from html import escape

ORDEM = ["Apps", "Janelas", "Ecrãs", "Capturas", "Sistema", "Som", "Rato"]
MODS = [(64, "Super"), (4, "Ctrl"), (8, "Alt"), (1, "Shift")]
TECLAS = {
    "XF86SelectiveScreenshot": "PrtSc",
    "XF86AudioRaiseVolume": "Tecla volume +", "XF86AudioLowerVolume": "Tecla volume -",
    "XF86AudioMute": "Tecla mute", "XF86AudioMicMute": "Tecla microfone",
    "XF86AudioNext": "Tecla seguinte", "XF86AudioPrev": "Tecla anterior",
    "XF86AudioPlay": "Tecla play", "XF86AudioPause": "Tecla pausa",
    "XF86MonBrightnessUp": "Tecla brilho +", "XF86MonBrightnessDown": "Tecla brilho -",
}
EXTRA = [
    ("4 dedos para o lado", "Rato", "Mudar de ecrã no touchpad"),
    ("Clique no sino", "Rato", "Abrir as notificações"),
    ("Clique direito no sino", "Rato", "Ligar ou desligar o Não incomodar"),
    ("Clique na rede", "Rato", "Painel de Wi-Fi e VPN"),
    ("Clique no volume", "Rato", "Painel de som"),
    ("Rato sobre a bateria", "Rato", "Ver o CPU e a RAM"),
    ("Clique na hora", "Rato", "Abrir o calendário"),
]


def lista():
    binds = json.loads(subprocess.run(["hyprctl", "binds", "-j"],
                                      capture_output=True, text=True).stdout)
    juntos = {}  # a mesma descrição em várias teclas fica numa só linha
    for b in binds:
        grupo, sep, texto = b["description"].partition(": ")
        if not sep:
            grupo, texto = "Outros", b["description"] or "(sem descrição)"
        mods = tuple(n for bit, n in MODS if b["modmask"] & bit)
        juntos.setdefault((grupo, texto), []).append((mods, b["key"]))

    linhas = []
    for (grupo, texto), teclas in juntos.items():
        if len(teclas) > 1 and all(k.isdigit() for _, k in teclas):
            teclas = [(teclas[0][0], f"{teclas[0][1]} a {teclas[-1][1]}")]
        nomes = [" + ".join([*m, TECLAS.get(k, k.upper() if len(k) == 1 else k)])
                 for m, k in teclas]
        linhas += [(n, grupo, texto) for n in nomes]
    linhas += EXTRA
    return sorted(linhas, key=lambda x: ORDEM.index(x[1]) if x[1] in ORDEM else len(ORDEM))


def main():
    linhas = lista()
    larg = max(len(t) for t, _, _ in linhas)
    texto = max(len(d) for _, _, d in linhas)
    menu = "\n".join(
        f'<span foreground="#ffc46b">{escape(t.ljust(larg))}</span>  '
        f'{escape(d.ljust(texto))}  <span foreground="#7f849c">{escape(g)}</span>'
        for t, g, d in linhas)
    subprocess.run(["wofi", "--dmenu", "--allow-markup", "--cache-file", "/dev/null",
                    "--matching", "multi-contains", "--prompt", "Procurar um atalho...",
                    "--width", "880", "--lines", "14"], input=menu, text=True,
                   stdout=subprocess.DEVNULL)


main()
