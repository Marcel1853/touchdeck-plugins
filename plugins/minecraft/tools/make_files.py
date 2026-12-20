#!/usr/bin/env python3
"""Builds plugin.json and the ready-made pages (German and English)."""
import json, os, zipfile

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def both(de, en):
    return {"de": de, "en": en}


LIVES = [("status", "Status", "Status"), ("server", "Server", "Server"), ("players", "Spieler online", "Players online"),
         ("ping", "Ping", "Ping"), ("tps", "Server-TPS", "Server TPS"), ("fps", "FPS", "FPS"),
         ("ram", "RAM", "RAM"), ("cpu", "CPU", "CPU"), ("held", "Werkzeug", "Held item"),
         ("armor", "Rüstung", "Armor"), ("slots", "Freie Plätze", "Free slots"),
         ("clock", "Tag und Uhrzeit", "Day and time"), ("session", "Spielzeit", "Session")]
PAUSES = [("chatPause", "Pause: Chat", "Break: chat"), ("commandPause", "Pause: Befehle", "Break: commands")]
# Triggers: id, icon, German, English.
TRIGGERS = [("connected", "🔌", "Minecraft verbunden", "Minecraft connected"),
            ("disconnected", "⛔", "Minecraft getrennt oder beendet", "Minecraft disconnected or closed"),
            ("joined", "🚪", "Welt oder Server betreten", "Joined a world or server"),
            ("left", "👋", "Welt oder Server verlassen", "Left a world or server"),
            ("tool_low", "⛏️", "Werkzeug fast kaputt (15 % oder weniger)", "Held item almost broken (15 % or less)"),
            ("armor_low", "🛡️", "Rüstung fast kaputt (15 % oder weniger)", "Armor almost broken (15 % or less)"),
            ("inventory_full", "🎒", "Inventar voll", "Inventory full"),
            ("night", "🌙", "Es wird Nacht", "Night begins"), ("day", "☀️", "Es wird Tag", "Day begins"),
            ("lag", "🐌", "Server ruckelt (unter 15 TPS seit 5 Sekunden)", "Server lags (below 15 TPS for 5 seconds)")]
# Ready-made events, only messages on the deck: trigger, cooldown in seconds, text.
EVENTS = [("tool_low", 60, "⛏️ Werkzeug fast kaputt: {Event.Prozent} %", "⛏️ Held item almost broken: {Event.Percent} %"),
          ("armor_low", 60, "🛡️ Rüstung fast kaputt: {Event.Prozent} %", "🛡️ Armor almost broken: {Event.Percent} %"),
          ("inventory_full", 60, "🎒 Inventar ist voll", "🎒 Inventory is full"),
          ("night", 0, "🌙 Es wird Nacht", "🌙 Night begins"),
          ("lag", 120, "🐌 Server ruckelt: {Event.TPS} TPS", "🐌 Server lags: {Event.TPS} TPS")]
ICONS = dict(zip([l[0] for l in LIVES], "🟢 🌍 👥 📶 ⏱️ 🎞️ 🧠 ⚙️ ⛏️ 🛡️ 🎒 📅 ⌛".split()))


def field(key, de, en, type_="text", default=""):
    return {"key": key, "label": both(de, en), "type": type_, "default": default}


def manifest():
    def act(i, de, en, icon):
        return {"id": i, "label": both(de, en), "icon": icon, "fields": [field("text", "Text", "Text")]}
    return {"id": "minecraft", "name": "Minecraft", "version": "0.5.0", "author": "Marcel1853", "license": "MIT",
            "platforms": ["linux", "windows"],
            "description": both("Minecraft-Status, Chat und Befehle. Braucht die Mod TouchDeck Bridge. Fairplay.",
                                "Minecraft status, chat and commands. Needs the TouchDeck Bridge mod. Fair play."),
            "native": {"command": ["python3", "plugin.py"]},
            "settings": [field("host", "Adresse von Minecraft", "Minecraft address", default="127.0.0.1"),
                         field("port", "Port", "Port", "number", 34210),
                         field("password", "Passwort (wie in der Mod)", "Password (as in the mod)", "password"),
                         field("pause", "Pause nach Chat oder Befehl (5–60 Sekunden)",
                               "Break after chat or command (5–60 seconds)", "number", 10),
                         field("language", "Sprache: auto, de oder en", "Language: auto, de or en", default="auto")],
            "actions": [act("chat", "Chat-Nachricht senden", "Send chat message", "💬"),
                        act("command", "Befehl senden", "Send command", "⌨️")],
            "lives": [{"id": i, "label": both(de, en)} for i, de, en in LIVES + PAUSES],
            "triggers": [{"id": i, "label": both(de, en), "icon": icon, "fields": []} for i, icon, de, en in TRIGGERS]}


# Graphs: kind, colour, lower and upper limit (None = automatic).
GRAPHS = {"fps": ("area", "#7ddf64", 0, None), "cpu": ("area", "#5aa9e6", 0, 100), "ram": ("area", "#b48cf2", 0, 100),
          "tps": ("line", "#ffd166", 0, 20), "ping": ("bars", "#4dd0c4", 0, None), "players": ("line", "#f49ac1", 0, None)}
BARS = ("held", "armor")
PANEL, NAV = "#20291d", "#3a3f4b"
WARN, GOOD, NIGHT = "#b03a2e", "#2f7d4f", "#26315e"


def profile(lang):
    n = [0]
    L = lambda de, en: de if lang == "de" else en
    labels = {key: L(de, en) for key, de, en in LIVES}

    def button(row, col, title, actions=(), icon="", live=None, color="#2b2f3a", rows=1, cols=1, size=13, **look):
        n[0] += 1
        b = {"id": f"b_mc_{n[0]}", "row": row, "col": col, "rowSpan": rows, "colSpan": cols, "title": title,
             "icon": {"type": "emoji", "value": icon}, "color": color, "titlePos": "bottom", "fontSize": size,
             "mode": "press" if actions else "display", "actions": list(actions), "holdActions": [],
             "releaseActions": [], "doubleActions": [], "holdRepeat": 0, "events": [], **look}
        if live:
            b["live"] = {"source": f"plugin:minecraft:{live}", "command": "", "variable": "", "bar": live in BARS}
        return b

    def act(type_, **params):
        return {"id": "", "type": type_, "enabled": True, "params": params}

    def folder(row, col, title, pid, icon="📁", pause=None):
        """pause: locked and showing the time left while this value is not 0."""
        look = {"requires": {"button": "", "variable": f"MC.{pause}", "equals": "0", "reset": False}} if pause else {}
        return button(row, col, title, [act("go_page", page=pid)], icon, live=pause, color=NAV, **look)

    def back():
        return button(0, 0, L("Zurück", "Back"), [act("go_page", page="__back")], "⬅️", color=NAV)

    def tile(row, col, key, rows=1, cols=1, size=13):
        """Display without history; "on" means connected, night or warning (see plugin.py)."""
        look = {"colorOn": {"status": GOOD, "clock": NIGHT}.get(key, WARN)}
        if key == "clock":
            look["iconOn"] = {"type": "emoji", "value": "🌙"}
        if key == "status":
            look["iconOn"] = {"type": "emoji", "value": "🟢"}
        icon = {"clock": "☀️", "status": "🔴"}.get(key, ICONS[key])
        return button(row, col, labels[key], icon=icon, live=key, color=PANEL, rows=rows, cols=cols, size=size, **look)

    def graph(row, col, key, rows=2, cols=2):
        b = tile(row, col, key, rows, cols, 14)
        kind, color, low, high = GRAPHS[key]
        b["live"].update(graph=kind, graphPoints=60, graphInterval=2, graphMin=low, graphMax=high,
                         graphColor=color, graphAlign="left", series=[])
        return b

    def page(pid, name, buttons, rows=4, cols=4):
        return {"id": pid, "name": name, "rows": rows, "cols": cols, "layout": "grid", "folder": "Minecraft",
                "background": "#14180f", "ratioW": 16, "ratioH": 10, "colSizes": [], "rowSizes": [],
                "buttons": buttons, "events": []}

    main = [tile(0, 0, "status"), tile(0, 1, "server", cols=2, size=18), tile(0, 3, "players"), tile(0, 4, "clock"), tile(0, 5, "session"),
            graph(1, 0, "fps"), graph(1, 2, "cpu"), graph(1, 4, "ram"),
            tile(3, 0, "tps"), tile(3, 1, "ping"),
            folder(3, 2, L("Leistung", "Performance"), "p_mc_perf", "📈"),
            folder(3, 3, L("Ausrüstung", "Gear"), "p_mc_gear", "🎒"),
            folder(3, 4, "Chat", "p_mc_chat", "💬", "chatPause"), folder(3, 5, L("Befehle", "Commands"), "p_mc_cmd", "⌨️", "commandPause")]
    perf = [back(), tile(0, 1, "status"), tile(0, 2, "server", cols=2, size=18), tile(0, 4, "clock"), tile(0, 5, "session"),
            graph(1, 0, "fps"), graph(1, 2, "cpu"), graph(1, 4, "ram"),
            graph(3, 0, "tps"), graph(3, 2, "ping"), graph(3, 4, "players")]
    gear = [back(), tile(0, 1, "status"), tile(0, 2, "server", cols=2, size=14), tile(0, 4, "clock"), tile(0, 5, "session"),
            tile(1, 0, "held", 2, 2), tile(1, 2, "armor", 2, 2), tile(1, 4, "slots", 2, 2)]

    def sub(pid, name, kind, entries, icon):
        items = [button((i + 1) // 4, (i + 1) % 4, text,
                        [act(f"plugin:minecraft:{kind}", text=text), act("go_page", page="p_mc")], icon)
                 for i, text in enumerate(entries)]
        return page(pid, name, [back()] + items)

    pages = [page("p_mc", "Minecraft", main, cols=6),
             page("p_mc_perf", L("Minecraft › Leistung", "Minecraft › Performance"), perf, rows=5, cols=6),
             page("p_mc_gear", L("Minecraft › Ausrüstung", "Minecraft › Gear"), gear, rows=3, cols=6),
             sub("p_mc_chat", "Minecraft › Chat", "chat",
                 L(["Hallo!", "gg", "Danke!", "Bin kurz weg", "Bin wieder da", "Gute Nacht!", "Ja", "Nein"],
                   ["Hello!", "gg", "Thanks!", "brb", "Back again", "Good night!", "Yes", "No"]), "💬"),
             sub("p_mc_cmd", L("Minecraft › Befehle", "Minecraft › Commands"), "command",
                 ["/spawn", "/home", "/list", "/help", "/seed"], "⌨️")]
    # Own folder under "Values", so they stay together and can be deleted together.
    values = {f"MC.{key}": {"default": "–", "description": f"{label} (Plugin Minecraft)", "folder": "Minecraft",
                            "resetOnStart": True} for key, label in labels.items()}
    for key, de, en in PAUSES:
        values[f"MC.{key}"] = {"default": "0", "folder": "Minecraft", "resetOnStart": True,
                               "description": L(f"{de}, Restzeit in Sekunden, 0 = frei (Plugin Minecraft)",
                                                f"{en}, seconds left, 0 = free (Minecraft plugin)")}
    names = {i: L(de, en) for i, _, de, en in TRIGGERS}
    events = [{"id": f"ev_mc_{i}", "name": f"Minecraft: {names[i]} → {L('Meldung', 'message')}", "folder": "Minecraft",
               "enabled": True, "trigger": {"type": f"plugin:minecraft:{i}", "params": {}}, "cooldown": cooldown,
               "actions": [act("notify", title=L(de, en), body="", target="deck")]} for i, cooldown, de, en in EVENTS]
    return {"format": "touchdeck-profile", "formatVersion": 1, "app": "0.12.0", "name": "Minecraft",
            "pages": pages, "flows": [], "events": events, "values": values, "images": {}}


def write():
    with open(os.path.join(HERE, "plugin.json"), "w", encoding="utf-8") as f:
        json.dump(manifest(), f, ensure_ascii=False, indent=2)
    for lang, name in (("de", "Minecraft (Deutsch)"), ("en", "Minecraft (English)")):
        with zipfile.ZipFile(os.path.join(HERE, name + ".tdprofile"), "w", zipfile.ZIP_DEFLATED) as z:
            # Fixed date: same content gives the same file, otherwise TouchDeck reports changed pages.
            info = zipfile.ZipInfo("profile.json")
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, json.dumps(profile(lang), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    write()
