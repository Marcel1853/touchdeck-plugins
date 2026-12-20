#!/usr/bin/env python3
"""TouchDeck plugin "Minecraft" (advanced plugin, standard library only).

Connects to the mod TouchDeck Bridge (TCP, default 127.0.0.1:34210), sets live displays and
values, reports triggers and sends chat messages and commands. Nothing goes to the internet.
"""
import json
import locale
import math
import os
import socket
import sys
import threading
import time

config = {"host": "127.0.0.1", "port": 34210, "password": "", "pause": 10}
DE = True
lock = threading.Lock()
sock = None
pending = {}  # number → (request, action)
paused = {"chat": 0.0, "command": 0.0}  # action → end of the break
counter = 0

ANSWERS = {
    "ok": ("Gesendet", "Sent"),
    "cooldown": ("Zu schnell: kurz warten", "Too fast: wait a moment"),
    "length": ("Text ist leer oder zu lang", "Text is empty or too long"),
    "slash": ("Befehle mit der Aktion „Befehl“ senden", "Use the command action for commands"),
    "bad": ("Die Mod kennt diese Aktion nicht", "The mod does not know this action"),
    "off": ("In den Mod-Einstellungen ausgeschaltet", "Switched off in the mod settings"),
    "server": ("Vom Server ausgeschaltet", "Switched off by the server"),
    "blocked": ("Dieser Befehl steht auf deiner Sperrliste", "This command is on your block list"),
    "events": ("Nur per Tastendruck, nicht über Events", "Button presses only, not events"),
    "pause": ("Fairplay-Pause: noch {} s", "Fair play break: {} s left"),
    "empty": ("Kein Text angegeben", "No text given"),
    "offline": ("Keine Verbindung zu Minecraft", "Not connected to Minecraft"),
}


def t(de, en):
    return de if DE else en


def out(msg):
    with lock:
        sys.stdout.write(json.dumps(msg, ensure_ascii=False) + "\n")
        sys.stdout.flush()


def dec(value):
    """One decimal place, with a comma in German."""
    return f"{value:.1f}".replace(".", ",") if DE else f"{value:.1f}"


def show(key, text, percent=None, number=None, on=False):
    """on = show the button in its second colour (connected, warning or night)."""
    value = {"text": text, "on": on}
    if percent is not None:
        value["value"] = max(0, min(100, percent))
    if number is not None:
        value["number"] = number
    out({"type": "call", "requestId": "live", "op": "live.set", "args": {"id": key, "value": value}})
    out({"type": "setValue", "name": "MC." + key, "value": text})


def remaining(kind):
    return max(0, math.ceil(paused[kind] - time.monotonic()))


def show_pause(kind):
    """Show the time left; the folder button is locked by this value (0 = free)."""
    left = remaining(kind)
    text = t(f"noch {left} s", f"{left} s left") if left else ""
    out({"type": "call", "requestId": "live", "op": "live.set", "args": {"id": kind + "Pause", "value": {"text": text}}})
    out({"type": "setValue", "name": f"MC.{kind}Pause", "value": str(left)})
    return left


def start_pause(kind):
    """After sending: lock chat or commands for a while and count down."""
    paused[kind] = time.monotonic() + config["pause"]
    show_pause(kind)

    def count():
        while remaining(kind):
            time.sleep(max(0.01, (paused[kind] - time.monotonic()) % 1 or 1))
            show_pause(kind)
    threading.Thread(target=count, daemon=True).start()


def displays(s, problem=None):
    """State from the mod → {display: (text, bar, number, on)}."""
    d = {k: ("–", None, None) for k in
         ("status", "server", "players", "ping", "tps", "fps", "ram", "cpu",
          "held", "armor", "slots", "clock", "session")}
    if s is None:
        d["status"] = (problem or t("Minecraft aus", "Minecraft off"), None, None)
        return d
    d["status"] = (t("Im Spiel", "In game") if s.get("inGame") else t("Im Menü", "In menu"), None, None, True)
    if "fps" in s:
        d["fps"] = (f"{s['fps']} FPS", None, s["fps"])
    if "ramUsed" in s:
        # Without its own number the graph draws the percentage (0–100).
        d["ram"] = (f"{dec(s['ramUsed'] / 1024)} / {dec(s['ramMax'] / 1024)} GB",
                    round(100 * s["ramUsed"] / max(1, s["ramMax"])), None)
    if "cpu" in s:
        d["cpu"] = (f"{s['cpu']} %", s["cpu"], s["cpu"])
    if not s.get("inGame"):
        return d
    name = t("Einzelspieler", "Singleplayer") if s.get("singleplayer") else s.get("server", "")
    d["server"] = ("\n".join(x for x in (name, s.get("address")) if x) or "–", None, None)
    if "players" in s:
        d["players"] = (str(s["players"]), None, s["players"])
    if "ping" in s:
        d["ping"] = (f"{s['ping']} ms", None, s["ping"], s["ping"] > 200)
    if "tps" in s:
        mark = "" if s.get("tpsExact") else "≈ "
        d["tps"] = (f"{mark}{dec(s['tps'])} TPS", round(s["tps"] * 5), round(s["tps"], 1), s["tps"] < 15)
    for key in ("held", "armor"):
        if s.get(key, -1) >= 0:
            d[key] = (f"{s[key]} %", s[key], s[key], s[key] <= 15)
    if "freeSlots" in s:
        d["slots"] = (f"{s['freeSlots']} {t('frei', 'free')}", None, s["freeSlots"], s["freeSlots"] <= 2)
    if "time" in s:
        hours = (s["time"] // 1000 + 6) % 24
        minutes = s["time"] % 1000 * 60 // 1000
        d["clock"] = (f"{t('Tag', 'Day')} {s['day']}, {hours:02}:{minutes:02}", None, None,
                      13000 <= s["time"] < 23000)
        sec = s["session"]
        d["session"] = (f"{sec // 3600}:{sec // 60 % 60:02}:{sec % 60:02}", None, None)
    return d


class Watcher:
    """Reports triggers for events, only on a change and not for every state."""

    def __init__(self, fire):
        self.fire = fire
        self.connected = False
        self.reset()

    def reset(self):
        self.in_game = False
        self.low = set()      # warnings already reported
        self.night = None     # None = not known yet, report nothing on joining
        self.slow_since = None

    def warn(self, trigger, value, limit, clear, **data):
        """Report from limit on, armed again only from clear on (no flapping at the edge)."""
        if value is None or value < 0:
            return
        if value <= limit and trigger not in self.low:
            self.low.add(trigger)
            self.fire(trigger, data)
        elif value >= clear:
            self.low.discard(trigger)

    def see(self, s, now):
        if s is None:
            if self.in_game:
                self.fire("left", {})
            if self.connected:
                self.fire("disconnected", {})
            self.connected = False
            return self.reset()
        if not self.connected:
            self.connected = True
            self.fire("connected", {})
        if not s.get("inGame"):
            if self.in_game:
                self.fire("left", {})
            return self.reset()
        if not self.in_game:
            self.in_game = True
            name = t("Einzelspieler", "Singleplayer") if s.get("singleplayer") else s.get("server") or s.get("address") or ""
            self.fire("joined", {"Server": name})
        for trigger, key in (("tool_low", "held"), ("armor_low", "armor")):
            self.warn(trigger, s.get(key), 15, 20, Prozent=s.get(key), Percent=s.get(key))
        self.warn("inventory_full", s.get("freeSlots"), 0, 3)
        if "time" in s:
            night = 13000 <= s["time"] < 23000
            if self.night is not None and night != self.night:
                self.fire("night" if night else "day", {"Tag": s["day"], "Day": s["day"]})
            self.night = night
        # Only after 5 seconds in a row, short hiccups do not count.
        if s.get("tps", 20) >= 15:
            self.slow_since = None
            if s.get("tps", 20) >= 18:
                self.low.discard("lag")
        elif self.slow_since is None:
            self.slow_since = now
        elif now - self.slow_since >= 5 and "lag" not in self.low:
            self.low.add("lag")
            self.fire("lag", {"TPS": dec(s["tps"])})


def connection():
    global sock
    shown = {}
    watcher = Watcher(lambda trigger, data: out({"type": "fire", "trigger": trigger, "data": data}))

    def update(state, problem=None):
        for key, val in displays(state, problem).items():
            if shown.get(key) != val:
                shown[key] = val
                show(key, *val)

    problem = None
    update(None)
    while True:
        try:
            with socket.create_connection((config["host"], config["port"]), timeout=3) as s:
                s.settimeout(15)
                s.sendall(f"TDMC 2 {config['password']}".rstrip().encode() + b"\n")
                sock = s
                problem = None
                for line in s.makefile("r", encoding="utf-8"):
                    msg = json.loads(line)
                    if msg.get("type") == "state":
                        update(msg)
                        watcher.see(msg, time.monotonic())
                    elif msg.get("type") == "denied":
                        problem = t("Passwort falsch", "Wrong password")
                    elif msg.get("type") == "ack" and msg["id"] in pending:
                        request, kind = pending.pop(msg["id"])
                        # Lock first, then answer: TouchDeck switches to the main page afterwards.
                        if msg["code"] == "ok":
                            start_pause(kind)
                        finish(request, msg["code"])
        except (OSError, ValueError):
            pass
        sock = None
        update(None, problem)
        watcher.see(None, time.monotonic())
        time.sleep(2)


def finish(request, code, *values):
    ok = code == "ok"
    text = t(*ANSWERS.get(code, (code, code))).format(*values)
    out({"type": "result", "requestId": request, "ok": ok, "message" if ok else "error": text})


def action(msg):
    global counter
    info = msg.get("info") or {}
    if not info.get("buttonId") or any(k.startswith("Event.") for k in (info.get("event") or {})):
        return finish(msg["requestId"], "events")
    text = " ".join(str((msg.get("params") or {}).get("text", "")).split())
    kind = {"chat": "chat", "command": "cmd"}.get(msg["id"])
    if not kind or not text:
        return finish(msg["requestId"], "empty")
    # Also applies if the page was opened some other way.
    left = remaining(msg["id"])
    if left:
        return finish(msg["requestId"], "pause", left)
    s = sock
    if s is None:
        return finish(msg["requestId"], "offline")
    counter += 1
    pending[counter] = (msg["requestId"], msg["id"])
    try:
        s.sendall(f"{counter} {kind} {text}\n".encode())
    except OSError:
        pending.pop(counter, None)
        finish(msg["requestId"], "offline")


def setup(settings):
    global DE
    config["host"] = str(settings.get("host") or "").strip() or "127.0.0.1"
    try:
        config["port"] = int(float(settings.get("port") or 34210))
    except ValueError:
        config["port"] = 34210
    try:
        config["pause"] = max(5, min(60, int(float(settings.get("pause") or 10))))
    except (ValueError, OverflowError):
        config["pause"] = 10
    config["password"] = str(settings.get("password") or "")
    lang = str(settings.get("language") or "").strip().lower()
    if lang not in ("de", "en"):
        env = os.environ.get("LC_ALL") or os.environ.get("LANG") or (locale.getlocale()[0] or "")
        lang = "de" if env.lower().startswith(("de", "german")) else "en"
    DE = lang == "de"


def main():
    for line in sys.stdin:
        msg = json.loads(line)
        if msg.get("type") == "start":
            setup(msg.get("settings") or {})
            for kind in paused:
                show_pause(kind)
            threading.Thread(target=connection, daemon=True).start()
        elif msg.get("type") == "action":
            action(msg)
        elif msg.get("type") == "stop":
            break


if __name__ == "__main__":
    main()
