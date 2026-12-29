#!/usr/bin/python3
"""Clique numa notificação (swaync) → vai para a janela da aplicação.

O swaync corre isto com SWAYNC_DESKTOP_ENTRY e SWAYNC_APP_NAME no ambiente.
Se a app não tiver janela, espera um pouco (pode estar a sair do tray) e só
depois a lança. Avisos sem aplicação (ex.: bateria) não fazem nada.
"""
import configparser
import json
import os
import subprocess
import time
from pathlib import Path

PASTAS = [Path.home() / ".local/share/applications",
          Path("/usr/local/share/applications"),
          Path("/usr/share/applications"),
          Path.home() / ".local/share/flatpak/exports/share/applications",
          Path("/var/lib/flatpak/exports/share/applications")]


def norm(s):
    return (s or "").strip().lower().removesuffix(".desktop")


def lancador(entrada, nome):
    """O .desktop com este id ou, à falta dele, com este nome."""
    por_nome = None
    for pasta in PASTAS:
        for f in sorted(pasta.glob("*.desktop")):
            cp = configparser.RawConfigParser(strict=False)
            try:
                cp.read(f, encoding="utf-8")
                d = cp["Desktop Entry"]
            except (configparser.Error, KeyError, OSError, UnicodeError):
                continue
            if entrada and norm(f.name) == entrada:
                return f.stem, d
            if por_nome is None and nome and nome in (norm(f.name), norm(d.get("Name"))):
                por_nome = f.stem, d
    return por_nome or (None, {})


def janela(nomes):
    """Endereço da janela da app usada há menos tempo."""
    r = subprocess.run(["hyprctl", "clients", "-j"], capture_output=True, text=True)
    boas = []
    for c in json.loads(r.stdout or "[]"):
        classes = {norm(c.get("class")), norm(c.get("initialClass"))} - {""}
        classes |= {k.rsplit(".", 1)[-1] for k in classes}
        if classes & nomes:
            boas.append(c)
    return min(boas, key=lambda c: c["focusHistoryID"])["address"] if boas else None


def main():
    entrada = norm(os.environ.get("SWAYNC_DESKTOP_ENTRY"))
    nome = norm(os.environ.get("SWAYNC_APP_NAME"))
    app, d = lancador(entrada, nome)
    nomes = {entrada, nome, norm(app), norm(d.get("StartupWMClass"))}
    nomes = {n for n in nomes if n and n not in ("notify-send", "(null)")}
    if not nomes:
        return

    pode_lancar = (app and d.get("NoDisplay", "").lower() != "true"
                   and d.get("Terminal", "").lower() != "true")
    fim = time.monotonic() + (1.5 if pode_lancar else 0)
    while not (alvo := janela(nomes)) and time.monotonic() < fim:
        time.sleep(0.15)

    if alvo:
        subprocess.run(["hyprctl", "dispatch",
                        'hl.dsp.focus({ window = "address:%s" })' % alvo],
                       capture_output=True)
    elif pode_lancar:
        subprocess.Popen(["gtk-launch", app], start_new_session=True,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    else:
        return
    # O painel só se fecha sozinho quando a notificação traz ação própria
    subprocess.run(["swaync-client", "-cp", "-sw"], capture_output=True)


main()
