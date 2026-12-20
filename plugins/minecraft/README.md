# Minecraft for TouchDeck

**English** · [Deutsch](README.de.md)

**Advanced TouchDeck plugin** for Minecraft 26.3 with NeoForge. Shows FPS, RAM, CPU, TPS, ping, durability
and more live on your buttons, with graphs, and sends chat messages and commands.

It needs the mod **TouchDeck Bridge for Minecraft**:
[source and guide](https://github.com/Marcel1853/TouchDeck_Bridge_Minecraft) ·
[download](https://github.com/Marcel1853/TouchDeck_Bridge_Minecraft/releases/latest)

![Main page with graphs for FPS, CPU and RAM](https://raw.githubusercontent.com/Marcel1853/TouchDeck_Bridge_Minecraft/main/docs/screenshots/main.png)

*Ready-made page with example values.*

## Setup

1. **Mod:** put `touchdeck_mc-….jar` into the `mods` folder of your Minecraft profile.
2. **Plugin:** switch on advanced mode in TouchDeck (*Plugins › Advanced*), then install **Minecraft** under
   *Plugins › Marketplace*.
3. **Pages:** on the plugin card, import **Minecraft (English)** or **Minecraft (Deutsch)**. Only the texts differ.
4. **Start Minecraft.** The status button turns green.

Requirements: TouchDeck 0.12 and Python 3.8 or newer. In use on Linux; Windows is untested.

## The ready-made pages

| Page | Content |
| --- | --- |
| Minecraft | status, server, players, time, session, TPS, ping; graphs for FPS, CPU and RAM |
| Performance | graphs for FPS, CPU, RAM, TPS, ping and players |
| Gear | held item, armor, free slots |
| Chat | ready-made messages – change the texts to your own |
| Commands | `/spawn`, `/home`, `/list`, `/help`, `/seed` – change them to what your server offers |

Colours: the status is green while connected, the clock turns blue at night. Red means TPS below 15, ping above
200 ms, durability at 15 % or less, or at most 2 free slots.

## Fair play

- After a chat message or a command, TouchDeck returns to the main page. The folder you used stays locked for
  10 seconds and counts down (plugin setting, 5 to 60 seconds). Chat and commands count separately.
- Chat and commands work by button press only, never from events.
- **Server owners** can switch off chat, commands and displays by installing the mod on the server:
  [guide](https://github.com/Marcel1853/TouchDeck_Bridge_Minecraft#for-server-owners).
- Every server has its own rules. If you are not sure, ask first.

## Triggers, events and values

**Triggers:** `connected`, `disconnected`, `joined` (`{Event.Server}`), `left`, `tool_low` and `armor_low`
(`{Event.Percent}`), `inventory_full`, `night` and `day` (`{Event.Day}`), `lag` (`{Event.TPS}`, below 15 TPS for 5 seconds).

**Ready-made events** (folder "Minecraft"): a short message on the deck for tool, armor, inventory, night and lag.
None of them switches the page. Turn off what you do not need.

**Actions:** `chat` and `command`, each with a text.

**Values** (folder "Minecraft"): `MC.status`, `MC.server`, `MC.players`, `MC.ping`, `MC.tps`, `MC.fps`, `MC.ram`,
`MC.cpu`, `MC.held`, `MC.armor`, `MC.slots`, `MC.clock`, `MC.session`, and `MC.chatPause` and `MC.commandPause`
(seconds left, 0 = free; the lock depends on them).

## Updates

When a plugin update brings new versions of the ready-made pages, TouchDeck asks on the plugin card:

- **Replace** swaps your imported Minecraft pages for the new ones. Your own changes to them are lost, so note
  your chat texts and commands first.
- **Import additionally** puts the new pages next to the old ones.
- **Keep** leaves everything as it is and does not ask again.

Values and ready-made events are **not** overwritten: existing ones stay, only new ones are added. If the notes of an
update say that values or events have changed, first delete the folder "Minecraft" under *Values* and under
*Events*, then replace the pages.

## Settings

| Setting | Default |
| --- | --- |
| Address, port, password | `127.0.0.1`, `34210`, empty – same as in the mod |
| Break after chat or command | 10 seconds |
| Language | `auto`, `de` or `en` |

Everything stays on your PC. To use TouchDeck on another PC, see the
[guide of the mod](https://github.com/Marcel1853/TouchDeck_Bridge_Minecraft#settings).

## Tests

```
python3 tests/test_plugin.py    # plugin against a fake mod: triggers, break, messages
python3 tools/make_files.py     # builds plugin.json and both page files
```

Written with AI (Claude by Anthropic). License: MIT.
