#!/usr/bin/env python3
"""Tests the plugin against a fake mod: triggers, fair play break and displays. Needs neither game nor TouchDeck."""
import json
import os
import queue
import socket
import subprocess
import sys
import threading
import time

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import plugin  # noqa: E402

GAME = {"type": "state", "inGame": True, "server": "S", "day": 3, "time": 6000, "session": 0, "tps": 20, "held": 80,
        "armor": -1, "freeSlots": 9}


def test_triggers():
    fired = []
    watcher = plugin.Watcher(lambda name, data: fired.append(name))

    def see(now=0, off=False, **changes):
        fired.clear()
        watcher.see(None if off else {**GAME, **changes}, now)
        return list(fired)

    assert see(off=True) == []
    assert see(inGame=False) == ["connected"]
    assert see(time=15000) == ["joined"]  # no night message right after joining
    assert see() == ["day"]
    assert see(time=13000) == ["night"]
    night = {"time": 14000}
    assert see(**night, held=15) == ["tool_low"]
    assert see(**night, held=17) == [] and see(**night, held=14) == []  # no flapping
    assert see(**night) == [] and see(**night, held=5) == ["tool_low"]
    assert see(**night, held=-1, armor=3) == ["armor_low"]
    assert see(**night, freeSlots=0) == ["inventory_full"]
    assert see(**night, freeSlots=1) == [] and see(**night, freeSlots=0) == []
    assert see(10, **night, tps=9) == [] and see(14, **night, tps=9) == []
    assert see(15, **night, tps=9) == ["lag"] and see(30, **night, tps=9) == []
    assert see(off=True) == ["left", "disconnected"] and see(off=True) == []


def test_break():
    """After a sent command, commands are locked for the break, chat is not."""
    server = socket.create_server(("127.0.0.1", 0))
    received, codes = [], iter(["cooldown", "ok", "ok", "ok"])

    def mod():
        client, _ = server.accept()
        lines = client.makefile()
        assert lines.readline().startswith("TDMC 2")
        client.sendall((json.dumps(GAME) + "\n").encode())
        for line in lines:
            received.append(line.strip())
            client.sendall((json.dumps({"type": "ack", "id": int(line.split()[0]), "code": next(codes)}) + "\n").encode())

    threading.Thread(target=mod, daemon=True).start()
    proc = subprocess.Popen([sys.executable, "-B", "plugin.py"], cwd=HERE, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            text=True, encoding="utf-8")
    messages, log = queue.Queue(), []
    threading.Thread(target=lambda: [messages.put(json.loads(line)) for line in proc.stdout], daemon=True).start()

    def send(msg):
        proc.stdin.write(json.dumps(msg) + "\n")
        proc.stdin.flush()

    def until(match):
        while True:
            log.append(messages.get(timeout=12))
            if match(log[-1]):
                return log[-1]

    def value(name, want):
        return lambda m: m.get("type") == "setValue" and m["name"] == name and m["value"] == want

    def press(kind, request, info=None):
        send({"type": "action", "id": kind, "requestId": request, "params": {"text": "x"}, "info": info or {"buttonId": "b"}})
        return until(lambda m: m.get("type") == "result" and m["requestId"] == request)

    try:
        # A break below the minimum becomes 5 seconds.
        send({"type": "start", "settings": {"port": server.getsockname()[1], "language": "en", "pause": "1"}})
        until(value("MC.status", "In game"))
        assert not press("chat", "event", {"event": {"Event.X": 1}})["ok"]  # never from events
        assert not press("command", "refused")["ok"]  # refused by the mod: no break
        before = len(log)
        assert press("command", "sent")["ok"]
        start = time.monotonic()
        assert any(value("MC.commandPause", "5")(m) for m in log[before:]), "lock must come before the answer"
        assert "5 s left" in press("command", "locked")["error"]
        assert press("chat", "chat")["ok"]
        until(value("MC.commandPause", "0"))
        assert 4.8 < time.monotonic() - start < 6
        assert press("command", "again")["ok"]
        assert len(received) == 4, received
    finally:
        proc.kill()


if __name__ == "__main__":
    test_triggers()
    test_break()
    print("ok")
