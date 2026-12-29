#!/usr/bin/python3
"""Painéis da waybar: `waybar-painel.py rede` e `waybar-painel.py som`.

Abrem por baixo da barra, à direita. Fecham com Esc, clicando fora, ou
clicando outra vez no mesmo ícone. As cores estão em ~/.config/waybar/painel.css.
"""
import json
import os
import subprocess
import sys
from ctypes import CDLL

# Tem de ser carregada antes do GTK, senão o painel abre como janela normal
CDLL("libgtk4-layer-shell.so.0")

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
gi.require_version("Gtk4LayerShell", "1.0")
gi.require_version("NM", "1.0")
from gi.repository import NM, Gdk, Gio, GLib, GObject, Gtk, Pango
from gi.repository import Gtk4LayerShell as Layer

HOME = os.path.expanduser("~")
CSS = f"{HOME}/.config/waybar/painel.css"
VPN_PROPRIA = "Extra VPN"  # tem script próprio; o perfil do NetworkManager não serve
ENV = {**os.environ, "LC_ALL": "C.UTF-8"}

WIFI = ["\U000f092f", "\U000f091f", "\U000f0922", "\U000f0925", "\U000f0928"]
I_WIFI_OFF, I_CABLE = "\U000f092d", "\U000f0200"
I_LOCK, I_CHECK, I_REFRESH, I_COG = "\U000f033e", "\U000f012c", "\U000f0450", "\U000f08bb"
I_SHIELD, I_SHIELD_OFF = "\U000f0565", "\U000f0499"
I_VOL = ["\U000f057f", "\U000f0580", "\U000f057e"]
I_MUTE, I_MIC, I_MIC_OFF = "\U000f0581", "\U000f036c", "\U000f036d"
I_SPEAKER, I_PHONES, I_SCREEN = "\U000f04c3", "\U000f02cb", "\U000f0379"
I_APP = {"firefox": "\U000f0239", "spotify": "\U000f04c7", "discord": "\U000f066f",
         "chrome": "\U000f02af", "chromium": "\U000f02af"}
I_APP_DEFAULT = "\U000f075a"


# ---------- ajudas ----------

def spawn(*cmd):
    """Corre em segundo plano e continua mesmo que o painel feche."""
    subprocess.Popen(cmd, start_new_session=True, stdin=subprocess.DEVNULL,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def refresh_bar():
    spawn("pkill", "-RTMIN+8", "-x", "waybar")


def label(text="", *classes, **props):
    w = Gtk.Label(label=text, xalign=0, **props)
    for c in classes:
        w.add_css_class(c)
    return w


def ellipsized(text, *classes):
    return label(text, *classes, ellipsize=Pango.EllipsizeMode.END, hexpand=True)


def box(vertical=False, spacing=0, *classes):
    w = Gtk.Box(orientation=Gtk.Orientation.VERTICAL if vertical else Gtk.Orientation.HORIZONTAL,
                spacing=spacing)
    for c in classes:
        w.add_css_class(c)
    return w


def button(child, on_click, *classes, tip=None):
    w = Gtk.Button(child=child if isinstance(child, Gtk.Widget) else Gtk.Label(label=child))
    w.connect("clicked", lambda *_: on_click())
    for c in classes:
        w.add_css_class(c)
    if tip:
        w.set_tooltip_text(tip)
    return w


def clear(container):
    while (child := container.get_first_child()) is not None:
        container.remove(child)


def switch(active, on_change):
    w = Gtk.Switch(active=active, valign=Gtk.Align.CENTER)
    w.connect("state-set", lambda _w, state: on_change(state) or False)
    return w


class Panel:
    """Conteúdo de um painel. `later` junta vários avisos seguidos num só."""

    def __init__(self, win):
        self.win = win
        self.root = box(True, 10)
        self._pending = 0

    def later(self, *_):
        if not self._pending:
            self._pending = GLib.timeout_add(120, self._run)

    def _run(self):
        self._pending = 0
        if self.win.alive:
            self.update()
        return False

    def update(self):
        raise NotImplementedError

    def stop(self):
        pass


# ---------- rede ----------

def ssid_of(obj):
    data = obj.get_ssid()
    return data.get_data().decode("utf-8", "replace") if data else ""


def wifi_icon(strength):
    return WIFI[min(4, (strength + 15) // 25)]


class Network(Panel):
    def __init__(self, win):
        super().__init__(win)
        self.asking = None       # rede à espera de password
        self.busy = None         # rede a ligar
        self.error = ""
        self.scanning = False
        self.nm = NM.Client.new(None)
        self.wifi = next((d for d in self.nm.get_devices() if isinstance(d, NM.DeviceWifi)), None)

        head = box(False, 6)
        head.append(ellipsized("Rede", "title"))
        self.scan_btn = button(I_REFRESH, self.scan, "icon", tip="Procurar redes")
        head.append(self.scan_btn)
        head.append(button(I_COG, lambda: self.win.leave("nm-connection-editor"), "icon",
                           tip="Editor avançado"))
        self.radio = switch(self.nm.wireless_get_enabled(), self.set_radio)
        self.radio.set_tooltip_text("Ligar ou desligar o Wi-Fi")
        head.append(self.radio)
        self.root.append(head)

        self.current = box(True, 0)
        self.root.append(self.current)
        self.message = label("", "error", wrap=True, visible=False)
        self.root.append(self.message)

        self.nets_title = label("Outras redes", "section")
        self.root.append(self.nets_title)
        self.nets = box(True, 2)
        self.scroll = Gtk.ScrolledWindow(child=self.nets, propagate_natural_height=True,
                                         max_content_height=227,
                                         hscrollbar_policy=Gtk.PolicyType.NEVER)
        self.root.append(self.scroll)

        self.root.append(label("VPN", "section"))
        self.vpns = box(True, 2)
        self.root.append(self.vpns)

        self.handlers = []
        for sig in ("notify::active-connections", "notify::wireless-enabled",
                    "connection-added", "connection-removed"):
            self.handlers.append((self.nm, self.nm.connect(sig, self.later)))
        if self.wifi:
            for sig in ("access-point-added", "access-point-removed",
                        "notify::active-access-point", "state-changed", "notify::ip4-config"):
                self.handlers.append((self.wifi, self.wifi.connect(sig, self.later)))
        self.timer = GLib.timeout_add_seconds(3, self.tick)
        self.update()
        self.scan()

    def stop(self):
        for obj, handler in self.handlers:
            # Não usar obj.disconnect(): em NM.Device isso desliga a placa de rede
            GObject.signal_handler_disconnect(obj, handler)
        GLib.source_remove(self.timer)

    def tick(self):
        self.later()
        return True

    # -- ações

    def set_radio(self, on):
        if on != self.nm.wireless_get_enabled():
            spawn("nmcli", "radio", "wifi", "on" if on else "off")
            GLib.timeout_add(1500, lambda: refresh_bar() or False)

    def scan(self):
        if not self.wifi or self.scanning or not self.nm.wireless_get_enabled():
            return
        self.scanning = True
        self.scan_btn.add_css_class("spin")

        def requested(dev, res):
            try:
                dev.request_scan_finish(res)
            except GLib.Error:
                pass  # o NetworkManager recusa procuras muito seguidas
        self.wifi.request_scan_async(None, requested)

        def done():
            self.scanning = False
            self.scan_btn.remove_css_class("spin")
            self.later()
            return False
        GLib.timeout_add(4000, done)

    def saved_for(self, ssid):
        found = []
        for c in self.nm.get_connections():
            s = c.get_setting_wireless()
            if s and ssid_of(s) == ssid:
                sc = c.get_setting_connection()
                found.append((sc.get_timestamp() if sc else 0, c))
        return max(found, key=lambda x: x[0])[1] if found else None

    def choose(self, ssid, ap):
        self.error = ""
        saved = self.saved_for(ssid)
        if saved:
            self.busy = ssid
            self.asking = None
            self.nm.activate_connection_async(saved, self.wifi, ap.get_path(), None,
                                              self.started, (ssid, False))
        elif is_enterprise(ap):
            # Redes de empresa/universidade pedem utilizador e certificados
            self.win.leave("nm-connection-editor", "--create", "--type=802-11-wireless")
            return
        elif is_secure(ap):
            self.asking = None if self.asking == ssid else ssid
        else:
            self.connect_new(ssid, ap, None)
        self.update(force=True)

    def connect_new(self, ssid, ap, password):
        self.busy, self.asking, self.error = ssid, None, ""
        conn = NM.SimpleConnection.new()
        if password:
            sec = NM.SettingWirelessSecurity.new()
            sec.set_property("psk", password)
            conn.add_setting(sec)
        self.nm.add_and_activate_connection_async(conn, self.wifi, ap.get_path(), None,
                                                  self.started, (ssid, True))
        self.update(force=True)

    def started(self, client, res, data):
        ssid, new = data
        try:
            active = (client.add_and_activate_connection_finish(res) if new
                      else client.activate_connection_finish(res))
        except GLib.Error as e:
            self.finished(ssid, e.message)
            return

        def changed(ac, *_):
            state = ac.get_state()
            if state == NM.ActiveConnectionState.ACTIVATED:
                GObject.signal_handler_disconnect(ac, handler)
                self.finished(ssid, "")
            elif state == NM.ActiveConnectionState.DEACTIVATED:
                GObject.signal_handler_disconnect(ac, handler)
                profile = ac.get_connection()
                if new and profile:  # não guarda uma rede com a password errada
                    profile.delete_async(None, None)
                self.finished(ssid, f"Não consegui ligar a {ssid}."
                              + (" Confirma a password." if new else ""))
        handler = active.connect("notify::state", changed)
        changed(active)

    def finished(self, ssid, error):
        if self.busy == ssid:
            self.busy = None
        self.error = error
        refresh_bar()
        self.later()

    def toggle_vpn(self, name, uuid, on):
        if uuid is None:  # Extra: o login abre numa janela, por isso o painel fecha
            self.win.leave(f"{HOME}/.local/bin/vpn-toggle.sh")
            return
        verb = "up" if on else "down"
        spawn("sh", "-c",
              'nmcli connection "$1" uuid "$2" || notify-send "VPN" "Não consegui mudar $3"; '
              'pkill -RTMIN+8 -x waybar', "sh", verb, uuid, name)

    def copy(self, text, widget):
        self.win.get_clipboard().set(text)
        spawn("wl-copy", "--", text)  # fica copiado depois de o painel fechar
        old = widget.get_label()
        widget.set_label("copiado")
        GLib.timeout_add(900, lambda: widget.set_label(old) or False)

    # -- desenho

    def update(self, force=False):
        if self.asking and not force:
            return  # não apagar a password a meio
        enabled = self.nm.wireless_get_enabled()
        if self.radio.get_active() != enabled:
            self.radio.set_active(enabled)
        self.message.set_label(self.error)
        self.message.set_visible(bool(self.error))
        self.draw_current(enabled)
        self.draw_networks(enabled)
        self.draw_vpns()

    def draw_current(self, enabled):
        clear(self.current)
        ap = self.wifi.get_active_access_point() if self.wifi and enabled else None
        wired = next((d for d in self.nm.get_devices() if isinstance(d, NM.DeviceEthernet)
                      and d.get_state() == NM.DeviceState.ACTIVATED), None)
        if wired:
            icon, name, sub, dev = I_CABLE, "Cabo", "Ligada por cabo", wired
        elif ap:
            strength = ap.get_strength()
            ready = self.wifi.get_state() == NM.DeviceState.ACTIVATED
            icon, name, dev = wifi_icon(strength), ssid_of(ap), self.wifi
            sub = f"Ligada · sinal {strength}%" if ready else "A ligar…"
        else:
            icon, dev = I_WIFI_OFF, None
            name = "Sem ligação" if enabled else "Wi-Fi desligado"
            sub = "Escolhe uma rede em baixo" if enabled else "Liga no botão em cima"

        card = box(True, 8, "card", *([] if dev else ["off"]))
        top = box(False, 12)
        top.append(label(icon, "big-icon"))
        texts = box(True, 0)
        texts.set_valign(Gtk.Align.CENTER)
        texts.append(ellipsized(name, "name"))
        texts.append(ellipsized(sub, "sub"))
        top.append(texts)
        card.append(top)

        ip = dev.get_ip4_config() if dev else None
        if ip:
            rows = []
            if ip.get_addresses():
                rows.append(("IP", ip.get_addresses()[0].get_address()))
            if ip.get_gateway():
                rows.append(("Router", ip.get_gateway()))
            if ip.get_nameservers():
                rows.append(("DNS", ip.get_nameservers()[0]))
            line = box(False, 6)
            line.set_homogeneous(True)
            for key, value in rows:
                cell = box(True, 0)
                cell.append(label(key, "key"))
                val = ellipsized(value, "value")
                cell.append(val)
                line.append(button(cell, lambda v=value, w=val: self.copy(v, w), "chip",
                                   tip=f"{value}\nClica para copiar"))
            card.append(line)
        self.current.append(card)

    def draw_networks(self, enabled):
        pos = self.scroll.get_vadjustment().get_value()
        clear(self.nets)
        self.nets_title.set_visible(enabled)
        self.scroll.set_visible(enabled)
        if not enabled or not self.wifi:
            return
        active = self.wifi.get_active_access_point()
        current = ssid_of(active) if active else None
        best = {}
        for ap in self.wifi.get_access_points():
            ssid = ssid_of(ap)
            if ssid and ssid != current and (
                    ssid not in best or ap.get_strength() > best[ssid].get_strength()):
                best[ssid] = ap
        nets = [(self.saved_for(s) is not None, ap.get_strength(), s, ap) for s, ap in best.items()]
        for saved, strength, ssid, ap in sorted(nets, key=lambda n: (not n[0], -n[1], n[2])):
            row = box(False, 10)
            row.append(label(wifi_icon(strength), "row-icon"))
            row.append(ellipsized(ssid))
            if self.busy == ssid:
                row.append(Gtk.Spinner(spinning=True))
            elif saved:
                row.append(label("guardada", "tag"))
            elif is_secure(ap):
                row.append(label(I_LOCK, "dim"))
            self.nets.append(button(row, lambda s=ssid, a=ap: self.choose(s, a), "row",
                                    tip=f"Sinal {strength}%"))
            if self.asking == ssid:
                self.nets.append(self.password_box(ssid, ap))
        if not nets:
            self.nets.append(label("A procurar…" if self.scanning else "Nenhuma outra rede por perto",
                                   "empty"))
        GLib.idle_add(lambda: self.scroll.get_vadjustment().set_value(pos) or False)

    def password_box(self, ssid, ap):
        line = box(False, 6, "ask")
        entry = Gtk.PasswordEntry(show_peek_icon=True, hexpand=True,
                                  placeholder_text="Password")
        go = lambda *_: len(entry.get_text()) >= 8 and self.connect_new(ssid, ap, entry.get_text())
        entry.connect("activate", go)
        line.append(entry)
        line.append(button("Ligar", go, "primary"))
        GLib.idle_add(lambda: entry.grab_focus() and False)
        return line

    def draw_vpns(self):
        clear(self.vpns)
        on = {a.get_uuid(): a.get_state() for a in self.nm.get_active_connections() if a.get_vpn()}
        items = []
        if os.path.exists(f"{HOME}/.local/bin/vpn-toggle.sh"):
            items.append(("Extra", None, subprocess.run(["pgrep", "-x", "gpclient"],
                                                       stdout=subprocess.DEVNULL).returncode == 0, False))
        for c in self.nm.get_connections():
            if c.get_connection_type() == "vpn" and c.get_id() != VPN_PROPRIA:
                state = on.get(c.get_uuid())
                items.append((c.get_id().removesuffix(" VPN"), c.get_uuid(), state is not None,
                              state == NM.ActiveConnectionState.ACTIVATING))
        for name, uuid, active, starting in items:
            row = box(False, 10, "row", "static")
            row.append(label(I_SHIELD if active else I_SHIELD_OFF, "row-icon",
                             *(["on"] if active else [])))
            row.append(ellipsized(name))
            if starting:
                row.append(Gtk.Spinner(spinning=True))
            row.append(switch(active, lambda s, n=name, u=uuid: self.toggle_vpn(n, u, s)))
            self.vpns.append(row)


def _flags(ap):
    return int(ap.get_wpa_flags()) | int(ap.get_rsn_flags())


def is_enterprise(ap):
    return bool(_flags(ap) & 0x200)  # KEY_MGMT_802_1X


def is_secure(ap):
    # OWE (0x800, 0x1000) é cifrada mas não pede password
    return bool(int(ap.get_flags()) & 0x1) and not _flags(ap) & 0x1800


# ---------- som ----------

def pactl(*args):
    out = subprocess.run(["pactl", "-f", "json", *args], env=ENV, capture_output=True, text=True)
    try:
        return json.loads(out.stdout)
    except ValueError:
        return []


def percent(dev):
    vols = [int(v["value_percent"].rstrip("% ")) for v in (dev.get("volume") or {}).values()]
    return max(vols, default=0)


def pretty_device(dev):
    """(ícone, nome) legíveis: 'Raptor Lake-P/U/H cAVS Speaker' não diz nada."""
    name, desc = dev["name"], dev.get("description") or dev["name"]
    if name.startswith("bluez"):
        return I_PHONES, desc
    if "pci-" in name:
        if "HDMI" in name:
            port = name.split("HDMI")[1][:1]
            return I_SCREEN, f"Ecrã externo {port}".strip()
        for key, icon, text in (("Speaker", I_SPEAKER, "Colunas do portátil"),
                                ("Headphones", I_PHONES, "Fones por cabo"),
                                ("Mic1", I_MIC, "Microfone do portátil"),
                                ("Mic2", I_MIC, "Microfone dos fones")):
            if key in name:
                return icon, text
    return (I_MIC if ".input" in name or "_input" in name else I_SPEAKER), desc


def plugged(dev):
    ports = dev.get("ports") or []
    return not ports or any(p.get("availability") != "not available" for p in ports)


class Slider:
    """Botão de mute + barra + percentagem."""

    def __init__(self, kind, target, icons, small=False):
        self.kind, self.target, self.icons = kind, target, icons
        self.touched = 0
        self.wanted = None
        self.muted = False
        self.widget = box(False, 8, "slider", *(["small"] if small else []))
        self.mute = button("", self.toggle_mute, "icon", tip="Silenciar")
        self.scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 100, 1)
        self.scale.set_hexpand(True)
        self.scale.set_draw_value(False)
        self.scale.get_adjustment().set_page_increment(5)
        self.scale.connect("change-value", self.moved)
        self.number = Gtk.Label(xalign=1, width_chars=4)
        self.number.add_css_class("number")
        for w in (self.mute, self.scale, self.number):
            self.widget.append(w)

    def moved(self, _scale, _scroll, value):
        value = round(max(0, min(100, value)))
        self.touched = GLib.get_monotonic_time()
        self.scale.set_value(value)
        self.paint(value, self.muted)
        if self.wanted is None:  # no máximo um pedido a cada 40 ms enquanto arrastas
            GLib.timeout_add(40, self.send)
        self.wanted = value
        return True

    def send(self):
        value, self.wanted = self.wanted, None
        spawn("pactl", f"set-{self.kind}-volume", str(self.target), f"{value}%")
        return False

    def toggle_mute(self):
        self.touched = 0  # mostrar já o novo estado, mesmo logo a seguir a arrastar
        self.paint(round(self.scale.get_value()), not self.muted)
        spawn("pactl", f"set-{self.kind}-mute", str(self.target), "toggle")

    def paint(self, value, muted):
        self.muted = muted
        on, off = self.icons
        self.mute.get_child().set_label(
            off if muted else on if isinstance(on, str) else on[min(2, value // 34)])
        self.number.set_label(f"{value}%")
        (self.widget.add_css_class if muted else self.widget.remove_css_class)("muted")

    def show(self, dev):
        # Enquanto arrastas, os avisos atrasados não puxam a barra para trás
        if GLib.get_monotonic_time() - self.touched < 500_000:
            return
        value = percent(dev)
        self.scale.set_value(value)
        self.paint(value, bool(dev.get("mute")))


class Sound(Panel):
    def __init__(self, win):
        super().__init__(win)
        head = box(False, 6)
        head.append(ellipsized("Som", "title"))
        head.append(button(I_COG, lambda: self.win.leave("pwvucontrol"), "icon",
                           tip="Mais opções"))
        self.root.append(head)
        self.body = box(True, 10)
        scroll = Gtk.ScrolledWindow(child=self.body, propagate_natural_height=True,
                                    max_content_height=600,
                                    hscrollbar_policy=Gtk.PolicyType.NEVER)
        self.root.append(scroll)
        self.shape = None
        self.sliders = {}
        self.update()

        self.proc = Gio.Subprocess.new(["pactl", "subscribe"], Gio.SubprocessFlags.STDOUT_PIPE)
        self.stream = Gio.DataInputStream.new(self.proc.get_stdout_pipe())
        self.listen()

    def stop(self):
        self.proc.force_exit()

    def listen(self):
        def got(stream, res):
            line, _ = stream.read_line_finish_utf8(res)
            if line is None or not self.win.alive:
                return
            if " on client " not in line:  # os próprios pactl geram avisos destes
                self.later()
            self.listen()
        self.stream.read_line_async(GLib.PRIORITY_DEFAULT, None, got)

    def update(self):
        info = pactl("info") or {}
        out, mic = info.get("default_sink_name"), info.get("default_source_name")
        sinks = [s for s in pactl("list", "sinks") if plugged(s) or s["name"] == out]
        sources = [s for s in pactl("list", "sources")
                   if not s["name"].endswith(".monitor") and (plugged(s) or s["name"] == mic)]
        apps = pactl("list", "sink-inputs")

        shape = (out, mic, [s["name"] for s in sinks], [s["name"] for s in sources],
                 [(a["index"], a["properties"].get("media.name")) for a in apps])
        if shape != self.shape:
            self.shape = shape
            self.build(out, mic, sinks, sources, apps)
        for kind, devs, key in (("sink", sinks, "name"), ("source", sources, "name"),
                                ("sink-input", apps, "index")):
            for d in devs:
                if (kind, d[key]) in self.sliders:
                    self.sliders[kind, d[key]].show(d)

    def build(self, out, mic, sinks, sources, apps):
        clear(self.body)
        self.sliders = {}
        self.group("sink", "Saída", sinks, out, (I_VOL, I_MUTE))
        self.group("source", "Microfone", sources, mic, (I_MIC, I_MIC_OFF))

        self.body.append(label("Aplicações", "section"))
        for a in apps:
            p = a["properties"]
            name = p.get("application.name") or p.get("node.name") or "Aplicação"
            title = p.get("media.name") or ""
            icon = next((i for k, i in I_APP.items()
                         if k in (name + p.get("application.process.binary", "")).lower()),
                        I_APP_DEFAULT)
            card = box(True, 0, "app")
            top = box(False, 8)
            top.append(label(icon, "row-icon"))
            text = ellipsized(f"{name} · {title}" if title and title != name else name)
            text.set_tooltip_text(title or name)
            top.append(text)
            card.append(top)
            s = self.sliders["sink-input", a["index"]] = Slider(
                "sink-input", a["index"], (I_VOL, I_MUTE), small=True)
            card.append(s.widget)
            self.body.append(card)
        if not apps:
            self.body.append(label("Nada a tocar", "empty"))

    def group(self, kind, title, devs, default, icons):
        current = next((d for d in devs if d["name"] == default), None)
        self.body.append(label(title, "section"))
        if not current:
            self.body.append(label("Nenhum dispositivo", "empty"))
            return
        card = box(True, 6, "group")
        s = self.sliders[kind, default] = Slider(kind, default, icons)
        card.append(s.widget)
        for d in devs:
            icon, name = pretty_device(d)
            chosen = d is current
            row = box(False, 10)
            row.append(label(icon, "row-icon"))
            row.append(ellipsized(name))
            if chosen:
                row.append(label(I_CHECK, "check"))
            card.append(button(
                row, lambda n=d["name"]: spawn("pactl", f"set-default-{kind}", n),
                "row", *(["chosen"] if chosen else [])))
        self.body.append(card)


# ---------- janela ----------

PANELS = {"rede": Network, "som": Sound}


class Window(Gtk.ApplicationWindow):
    """Camada transparente no ecrã todo (menos a barra): clicar fora fecha."""

    def __init__(self, app, kind):
        super().__init__(application=app)
        self.kind, self.alive = kind, True
        self.add_css_class("layer")
        Layer.init_for_window(self)
        Layer.set_namespace(self, "waybar-painel")
        Layer.set_layer(self, Layer.Layer.TOP)
        for edge in (Layer.Edge.TOP, Layer.Edge.BOTTOM, Layer.Edge.LEFT, Layer.Edge.RIGHT):
            Layer.set_anchor(self, edge, True)
        Layer.set_keyboard_mode(self, Layer.KeyboardMode.EXCLUSIVE)

        self.card = box(True, 0, "panel")
        self.card.set_halign(Gtk.Align.END)
        self.card.set_valign(Gtk.Align.START)
        self.card.set_size_request(370, -1)
        self.panel = PANELS[kind](self)
        self.card.append(self.panel.root)
        self.set_child(self.card)

        click = Gtk.GestureClick(button=0)
        click.connect("pressed", self.clicked)
        self.add_controller(click)
        keys = Gtk.EventControllerKey()
        keys.connect("key-pressed", lambda _c, key, *_: key == Gdk.KEY_Escape and (self.shut() or True))
        self.add_controller(keys)

    def clicked(self, _gesture, _n, x, y):
        ok, area = self.card.compute_bounds(self)
        if ok and not (area.get_x() <= x <= area.get_x() + area.get_width()
                       and area.get_y() <= y <= area.get_y() + area.get_height()):
            self.shut()

    def shut(self):
        if self.alive:
            self.alive = False
            self.panel.stop()
            self.destroy()

    def leave(self, *cmd):
        spawn(*cmd)
        self.shut()


class App(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="local.waybar.painel",
                         flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE)
        self.win = None

    def do_startup(self):
        Gtk.Application.do_startup(self)
        css = Gtk.CssProvider()
        css.load_from_path(CSS)
        Gtk.StyleContext.add_provider_for_display(
            Gdk.Display.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_USER)

    def do_command_line(self, cmd):
        args = cmd.get_arguments()
        kind = args[1] if len(args) > 1 else ""
        if kind not in PANELS:
            cmd.printerr_literal("uso: waybar-painel.py rede|som\n")
            return 2
        old = self.win if self.win and self.win.alive else None
        self.win = None
        if not old or old.kind != kind:
            self.win = Window(self, kind)
            self.win.present()
        if old:
            old.shut()
        return 0


if __name__ == "__main__":
    sys.exit(App().run(sys.argv))
