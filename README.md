# retro-mtg-card-lookup (`mtg`)

A single-file, zero-dependency Python 3 **Magic: The Gathering** card lookup terminal powered by Scryfall—purpose-built for **Kaypro II / 4 / 10 (80×24 monochrome ADM-3A) serial terminals** connected to a **Raspberry Pi Zero**.

```text
+====================================+ | Diabolic Intent                 {1}{B}
|             .-------.              | | Sorcery
|           .'         '.            | | --------------------------------------
|          /  ###   ###  \           | | As an additional cost to cast this
|          |  ###   ###  |           | | spell, sacrifice a creature.
|          |      ^      |           | | Search your library for a card, put
|           \    / \    /            | | that card into your hand, then
|            '-._   _.-'             | | shuffle.
|              | | | |               | |
|              '-'-'-'               | | "Gix pierced his disciples' minds and
|                                    | | savored their experiences as he took
|             [ BLACK ]              | | in their knowledge."
+====================================+ |
| ** COMMANDER STAPLE **    EDH #342 | |
+====================================+ |
ID:{B}  MV:2                      RARE |
EDH:OK  MOD:OK  LEG:OK  STD:--         |
-------------------------------------- |
BRO #89 [R]             $16.90/$17.34F |
Art: Dan Murayama Scott (2022)         |
Set: The Brothers' War                 |
[G]Card [S]rch [U]Rul [L]eg [R]and [=]Menu [Q]uit
```

## Features

### Built for Real Kaypro Serial Hardware
- **Strict 79×24 7-bit ASCII**: Caps every row at 79 columns (avoiding Kaypro/ADM-3A column-80 auto-wrap), strips trailing spaces to save serial baud bandwidth, buffers each frame into a single `stdout` write, and transliterates MTG Unicode (`—`, `•`, `−`, smart quotes, accents, `Æ`, `½`) to clean 7-bit ASCII.
- **ADM-3A native clear screen + UART drain**: Sends `Ctrl-Z` (`\x1a`), drains the Pi's serial UART (`termios.tcdrain()`), and pauses `250ms` (`--clear-delay`) so the Kaypro Z80 finishes clearing video RAM before row 1 arrives—eliminating dropped leading characters on line 1.
- **Pinned headers & stats with pagination**: Long oracle text, Planeswalkers, Sagas, and rulings automatically paginate (`n`/`p` or `-p N`) without ever pushing Power/Toughness, Loyalty, or Defense off-screen.

### CRT-Native Emblem & Commander Telemetry (Default)
- **Hand-crafted 7-bit ASCII emblems**: Custom emblems for White (Sun), Blue (Drop), Black (Skull), Red (Flame), Green (Tree), Artifact (Gear), Colorless (Diamond), Lands (Mountain Horizon), and an authentic clockwise **WUBRG Color-Pie Pentagram** for multicolor cards (highlighting active colors with Guild / Shard / Wedge / 5-Color labels).
- **Commander / Prestige Badge Box**: Highlights cards live using Scryfall's `edhrec_rank`, `game_changer`, `reserved`, and legality data (`!! EDH GAME CHANGER !!`, `*** EDH TOP 100 ***`, `** COMMANDER STAPLE **`, `* EDH POPULAR *`, `*** RESERVED LIST ***`, `!! BANNED IN EDH !!`).
- **Telemetry strip**: Color identity, mana value, `[CMDR]` commander-eligibility indicator, and compact `EDH / MOD / LEG / STD` legalities right on the main screen.
- **Three display styles**: Cycle with `a` or `--style emblem|photo|text` (supports optional `chafa` / `Pillow` photo ASCII art, or full-width 79-col text for 1200–2400 baud).

### Interactive Shell, `[=]` Junk Drawer & Party Mode
- **Interactive single-key TUI (`mtg`)**: Keeps Python warm on the Pi Zero between lookups with single-key navigation, numbered Scryfall search pickers, double-faced card flipping, official rulings, legalities/prices, and session history.
- **`[=]Menu` Junk Drawer (`=` or `m`)**: Keeps the card bottom bar clean while tucking Style, Invert Art, Party Mode, History, Welcome Screen, and Help into a crisp right-pane drawer.
- **Party Mode (`--party` or `!`)**: Attract mode that loops random cards (with optional Scryfall filters like `mtg --party "is:commander"`) until any key is pressed—press `Space` to skip immediately, or any other key to freeze and inspect the card on screen.

### Optimized for Raspberry Pi Zero (ARMv6)
- **Zero pip dependencies**: Pure Python 3 standard library (compatible with Python 3.7+ on Raspberry Pi OS Bullseye, Bookworm, and Trixie).
- **Persistent HTTPS keep-alive + gzip**: Reuses TLS connections across Scryfall requests to avoid repeated 400–700ms ARMv6 TLS handshakes.
- **Lazy imports**: Defers `ssl`, `http.client`, `gzip`, `unicodedata`, `termios`, and `PIL` so cached/offline lookups start fast.
- **Local disk cache & offline fallback** (`~/.cache/kaypro-mtg`): Caches card JSON, rulings, and optional rendered art, supports `--offline`, and falls back automatically to cached cards if the Pi loses Wi-Fi.

## Quick Install (Raspberry Pi Zero)

```bash
git clone https://github.com/<your-username>/retro-mtg-card-lookup.git
cd retro-mtg-card-lookup
./install.sh
```

`install.sh` installs `mtg` to `~/.local/bin/mtg` (or `/usr/local/bin/mtg` when run with `sudo`). No Python packages are required.

```bash
# Optional: only needed if you want --style photo ASCII card art
sudo apt update && sudo apt install -y chafa
```

## Usage

### Interactive Kaypro Shell (Recommended)

```bash
mtg                     # Start interactive session
mtg -i diabolic intent  # Look up a card and stay in interactive mode
```

| Key | Action |
| --- | --- |
| `g` or `/` | Fuzzy card name lookup |
| `s` | Full Scryfall search syntax (numbered picker) |
| `r` | Random card |
| `!` | Party Mode (auto-loops random cards until a key is pressed) |
| `=` or `m` | Toggle `[=]Menu` junk drawer |
| `f` | Flip double-faced card |
| `c` / `u` / `l` | Card oracle text / Official rulings / Legalities & prices |
| `n` / `p` | Next / previous page (`Space` / `b` also work) |
| `a` | Cycle style: `emblem` -> `photo` -> `text` |
| `i` | Invert ASCII photo art brightness (in `photo` style) |
| `h` / `w` / `?` | Session history / Main welcome screen / Help |
| `q` | Quit |

### One-Shot CLI & Party Mode

```bash
mtg diabolic intent               # Fuzzy lookup (Emblem + EDH Telemetry)
mtg -b delver of secrets          # Show back face of a double-faced card
mtg -p 2 questing beast           # Page 2 of a wordy card
mtg -u dark ritual                # Show official rulings
mtg -l black lotus                # Show format legalities & prices
mtg -s "c:r mv=1 t:instant"       # Scryfall search syntax
mtg -r "t:dragon"                 # Random Dragon
mtg --party                       # Party Mode: loop random cards until keypress
mtg --party "is:commander"        # Party Mode filtered to Commanders
mtg --party --party-delay 5 -i    # 5s Party Mode; press a key to inspect card
mtg --style photo sol ring        # Render card art via chafa/Pillow
mtg --no-art sol ring             # Fast full-width text mode (--style text)
mtg --offline bolt                # Local cache only (no network)
mtg --term ansi diabolic intent   # Test locally in a VT100/ANSI terminal
mtg --cache-info                  # Inspect disk cache usage
mtg --clear-cache                 # Clear local cache
```

## Printable MTG Card–Sized Cheat Sheet

Included in [`docs/`](docs/) is a double-sided **2.5" × 3.5" (63mm × 88mm)** quick-reference card sized to fit right inside a standard Magic card sleeve next to your Kaypro:

- **[docs/cheatsheet.html](docs/cheatsheet.html)** — Open in any browser and print at **100% scale** (includes a **Kaypro CRT Green / Ink-Saver B&W** toggle).
- **[docs/cheatsheet.png](docs/cheatsheet.png)** — Ready-to-print **300 DPI** front + back image.

![Kaypro MTG Card-Sized Cheat Sheet](docs/cheatsheet.png)

## Kaypro Serial Terminal Tips

- **Row 1 clear-screen timing**: Kaypro II/4/10 hardware and CP/M terminal software can take 100–200ms to clear video RAM after `\x1a` (Ctrl-Z). `mtg` drains the Pi's UART (`tcdrain`) and pauses `--clear-delay 0.25` (250ms) by default; tune up or down via `KAYPRO_MTG_CLEAR_DELAY` (e.g., `0.15` or `0.35`).
- **Baud rate**: At `9600` baud, an Emblem + Card frame paints in ~1.2s with zero image fetch delay. On `1200`–`2400` baud, use `--no-art` (or press `a` to cycle to `text`).
- **Backspace**: Interactive text prompts return the tty to cooked mode before reading input so your serial `stty erase ^H` setting works natively on a Kaypro keyboard.
- **Environment variables**:
  - `KAYPRO_MTG_TERM` — default terminal mode (`kaypro`, `ansi`, or `plain`)
  - `KAYPRO_MTG_STYLE` — default panel style (`emblem`, `photo`, or `text`)
  - `KAYPRO_MTG_CLEAR_DELAY` — seconds to pause after Kaypro `\x1a` clear (default `0.25`)
  - `KAYPRO_MTG_PARTY_DELAY` — seconds per card in Party Mode (default `8.0`)
  - `KAYPRO_MTG_CACHE` — override cache directory (default `~/.cache/kaypro-mtg`)

## Development & Tests

```bash
python3 -m unittest discover -s tests -v
```

## Attribution & License

- Card data, rulings, prices, and EDHREC rankings are provided by the [Scryfall API](https://scryfall.com/docs/api).
- This project is unofficial Fan Content permitted under the Wizards of the Coast Fan Content Policy and is not approved or endorsed by Wizards of the Coast. Portions of the materials used are property of Wizards of the Coast.
- Licensed under the [MIT License](LICENSE).
