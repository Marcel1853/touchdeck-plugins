# Minecraft für TouchDeck

[English](README.md) · **Deutsch**

**Erweitertes TouchDeck-Plugin** für Minecraft 26.3 mit NeoForge. Zeigt FPS, RAM, CPU, TPS, Ping, Haltbarkeit
und mehr live auf deinen Buttons, mit Graphen, und sendet Chat-Nachrichten und Befehle.

Es braucht die Mod **TouchDeck Bridge für Minecraft**:
[Quelltext und Anleitung](https://github.com/Marcel1853/TouchDeck_Bridge_Minecraft/blob/main/README.de.md) ·
[Download](https://github.com/Marcel1853/TouchDeck_Bridge_Minecraft/releases/latest)

![Hauptseite mit Graphen für FPS, CPU und RAM](https://raw.githubusercontent.com/Marcel1853/TouchDeck_Bridge_Minecraft/main/docs/screenshots/main.png)

*Fertige Seite (englische Fassung) mit Beispielwerten.*

## Einrichtung

1. **Mod:** `touchdeck_mc-….jar` in den `mods`-Ordner deines Minecraft-Profils legen.
2. **Plugin:** in TouchDeck den erweiterten Modus einschalten (*Plugins › Erweitert*), dann unter
   *Plugins › Marktplatz* **Minecraft** installieren.
3. **Seiten:** auf der Plugin-Karte **Minecraft (Deutsch)** oder **Minecraft (English)** importieren. Nur die Texte sind anders.
4. **Minecraft starten.** Der Status-Button wird grün.

Voraussetzungen: TouchDeck 0.12 und Python 3.8 oder neuer. Benutzt unter Linux; Windows ist ungetestet.

## Die fertigen Seiten

| Seite | Inhalt |
| --- | --- |
| Minecraft | Status, Server, Spieler, Uhrzeit, Spielzeit, TPS, Ping; Graphen für FPS, CPU und RAM |
| Leistung | Graphen für FPS, CPU, RAM, TPS, Ping und Spieler |
| Ausrüstung | Werkzeug, Rüstung, freie Plätze |
| Chat | fertige Nachrichten – ändere die Texte, wie du willst |
| Befehle | `/spawn`, `/home`, `/list`, `/help`, `/seed` – passe sie an deinen Server an |

Farben: Der Status ist grün, solange die Verbindung steht, die Uhr wird nachts blau. Rot heißt: TPS unter 15, Ping
über 200 ms, Haltbarkeit höchstens 15 % oder höchstens 2 freie Plätze.

## Fairplay

- Nach einer Chat-Nachricht oder einem Befehl geht TouchDeck zurück zur Hauptseite. Der benutzte Ordner bleibt
  10 Sekunden gesperrt und zählt herunter (Plugin-Einstellung, 5 bis 60 Sekunden). Chat und Befehle zählen getrennt.
- Chat und Befehle gehen nur per Tastendruck, nie aus Events.
- **Server-Betreiber** können Chat, Befehle und Anzeigen abschalten, indem sie die Mod auf dem Server installieren:
  [Anleitung](https://github.com/Marcel1853/TouchDeck_Bridge_Minecraft/blob/main/README.de.md#für-server-betreiber).
- Jeder Server hat eigene Regeln. Wenn du nicht sicher bist, frag vorher nach.

## Auslöser, Events und Werte

**Auslöser:** `connected`, `disconnected`, `joined` (`{Event.Server}`), `left`, `tool_low` und `armor_low`
(`{Event.Prozent}`), `inventory_full`, `night` und `day` (`{Event.Tag}`), `lag` (`{Event.TPS}`, 5 Sekunden unter 15 TPS).

**Fertige Events** (Ordner „Minecraft“): eine kurze Meldung auf dem Deck für Werkzeug, Rüstung, Inventar, Nacht und
Ruckeln. Keins wechselt die Seite. Was du nicht brauchst, schaltest du aus.

**Aktionen:** `chat` und `command`, jeweils mit einem Text.

**Werte** (Ordner „Minecraft“): `MC.status`, `MC.server`, `MC.players`, `MC.ping`, `MC.tps`, `MC.fps`, `MC.ram`,
`MC.cpu`, `MC.held`, `MC.armor`, `MC.slots`, `MC.clock`, `MC.session` sowie `MC.chatPause` und `MC.commandPause`
(Restzeit in Sekunden, 0 = frei; daran hängt die Sperre).

## Updates

Bringt ein Plugin-Update neue Fassungen der fertigen Seiten mit, fragt TouchDeck auf der Plugin-Karte nach:

- **Ersetzen** tauscht deine importierten Minecraft-Seiten gegen die neuen. Eigene Änderungen daran gehen verloren,
  also schreib dir vorher deine Chat-Texte und Befehle ab.
- **Zusätzlich importieren** legt die neuen Seiten neben die alten.
- **Behalten** lässt alles, wie es ist, und fragt nicht wieder.

Werte und fertige Events werden dabei **nicht** überschrieben: Vorhandene bleiben, nur neue kommen dazu. Steht in den
Änderungen eines Updates, dass sich Werte oder Events geändert haben, lösche vorher den Ordner „Minecraft“ unter
*Werte* und unter *Events*, dann ersetze die Seiten.

## Einstellungen

| Einstellung | Standard |
| --- | --- |
| Adresse, Port, Passwort | `127.0.0.1`, `34210`, leer – wie in der Mod |
| Pause nach Chat oder Befehl | 10 Sekunden |
| Sprache | `auto`, `de` oder `en` |

Alles bleibt auf deinem PC. Für TouchDeck auf einem anderen PC siehe die
[Anleitung der Mod](https://github.com/Marcel1853/TouchDeck_Bridge_Minecraft/blob/main/README.de.md#einstellungen).

## Tests

```
python3 tests/test_plugin.py    # Plugin gegen eine nachgestellte Mod: Auslöser, Pause, Nachrichten
python3 tools/make_files.py     # erzeugt plugin.json und beide Seitendateien
```

Mit KI geschrieben (Claude von Anthropic). Lizenz: MIT.
