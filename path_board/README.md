# PATH Departure Board + Sprite Animator

A [MatrixPortal S3](https://www.adafruit.com/product/5778) driving a 64×64 RGB
LED panel. Shows live PATH departures for my home station with an animated
pixel character underneath.

The design goal: **the display code never knows what it's running on.** `app.run()`
receives a display and a data source and draws the same 64×64 board whether that
display is the real panel or a Pygame window on a laptop.

## Credit / upstream

This forks [`kitopang/matrix-portal`](https://github.com/kitopang/matrix-portal).
The `cityscape/`, `pixeldust/`, `pixeldust_clock/`, `sand_tetris/`, and
`spotify-album-cover/` directories are upstream's, left untouched so this fork
merges cleanly from `upstream/main`. Everything under `path_board/` is new.
Upstream ships no LICENSE, so this fork adds none.

## Hardware

| Thing | Value |
|---|---|
| Board | Adafruit MatrixPortal S3 (ESP32-S3, PSRAM) |
| Panel | Adafruit 4732 — 64×64, 3mm pitch, 1/32 scan |
| Runtime | CircuitPython 9.x |
| Bit depth | 4 to start; raise only if color looks bad and memory allows |

> **⚠️ E-line jumper.** A 64-**tall** panel needs the E address line. On the
> MatrixPortal S3 that's a solder jumper on the back — set it before expecting
> the bottom half of the board to light up. This is hardware, not code, but the
> layout math assumes 64 rows everywhere, never 64×32.

## Layout (64×64)

- **Rows 0–23** — departures. Two rows of text (`terminalio.FONT`), formatted
  `NWK-WTC  3m` with the minutes right-aligned. Stale data dims (palette swap).
- **Rows 24–63** — the character zone. A 32×32 sprite, centered, bottom-aligned
  above a few pixels of floor.

Zone boundaries are named constants in `ui/layout.py` — no magic numbers in the
renderers.

## Running the simulator (macOS / Linux)

```sh
python3 -m venv .env
source .env/bin/activate
pip install -r path_board/requirements-sim.txt
cd path_board
python sim.py
```

A window opens showing the 64×64 board scaled up 8×, driven entirely by
`data/fake.py` — no hardware, no network. Close the window to quit.

## Running on the board

Copy the contents of `path_board/` to the `CIRCUITPY` drive (so `code.py` is at
the drive root), add a `settings.toml` (see `settings.toml.example`), and drop
your character art into `sprites/`. The board runs `code.py`, which builds the
hardware display + live data source and calls the same `app.run()`.

## Configuration

`settings.toml` (gitignored — copy `settings.toml.example`):

- `CIRCUITPY_WIFI_SSID` / `CIRCUITPY_WIFI_PASSWORD` — Wi-Fi.
- `PROXY_URL` — the departures proxy (returns the JSON in the example file).
- `STATION` — `NWK` or `HAR`. Never hardcoded.
- `POLL_SECONDS` — optional fetch interval (default 30).

## Sprites

Character art is **not** committed — `sprites/` is gitignored. `sprites_example/`
ships original placeholder sheets so a fresh clone runs. The loader prefers
`sprites/`, falls back to `sprites_example/`, and never crashes on a missing or
malformed sheet. See `sprites_example/sprites.json` for the manifest format.

## Layout of the code

```
path_board/
  code.py              device entrypoint  — hardware display + live source
  sim.py               laptop entrypoint  — pygame display + fake source
  app.py               run(display, source) — the shared app loop
  hal/                 display backends + backend-agnostic helpers
  data/                source abstraction: fake (offline) + live (proxy)
  ui/                  layout, departures renderer, sprite animator, palette
  sprites_example/     committed placeholder art + manifest
```
