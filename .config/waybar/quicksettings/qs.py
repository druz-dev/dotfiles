#!/usr/bin/env python3
# Quick-settings panel for waybar: media, sound, night shift, wifi, network, bluetooth, power.
import json
import os
import re
import signal
import subprocess
import sys
import threading
import time

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
gi.require_version("GtkLayerShell", "0.1")
from gi.repository import Gdk, GLib, Gtk, GtkLayerShell, Pango  # noqa: E402

STATE_FILE = os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "qs-open")
WAYBAR_SIGNAL = 9
SUN_MIN, SUN_MAX = 2500, 6500

BG, CARD, LINE = "#0a0b17", "#121633", "#262b55"
TEXT, SUB, DIM = "#DCD6FF", "#8F96D8", "#555ea5"
ACCENT, HI, WARN, RED = "#A290F1", "#7555FF", "#FF8000", "#FF0033"

CSS = f"""
* {{ all: unset; font-family: "ShureTechMono Nerd Font Mono", monospace; font-size: 14px; color: {TEXT}; }}
#catcher {{ background-color: transparent; }}
#panel {{ background-color: alpha({BG}, 0.95); border: 2px solid {HI}; padding: 14px; }}

.section-title {{ color: {SUB}; font-size: 13px; }}
.section-icon {{ color: {ACCENT}; font-size: 16px; min-width: 22px; }}
.sep {{ background-color: {LINE}; min-height: 1px; margin: 12px 0; }}
.sub {{ color: {SUB}; font-size: 12px; }}
.big-icon {{ font-size: 18px; color: {ACCENT}; }}
.value {{ color: {TEXT}; min-width: 56px; }}
.value.muted {{ color: {RED}; }}
.media-title {{ font-weight: bold; }}

button {{ background-color: {CARD}; border: 1px solid {LINE}; padding: 6px 10px; }}
button:hover {{ border-color: {HI}; background-color: #1B1F3B; }}
button:active {{ background-color: {HI}; }}
button.icon-btn {{ padding: 4px 10px; }}
button.tall {{ min-height: 34px; }}
button.icon-btn label {{ font-size: 18px; color: {ACCENT}; }}
button.muted {{ border-color: {RED}; background-color: #2a0a14; }}
button.muted label {{ color: {RED}; }}
button.link {{ background-color: transparent; border-color: transparent; padding: 4px 6px; }}
button.link label {{ color: {ACCENT}; font-size: 13px; }}
button.link:hover {{ border-color: {LINE}; }}

button.row {{ background-color: transparent; border: none; border-left: 2px solid transparent; padding: 6px 8px; }}
button.row:hover {{ background-color: {CARD}; }}
button.row.active {{ background-color: #1B1F3B; border-left-color: {HI}; }}
button.row.static:hover {{ background-color: transparent; }}

button.power {{ padding: 8px 4px; }}
button.power .big-icon {{ font-size: 20px; }}
button.power .sub {{ font-size: 12px; }}
button.power.confirm {{ border-color: {WARN}; background-color: #2a1a10; }}
button.power.confirm label {{ color: {WARN}; }}

scale {{ min-height: 22px; padding: 0 8px; }}
scale trough {{ background-color: {LINE}; min-height: 6px; }}
scale highlight {{ background-color: {ACCENT}; min-height: 6px; }}
scale slider {{ background-color: {TEXT}; border: 2px solid {HI}; min-width: 12px; min-height: 18px; margin: -8px -6px; }}
scale slider:hover {{ background-color: #ffffff; }}
scale.muted highlight {{ background-color: {RED}; }}
scale.muted slider {{ border-color: {RED}; background-color: #ffd0da; }}
scale.warm highlight {{ background-image: linear-gradient(to right, #FFF2E0, #FF6A00); }}

button.select {{ padding: 6px 8px; }}
button.select .chev {{ color: {SUB}; font-size: 14px; }}
button.select.open {{ border-color: {HI}; }}
.dropdown {{ background-color: {CARD}; border: 1px solid {LINE}; border-top: none; padding: 2px; }}
.state-muted {{ color: {RED}; }}

switch {{ background-color: {LINE}; border: 1px solid {DIM}; min-width: 40px; min-height: 20px; }}
switch:checked {{ background-color: {HI}; border-color: {HI}; }}
switch slider {{ background-color: {SUB}; min-width: 20px; min-height: 20px; }}
switch:checked slider {{ background-color: #ffffff; }}
switch image {{ color: transparent; }}

entry {{ background-color: {CARD}; border: 1px solid {HI}; padding: 6px 8px; caret-color: {ACCENT}; }}
entry placeholder {{ color: {DIM}; }}
"""


def run(cmd, inp=None):
    try:
        return subprocess.run(cmd, input=inp, capture_output=True, text=True, timeout=20).stdout
    except Exception:
        return ""


def bg(fn, done=None):
    def work():
        res = fn()
        if done:
            GLib.idle_add(lambda: done(res) and False)

    threading.Thread(target=work, daemon=True).start()


def label(text="", cls=None, xalign=0, ellipsize=False):
    lbl = Gtk.Label(label=text, xalign=xalign)
    if ellipsize:
        lbl.set_ellipsize(Pango.EllipsizeMode.END)
        lbl.set_max_width_chars(30)
    for c in (cls or "").split():
        lbl.get_style_context().add_class(c)
    return lbl


def hbox(*children, spacing=8, expand=None):
    b = Gtk.Box(spacing=spacing)
    for i, c in enumerate(children):
        b.pack_start(c, expand is not None and i in expand, expand is not None and i in expand, 0)
    return b


def vbox(*children, spacing=0):
    b = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=spacing)
    for c in children:
        b.pack_start(c, False, False, 0)
    return b


def button(child, cb, cls=""):
    if isinstance(child, str):
        child = label(child, xalign=0.5)
    btn = Gtk.Button()
    btn.add(child)
    for c in cls.split():
        btn.get_style_context().add_class(c)
    btn.connect("clicked", lambda *_: cb())
    return pointer(btn)


def pointer(widget):
    def enter(w, ev):
        ev.window.set_cursor(Gdk.Cursor.new_from_name(w.get_display(), "pointer"))
        return False

    widget.connect("enter-notify-event", enter)
    return widget


def switch():
    return pointer(Gtk.Switch())


def set_class(widget, cls, on):
    ctx = widget.get_style_context()
    (ctx.add_class if on else ctx.remove_class)(cls)


class Scale(Gtk.Scale):
    """Horizontal scale that reports user changes (debounced) and ignores programmatic sets."""

    def __init__(self, lo, hi, on_change, step=1):
        super().__init__(orientation=Gtk.Orientation.HORIZONTAL)
        self.set_range(lo, hi)
        self.set_increments(step, step * 5)
        self.set_draw_value(False)
        self.set_hexpand(True)
        self.on_change, self.pending, self.last_user = on_change, None, 0.0
        self.hid = self.connect("value-changed", self._changed)
        pointer(self)

    def set_quiet(self, v):
        if time.monotonic() - self.last_user < 1.5:
            return
        self.handler_block(self.hid)
        self.set_value(v)
        self.handler_unblock(self.hid)

    def _changed(self, *_):
        self.last_user = time.monotonic()
        if self.pending is None:
            self.pending = GLib.timeout_add(50, self._flush)

    def _flush(self):
        self.pending = None
        self.on_change(self.get_value())
        return False


class Selector:
    """Shows the current device; click to drop down the alternatives."""

    def __init__(self, icon, on_pick, show_icon=True):
        self.icon, self.on_pick, self.sig = icon, on_pick, None
        self.icon_lbl = label(icon, "big-icon")
        self.title = label("", ellipsize=True)
        self.sub = label("", "sub", ellipsize=True)
        self.chev = label("󰅀", "chev")
        content = hbox(self.icon_lbl, vbox(self.title, self.sub, spacing=1), self.chev, spacing=10, expand={1})
        self.icon_lbl.set_no_show_all(not show_icon)
        self.btn = button(content, self.toggle, "select")
        self.list = vbox(spacing=0)
        self.list.get_style_context().add_class("dropdown")
        self.rev = Gtk.Revealer(transition_type=Gtk.RevealerTransitionType.SLIDE_DOWN, transition_duration=120)
        self.rev.add(self.list)
        self.box = vbox(self.btn, self.rev)

    def toggle(self):
        self.set_open(not self.rev.get_reveal_child())

    def set_open(self, on):
        self.rev.set_reveal_child(on)
        self.chev.set_text("󰅃" if on else "󰅀")
        set_class(self.btn, "open", on)

    def update(self, devices, current, sub, warn=False, icon=None):
        cur = next((d for d in devices if d[0] == current), None)
        self.title.set_text(cur[1] if cur else "No device")
        self.sub.set_text(sub)
        set_class(self.sub, "state-muted", warn)
        self.icon_lbl.set_text(icon or self.icon)
        sig = (tuple(devices), current)
        if sig == self.sig:
            return
        self.sig = sig
        for c in self.list.get_children():
            self.list.remove(c)
        for name, desc in devices:
            active = name == current
            row = hbox(label("󰄬" if active else " ", "big-icon"), label(desc, ellipsize=True), spacing=8, expand={1})
            self.list.pack_start(button(row, lambda n=name: self._pick(n), "row" + (" active" if active else "")), False, False, 0)
        self.list.show_all()

    def _pick(self, name):
        self.set_open(False)
        self.on_pick(name)


class Panel:
    def __init__(self, snapshot=None):
        self.visible = False
        self.timer = None
        self.confirm = None
        self.wifi_expanded = False
        self.pw_ssid = None
        self.known = set()
        self.bt_busy = set()

        prov = Gtk.CssProvider()
        prov.load_from_data(CSS.encode())
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), prov, Gtk.STYLE_PROVIDER_PRIORITY_USER)

        self.body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.body.set_name("panel")
        self.body.set_size_request(400, -1)
        self._build()

        if snapshot:
            self.win = Gtk.OffscreenWindow()
            self.win.add(self.body)
            self.win.show_all()
            self.pw_box.hide()
            self.media_box.hide()
            self.refresh()
            GLib.timeout_add(2500, lambda: self._save(snapshot))
            return

        self.catchers = []
        self.win = self._layer_window("quicksettings")
        self.win.connect("key-press-event", self._key)
        self.win.add(self.body)
        self.body.show_all()
        self.pw_box.hide()
        self.media_box.hide()

    def _make_catchers(self):
        # Hyprland routes all clicks to an exclusive-keyboard layer, so outside clicks need these.
        for c in self.catchers:
            c.destroy()
        self.catchers = []
        display = Gdk.Display.get_default()
        for i in range(display.get_n_monitors()):
            c = self._layer_window("quicksettings-catcher", catcher=True)
            c.set_name("catcher")
            GtkLayerShell.set_monitor(c, display.get_monitor(i))
            eb = Gtk.EventBox()
            eb.connect("button-press-event", lambda *_: self.hide())
            c.add(eb)
            c.show_all()
            self.catchers.append(c)

    def _save(self, path):
        self.win.get_pixbuf().savev(path, "png", [], [])
        Gtk.main_quit()
        return False

    def _layer_window(self, ns, catcher=False):
        w = Gtk.Window()
        visual = w.get_screen().get_rgba_visual()
        if visual:
            w.set_visual(visual)
        w.set_app_paintable(True)
        GtkLayerShell.init_for_window(w)
        GtkLayerShell.set_namespace(w, ns)
        GtkLayerShell.set_layer(w, GtkLayerShell.Layer.TOP)
        E = GtkLayerShell.Edge
        if catcher:
            for e in (E.TOP, E.BOTTOM, E.LEFT, E.RIGHT):
                GtkLayerShell.set_anchor(w, e, True)
            GtkLayerShell.set_exclusive_zone(w, -1)
        else:
            GtkLayerShell.set_anchor(w, E.TOP, True)
            GtkLayerShell.set_anchor(w, E.RIGHT, True)
            GtkLayerShell.set_margin(w, E.TOP, 4)
            GtkLayerShell.set_margin(w, E.RIGHT, 4)
            GtkLayerShell.set_keyboard_mode(w, GtkLayerShell.KeyboardMode.ON_DEMAND)
        return w

    # ---------- layout ----------
    def _section(self, icon, title, right=None, first=False, into=None):
        into = into or self.body
        if not first:
            sep = Gtk.Box()
            sep.get_style_context().add_class("sep")
            into.pack_start(sep, False, False, 0)
        head = hbox(label(icon, "section-icon"), label(title, "section-title"), spacing=6)
        if right is not None:
            right.set_valign(Gtk.Align.CENTER)
            head.pack_end(right, False, False, 0)
        head.set_margin_bottom(8)
        into.pack_start(head, False, False, 0)

    def _add(self, w):
        self.body.pack_start(w, False, False, 0)
        return w

    def _build(self):
        # media (hidden when nothing plays)
        self.media_box = self._add(vbox())
        self._section("󰝚", "Media", first=True, into=self.media_box)
        self.media_title = label("", "media-title", ellipsize=True)
        self.media_sub = label("", "sub", ellipsize=True)
        self.play_lbl = label("󰐊", xalign=0.5)
        self.media_ctrls = hbox(
            button("󰒮", lambda: self._player("previous"), "icon-btn"),
            button(self.play_lbl, lambda: self._player("play-pause"), "icon-btn"),
            button("󰒭", lambda: self._player("next"), "icon-btn"),
            spacing=6,
        )
        self.media_ctrls.set_valign(Gtk.Align.CENTER)
        row = hbox(vbox(self.media_title, self.media_sub, spacing=2), spacing=10, expand={0})
        row.pack_end(self.media_ctrls, False, False, 0)
        self.media_box.pack_start(row, False, False, 0)
        sep = Gtk.Box()
        sep.get_style_context().add_class("sep")
        self.media_box.pack_start(sep, False, False, 0)

        # sound
        self._section("󰕾", "Sound", first=True)
        self.mute_lbl = label("󰕾", xalign=0.5)
        self.mute_btn = button(self.mute_lbl, lambda: self._mute("sink"), "icon-btn")
        self.mute_btn.set_tooltip_text("Mute / unmute output")
        self.vol = Scale(0, 100, self._vol)
        self.vol_val = label("", "value", xalign=1)
        self._add(hbox(self.mute_btn, self.vol, self.vol_val, spacing=4, expand={1}))
        self.out_sel = Selector("󰓃", lambda n: self._set_default("sink", n))
        self.out_sel.box.set_margin_top(8)
        self._add(self.out_sel.box)

        # microphone
        self.mic_lbl = label("󰍬", xalign=0.5)
        self.mic_btn = button(self.mic_lbl, lambda: self._mute("source"), "icon-btn tall")
        self.mic_btn.set_tooltip_text("Mute / unmute microphone")
        self.mic_btn.set_valign(Gtk.Align.START)
        self.in_sel = Selector("󰍬", lambda n: self._set_default("source", n), show_icon=False)
        self._add(hbox(self.mic_btn, self.in_sel.box, spacing=6, expand={1})).set_margin_top(8)

        # night shift
        self._section("󰖔", "Night shift")
        self.sun = Scale(0, SUN_MAX - SUN_MIN, self._set_sun, step=100)
        self.sun.get_style_context().add_class("warm")
        self.sun_val = label("", "value", xalign=1)
        self._add(hbox(self.sun, self.sun_val, spacing=4, expand={0}))

        # wifi
        self.wifi_switch = switch()
        self.wifi_switch.connect("state-set", self._wifi_radio)
        self._section("󰤨", "Wi-Fi", self.wifi_switch)
        self.wifi_list = self._add(vbox(spacing=2))
        self.wifi_more = button("Show networks", self._wifi_expand, "link")
        self.wifi_more.set_halign(Gtk.Align.START)
        self.wifi_more.set_margin_top(4)
        self._add(self.wifi_more)
        self.pw_entry = Gtk.Entry(visibility=False)
        self.pw_entry.connect("activate", lambda *_: self._wifi_password())
        self.pw_title = label("", "sub")
        self.pw_box = self._add(
            vbox(
                self.pw_title,
                hbox(self.pw_entry, button("Connect", self._wifi_password), button("Cancel", self._wifi_cancel), spacing=6, expand={0}),
                spacing=6,
            )
        )
        self.pw_box.set_margin_top(6)

        # network
        self._section("󰈀", "Network")
        self.net_list = self._add(vbox(spacing=2))

        # bluetooth
        self.bt_switch = switch()
        self.bt_switch.connect("state-set", self._bt_power)
        self._section("󰂯", "Bluetooth", self.bt_switch)
        self.bt_list = self._add(vbox(spacing=2))
        pair = button("Pair new device…", self._bt_pair, "link")
        pair.set_halign(Gtk.Align.START)
        pair.set_margin_top(4)
        self._add(pair)

        # power
        sep = Gtk.Box()
        sep.get_style_context().add_class("sep")
        self._add(sep)
        self.power_btns = {}
        row = Gtk.Box(spacing=6, homogeneous=True)
        for key, icon, text in (
            ("lock", "󰌾", "Lock"),
            ("suspend", "󰤄", "Sleep"),
            ("logout", "󰍃", "Log out"),
            ("reboot", "󰜉", "Restart"),
            ("poweroff", "󰐥", "Shut down"),
        ):
            txt = label(text, "sub", xalign=0.5)
            btn = button(vbox(label(icon, "big-icon", xalign=0.5), txt, spacing=4), lambda k=key: self._power(k), "power")
            self.power_btns[key] = (btn, txt, text)
            row.pack_start(btn, True, True, 0)
        self._add(row)

    def _row(self, icon, title, sub, active=False, cb=None, right=None):
        txt = vbox(label(title, ellipsize=True), spacing=1)
        if sub:
            txt.pack_start(label(sub, "sub", ellipsize=True), False, False, 0)
        content = hbox(label(icon, "big-icon"), txt, spacing=10, expand={1})
        if right is not None:
            content.pack_end(right, False, False, 0)
        btn = button(content, cb or (lambda: None), "row" + (" active" if active else "") + ("" if cb else " static"))
        return btn

    @staticmethod
    def _fill(box, rows):
        for c in box.get_children():
            box.remove(c)
        for r in rows:
            box.pack_start(r, False, False, 0)
        box.show_all()

    # ---------- show / hide ----------
    def toggle(self):
        self.hide() if self.visible else self.show()
        return True

    def show(self):
        self.visible = True
        self._reset_power()
        self._make_catchers()
        self.win.show()
        self.win.present()
        self.refresh()
        self.timer = GLib.timeout_add_seconds(2, self._tick)
        self._mark(True)

    def hide(self):
        if not self.visible:
            return
        self.visible = False
        self.win.hide()
        for c in self.catchers:
            c.destroy()
        self.catchers = []
        if self.timer:
            GLib.source_remove(self.timer)
            self.timer = None
        self._wifi_cancel()
        self.out_sel.set_open(False)
        self.in_sel.set_open(False)
        self.wifi_expanded = False
        self.wifi_more.show()
        self._mark(False)

    def _mark(self, open_):
        try:
            with open(STATE_FILE, "w") as f:
                f.write("1" if open_ else "0")
        except OSError:
            pass
        subprocess.Popen(["pkill", f"-RTMIN+{WAYBAR_SIGNAL}", "-x", "waybar"])

    def _key(self, _w, ev):
        if ev.keyval == Gdk.KEY_Escape:
            if self.pw_box.get_visible():
                self._wifi_cancel()
            else:
                self.hide()
            return True
        return False

    def _tick(self):
        self.refresh_media()
        self.refresh_audio()
        self.refresh_bt()
        return True

    def refresh(self):
        self.refresh_media()
        self.refresh_audio()
        self.refresh_sun()
        self.refresh_wifi()
        self.refresh_net()
        self.refresh_bt()

    # ---------- media ----------
    def refresh_media(self):
        fmt = "{{status}}\t{{artist}}\t{{title}}\t{{playerName}}"
        bg(lambda: run(["playerctl", "metadata", "--format", fmt]), self._media_done)

    def _media_done(self, out):
        parts = out.rstrip("\n").split("\t")
        if len(parts) < 4:
            self.media_box.hide()
            return
        status, artist, title, player = parts
        self.media_box.show()
        self.media_title.set_text(title or player)
        self.media_sub.set_text(f"{artist} · {player}" if artist else player)
        self.media_ctrls.set_sensitive(True)
        self.play_lbl.set_text("󰏤" if status == "Playing" else "󰐊")

    def _player(self, action):
        bg(lambda: run(["playerctl", action]), lambda _: self.refresh_media())

    # ---------- sound ----------
    def refresh_audio(self):
        def work():
            sinks = json.loads(run(["pactl", "-f", "json", "list", "sinks"]) or "[]")
            sources = json.loads(run(["pactl", "-f", "json", "list", "sources"]) or "[]")
            sources = [x for x in sources if not x["name"].endswith(".monitor")]
            return sinks, sources, run(["pactl", "get-default-sink"]).strip(), run(["pactl", "get-default-source"]).strip()

        bg(work, self._audio_done)

    def _audio_done(self, res):
        sinks, sources, dsink, dsource = res
        cur = next((x for x in sinks if x["name"] == dsink), None)
        if cur:
            vols = [int(c["value_percent"].rstrip("%")) for c in cur.get("volume", {}).values()]
            self._show_volume(max(vols) if vols else 0, bool(cur.get("mute")))
        out_icon = "󰋋" if cur and re.search(r"head|bluez|airpod", (cur.get("description") or "").lower() + cur["name"]) else "󰓃"
        self.out_sel.update([(x["name"], x.get("description") or x["name"]) for x in sinks], dsink,
                            f"Output · {len(sinks)} available" if len(sinks) > 1 else "Output", icon=out_icon)
        mic = next((x for x in sources if x["name"] == dsource), None)
        self._show_mic(bool(mic and mic.get("mute")), len(sources))
        self.in_sel.update([(x["name"], x.get("description") or x["name"]) for x in sources], dsource,
                           "Muted" if self.mic_muted else (f"Active · {len(sources)} available" if len(sources) > 1 else "Active"),
                           warn=self.mic_muted, icon="󰍭" if self.mic_muted else "󰍬")

    def _show_volume(self, pct, muted):
        self.muted = muted
        self.vol.set_quiet(pct)
        self.mute_lbl.set_text("󰝟" if muted else "󰕾")
        set_class(self.mute_btn, "muted", muted)
        set_class(self.vol, "muted", muted)
        set_class(self.vol_val, "muted", muted)
        self.vol_val.set_text("Muted" if muted else f"{pct}%")

    def _show_mic(self, muted, count=None):
        self.mic_muted = muted
        self.mic_lbl.set_text("󰍭" if muted else "󰍬")
        set_class(self.mic_btn, "muted", muted)

    def _set_default(self, kind, name):
        bg(lambda: run(["pactl", f"set-default-{kind}", name]), lambda _: self.refresh_audio())

    def _vol(self, v):
        p = int(round(v))
        if not getattr(self, "muted", False):
            self.vol_val.set_text(f"{p}%")
        bg(lambda: run(["pactl", "set-sink-volume", "@DEFAULT_SINK@", f"{p}%"]))

    def _mute(self, kind):
        if kind == "sink":
            self._show_volume(int(self.vol.get_value()), not getattr(self, "muted", False))
        else:
            self._show_mic(not getattr(self, "mic_muted", False))
        target = "@DEFAULT_SINK@" if kind == "sink" else "@DEFAULT_SOURCE@"
        bg(lambda: run(["pactl", f"set-{kind}-mute", target, "toggle"]), lambda _: self.refresh_audio())

    # ---------- night shift ----------
    def refresh_sun(self):
        bg(lambda: run(["hyprctl", "hyprsunset", "temperature"]).strip(), self._sun_done)

    def _sun_label(self, t):
        self.sun_val.set_text("Off" if t >= SUN_MAX else f"{t}K")

    def _sun_done(self, out):
        try:
            t = int(float(out))
        except ValueError:
            self.sun_val.set_text("n/a")
            return
        self.sun.set_quiet(SUN_MAX - t)
        self._sun_label(t)

    def _set_sun(self, v):
        t = int(round((SUN_MAX - v) / 100) * 100)
        self._sun_label(t)
        bg(lambda: run(["hyprctl", "hyprsunset", "temperature", str(t)]))

    # ---------- wifi ----------
    def refresh_wifi(self, rescan=False):
        def work():
            radio = run(["nmcli", "radio", "wifi"]).strip() == "enabled"
            nets = {}
            if radio:
                out = run(["nmcli", "-t", "-f", "ACTIVE,SSID,SIGNAL,SECURITY", "dev", "wifi", "list", "--rescan", "yes" if rescan else "no"])
                for line in out.splitlines():
                    f = re.split(r"(?<!\\):", line)
                    if len(f) < 4 or not f[1]:
                        continue
                    ssid = f[1].replace("\\:", ":")
                    e = {"active": f[0] == "yes", "signal": int(f[2] or 0), "secure": bool(f[3])}
                    cur = nets.get(ssid)
                    if not cur or e["active"] or (e["signal"] > cur["signal"] and not cur["active"]):
                        nets[ssid] = e
            known = set(run(["nmcli", "-t", "-f", "NAME", "con", "show"]).splitlines())
            return radio, nets, known

        bg(work, self._wifi_done)

    def _wifi_done(self, res):
        radio, nets, known = res
        self.known = known
        self.wifi_switch.handler_block_by_func(self._wifi_radio)
        self.wifi_switch.set_active(radio)
        self.wifi_switch.handler_unblock_by_func(self._wifi_radio)
        items = sorted(nets.items(), key=lambda kv: (not kv[1]["active"], -kv[1]["signal"]))
        items = items[:8] if self.wifi_expanded else [kv for kv in items if kv[1]["active"]]
        rows = []
        for ssid, n in items:
            icon = "󰤟󰤢󰤥󰤨"[min(3, n["signal"] // 25)]
            sub = "Connected" if n["active"] else ("Saved" if ssid in known else ("Secured" if n["secure"] else "Open"))
            right = label("󰌾", "sub") if n["secure"] else None
            rows.append(self._row(icon, ssid, sub, n["active"], lambda s=ssid, nn=n: self._wifi_connect(s, nn), right))
        if not rows:
            rows.append(self._row("󰖪", "Wi-Fi is off" if not radio else "Not connected", None))
        self._fill(self.wifi_list, rows)
        self.wifi_more.set_visible(radio and not self.wifi_expanded)

    def _wifi_radio(self, _sw, on):
        bg(lambda: run(["nmcli", "radio", "wifi", "on" if on else "off"]), lambda _: GLib.timeout_add(1500, lambda: self.refresh_wifi() and False))
        return False

    def _wifi_expand(self):
        self.wifi_expanded = True
        self.wifi_more.get_child().set_text("Scanning…")
        self.refresh_wifi(rescan=True)

    def _wifi_connect(self, ssid, n):
        if n["active"]:
            return
        if ssid in self.known:
            bg(lambda: run(["nmcli", "con", "up", "id", ssid]), lambda _: self.refresh_wifi())
        elif n["secure"]:
            self.pw_ssid = ssid
            self.pw_title.set_text(f"Password for {ssid}")
            self.pw_entry.set_text("")
            self.pw_box.show_all()
            self.pw_entry.grab_focus()
        else:
            bg(lambda: run(["nmcli", "dev", "wifi", "connect", ssid]), lambda _: self.refresh_wifi())

    def _wifi_cancel(self):
        self.pw_ssid = None
        self.pw_entry.set_text("")
        self.pw_box.hide()

    def _wifi_password(self):
        ssid, pw = self.pw_ssid, self.pw_entry.get_text()
        if not ssid or not pw:
            return
        self._wifi_cancel()
        bg(lambda: run(["nmcli", "--ask", "dev", "wifi", "connect", ssid], inp=pw + "\n"), lambda _: self.refresh_wifi())

    # ---------- network ----------
    def refresh_net(self):
        def work():
            out = run(["nmcli", "-t", "-f", "NAME,TYPE,DEVICE,STATE", "con", "show"])
            rows = []
            for line in out.splitlines():
                f = re.split(r"(?<!\\):", line)
                if len(f) < 4:
                    continue
                name, typ, dev, state = (x.replace("\\:", ":") for x in f)
                if typ in ("vpn", "wireguard") or (typ == "802-3-ethernet" and state == "activated"):
                    rows.append((name, typ, dev, state == "activated"))
            ts = run(["ip", "-br", "addr", "show", "tailscale0"]).split()
            return rows, (ts[2].split("/")[0] if len(ts) > 2 else None)

        bg(work, self._net_done)

    def _net_done(self, res):
        conns, ts = res
        rows = []
        for name, typ, dev, active in conns:
            if typ == "802-3-ethernet":
                rows.append(self._row("󰈀", name, f"Wired · {dev}", True))
            else:
                sw = switch()
                sw.set_active(active)
                sw.connect("state-set", lambda _s, on, n=name: self._net_toggle(n, on))
                rows.append(self._row("󰖂", name, "VPN · connected" if active else "VPN", active, right=sw))
        if ts:
            rows.append(self._row("󰖂", "Tailscale", ts, True))
        if not rows:
            rows.append(self._row("󰈂", "No wired or VPN connection", None))
        self._fill(self.net_list, rows)

    def _net_toggle(self, name, on):
        bg(lambda: run(["nmcli", "con", "up" if on else "down", "id", name]), lambda _: self.refresh_net())
        return False

    # ---------- bluetooth ----------
    def refresh_bt(self):
        def work():
            powered = "Powered: yes" in run(["bluetoothctl", "show"])
            devs = []
            if powered:
                for line in run(["bluetoothctl", "devices", "Paired"]).splitlines():
                    p = line.split(" ", 2)
                    if len(p) == 3 and p[0] == "Device":
                        info = run(["bluetoothctl", "info", p[1]])
                        bat = re.search(r"Battery Percentage: \S+ \((\d+)\)", info)
                        icon = re.search(r"Icon: (\S+)", info)
                        devs.append((p[1], p[2], "Connected: yes" in info, bat.group(1) if bat else None, icon.group(1) if icon else ""))
            return powered, devs

        bg(work, self._bt_done)

    def _bt_done(self, res):
        powered, devs = res
        self.bt_switch.handler_block_by_func(self._bt_power)
        self.bt_switch.set_active(powered)
        self.bt_switch.handler_unblock_by_func(self._bt_power)
        sig = (powered, devs, frozenset(self.bt_busy))
        if sig == getattr(self, "_bt_sig", None):
            return
        self._bt_sig = sig
        rows = []
        for mac, name, conn, bat, kind in sorted(devs, key=lambda d: not d[2]):
            if mac in self.bt_busy:
                sub = "Disconnecting…" if conn else "Connecting…"
            elif conn:
                sub = f"Connected · {bat}%" if bat else "Connected"
            else:
                sub = "Not connected"
            icon = "󰋋" if "audio" in kind or "head" in kind else "󰂱" if conn else "󰂯"
            rows.append(self._row(icon, name, sub, conn, lambda m=mac, c=conn: self._bt_connect(m, c)))
        if not rows:
            rows.append(self._row("󰂲", "Bluetooth is off" if not powered else "No paired devices", None))
        self._fill(self.bt_list, rows)

    def _bt_power(self, _sw, on):
        bg(lambda: run(["bluetoothctl", "power", "on" if on else "off"]), lambda _: self.refresh_bt())
        return False

    def _bt_connect(self, mac, connected):
        self.bt_busy.add(mac)
        self.refresh_bt()

        def done(_):
            self.bt_busy.discard(mac)
            self.refresh_bt()

        bg(lambda: run(["bluetoothctl", "disconnect" if connected else "connect", mac]), done)

    def _bt_pair(self):
        self.hide()
        subprocess.Popen(["blueman-manager"], start_new_session=True)

    # ---------- power ----------
    def _reset_power(self):
        self.confirm = None
        for btn, txt, text in self.power_btns.values():
            txt.set_text(text)
            set_class(btn, "confirm", False)

    def _power(self, key):
        if key in ("logout", "reboot", "poweroff") and self.confirm != key:
            self._reset_power()
            self.confirm = key
            btn, txt, _ = self.power_btns[key]
            txt.set_text("Confirm?")
            set_class(btn, "confirm", True)
            return
        cmds = {
            "lock": ["hyprlock-live", "--grace", "600"],
            "suspend": ["systemctl", "suspend"],
            "logout": ["hyprctl", "dispatch", "hl.dsp.exit()"],
            "reboot": ["systemctl", "reboot"],
            "poweroff": ["systemctl", "poweroff"],
        }
        self.hide()
        subprocess.Popen(cmds[key], start_new_session=True)


def main():
    if "--snapshot" in sys.argv:
        Panel(snapshot=sys.argv[sys.argv.index("--snapshot") + 1])
        Gtk.main()
        return
    panel = Panel()
    GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGUSR1, panel.toggle)
    GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGTERM, lambda: Gtk.main_quit() or False)
    panel._mark(False)
    if "--show" in sys.argv:
        GLib.idle_add(lambda: panel.show() or False)
    Gtk.main()


if __name__ == "__main__":
    main()
