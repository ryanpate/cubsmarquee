# Cubs LED Marquee

A real-time sports display system that projects Chicago Cubs baseball games, off-season content, and weather information onto a 96x48 pixel RGB LED matrix display running on a Raspberry Pi.

## Quick Start

```bash
# Run the scoreboard
sudo python3 main.py

# Or use the launch script (includes connectivity checks)
./launch_scoreboard.sh

# Start as a service
sudo systemctl start cubs-scoreboard
```

## Project Structure

### Core Application
| File | Purpose |
|------|---------|
| `main.py` | Entry point, orchestrates game cycles and mode switching |
| `scoreboard_manager.py` | LED matrix control, API integration, image/font loading |
| `game_state_handler.py` | Pre-game displays, standings, warmup, delay status |
| `live_game_handler.py` | Live game display with scores, bases, innings, batter info |
| `off_season_handler.py` | Off-season content rotation manager |
| `scoreboard_config.py` | Configuration constants (colors, positions, fonts) |
| `teams.py` | Team packs — MLB (Cubs, Cardinals), NFL (all 32 teams), NHL (all 32 teams) and college basketball (every Big Ten, SEC, ACC, Big 12 and Big East school, 79 packs): identity, colors, assets, content sources incl. news keywords |

### Content Displays
| File | Purpose |
|------|---------|
| `weather_display.py` | Open-Meteo weather with animated effects (rain, snow, clouds) |
| `bears_display.py` | NFL scores and game info. During a live game the score screen and a field position screen (48 yards around the ball at 2 px a yard; the team always attacks right) swap every 10 s; with no ball spot (halftime, kickoffs) the score screen holds. A team touchdown plays the end zone animation and a field goal the kick through the uprights |
| `nfl_scores_display.py` | League-wide NFL scoreboard: every game of the week from ESPN's scoreboard, scrolling bottom to top on black under a fixed week header, one pixel every 0.08 s and one pass per rotation (a 16-game week is about 35-45 s; rows with scores are 30 px, upcoming games 23 px). Crests are drawn at their native 20x20 and scores in the 9 px font, with the clock, kickoff or FINAL on the line beneath. Live games first, then upcoming, then finals. It replaced a paged version on a slate background that Ryan rejected on the panel (2026-12-26) |
| `nhl_display.py` | Hockey for one team: up-next card, live score (26 px crests against both edges, the period between the scores, the clock under them, and shots on goal as one full-width line with each count under its own crest), final with goals by period, division standings; plus `NHLScoresDisplay`, the league scroll, a subclass of the NFL one. The team is matched by ESPN team id, never abbreviation: Utah is `UTAH` in the team list and schedule but `UTA` on the scoreboard and standings (the crest is saved under both names). The scoreboard has no shots on goal, so they are the other goalie's saves plus the `goals` stat (not the score, which counts a shootout). It has no penalty data at all, so there is no power-play indicator. A game stays current for 12 hours after the puck drops so a late West Coast start is followed past midnight Central, and the live copy is fetched by the game's Eastern date |
| `ncaab_display.py` | College basketball: next game / live score / final, team rank card + AP Top 25, conference standings, news, facts |
| `pga_display.py` | PGA Tour leaderboard and golf facts |
| `holiday_display.py` | Holiday calendar (18 holidays, incl. Easter by calculation), title card + picture band with facts, and the code-drawn effects (snow, leaves, hearts, confetti, fireworks, twinkle). Silent on every other day |

### Services & Infrastructure
| File | Purpose |
|------|---------|
| `wifi_config_server.py` | Flask web admin panel at `cubsmarquee.local/admin` |
| `launch_scoreboard.sh` | Launch script with network checks and log rotation |
| `cubs-scoreboard.service` | Systemd service definition |
| `wifi-manager.service` | WiFi connectivity management service |
| `wifi-web-config.service` | Web admin panel service |
| `install_panel_v2.sh` | One-time per-Pi switch to a V2 (SM5368) panel: installs Waveshare's rgbmatrix build and sets `panel_version` |
| `auto_update.sh` | Nightly self-update from GitHub (4 AM via `marquee-update.timer`): pulls main, py_compile gate, syncs tracked files to `/home/pi/`, reboots |

### Data Files
| File | Purpose |
|------|---------|
| `cubs_facts.json` | 305+ Cubs trivia facts |
| `pga_facts.json` | PGA Tour facts and records |
| `illini_facts.json`, `kentucky_facts.json`, `purdue_facts.json`, ... | College basketball program facts, one `<slug>_facts.json` per pack (79 packs) |
| `holiday_facts.json` | Facts per holiday, keyed by the slugs in `holiday_display.HOLIDAYS` (uppercase ASCII, 100 characters max) |
| `/home/pi/config.json` | User configuration (API keys, toggles) |

### Assets
- `logos/` - MLB team logos (PNG format, sized for LED matrix)
- `logos/nhl/` - All 32 NHL logos, 20x20, named by ESPN scoreboard abbreviation (`dev/fetch_nhl_logos.py` regenerates them; it also writes the 26x26 set in `logos/nhl/26/` that the live game screen uses)
- `logos/ncaab/` - Every Division I men's basketball logo, 20x20, named by ESPN team id (`dev/fetch_ncaab_logos.py` regenerates them)
- `logos/airlines/` - Airline logos for the flight detail card, named by lowercase ICAO callsign prefix. Mainline icons are 28x28 from Soaring Symbols (`dev/fetch_airline_logos.py` regenerates them; it picks each airline's colour or dark-background variant). The rest (JetBlue, Alaska, Spirit, FedEx, UPS, British Airways and the regionals) are curated 20x20 files that the collection has no icon for. Any airline without a file gets a monogram badge
- `holidays/` - Holiday art, two PNGs per holiday with no lettering in them: `<slug>_card.png` (96x48) and `<slug>_band.png` (96x30). `dev/draw_holiday_art.py` drew the first drafts and **overwrites hand edits** when re-run (pass slugs to redraw only those). When touching up a picture, leave the right-hand column (x=95) as plain background: stars and fireworks are drawn only where a pixel matches that column's color in its row, which is how they stay behind the art
- `fonts/` - Bitmap fonts (BDF format) for LED display
- `*.png` - Weather icons (rain, snow, clouds, etc.)
- `W.gif` - Cubs win celebration animation

## Architecture

### Display Flow
```
main.py (CubsScoreboard)
├── Check if off-season (no games in 14 days)
│   └── OffSeasonHandler.display_off_season_content()
└── process_game_cycle():
    ├── Get Cubs schedule via MLB API
    └── Route by game status:
        ├── SCHEDULED → GameStateHandler.display_no_game()
        ├── WARMUP → GameStateHandler.display_warmup()
        ├── DELAYED/POSTPONED → GameStateHandler.display_delayed/postponed()
        ├── IN PROGRESS → LiveGameHandler.display_game_on()
        └── FINAL → LiveGameHandler.display_game_over()
```

### Off-Season Content Rotation
1. Weather display with animations (2 min)
2. Bears game info - if NFL season (3 min on a game day; the static next-game card is capped at 1 min, `GameConfig.NFL_NEXT_GAME_CARD_SECONDS`), then every NFL score of the week (one upward scroll, about 40 s)
3. Hockey game (2 min), then every NHL score of the day (one upward scroll) - if hockey season
4. College basketball game - if basketball season (2 min)
4. Bears news - if available (2 min)
5. College basketball rankings, then conference standings - if basketball season (1 min each)
6. PGA leaderboard - if golf season (3 min)
7. PGA facts/news - if golf season (2 min)
8. Custom message + Cubs facts (4 min)
9. Cubs news - if available (2 min)
10. College basketball news, then facts - if basketball season (2 min each)

On a holiday, a short holiday pass (8 s title card, then one fact scrolled all the way through; roughly 30-40 s) follows every screen in the rotation. It replaced a single 2-minute slot per rotation, which came round only every 40-50 minutes and was easy to miss on the day (2026-11-26). It only exists on the date itself.

## Development

### Dependencies
```
rgbmatrix       # LED matrix control (Raspberry Pi GPIO)
MLB-StatsAPI    # Official MLB statistics API
requests        # HTTP requests
pendulum        # Timezone-aware date/time
Pillow          # Image processing
Flask           # Web admin panel
feedparser      # RSS feed parsing
```

### Code Quality

**Type Hints**: All core modules use Python 3.9+ type hints with `from __future__ import annotations`.

**Configuration**: All magic numbers and constants are centralized in `scoreboard_config.py`:
- `DisplayConfig` - Matrix dimensions and hardware settings
- `TeamConfig` - Team IDs and league IDs
- `Colors` - All RGB color tuples (Cubs, Bears, PGA themes)
- `Positions` - Pixel positions for UI elements
- `Fonts` - Font paths and character widths
- `GameConfig` - Timing, intervals, and display durations

**Abstract Base Class**: `DisplayHandler` in `scoreboard_config.py` provides a base class for display handlers with common utility methods like `_draw_header_stripes()` and `_center_text_x()`.

**Logging**: Centralized logging via `logger.py` with:
- Rotating file handler (5MB max, 3 backups)
- Console output for debugging
- Module-specific loggers via `get_logger("module_name")`
- Log location: `/var/log/cubs-scoreboard/scoreboard.log` (or `./scoreboard.log` fallback)

**Graceful Shutdown**: Signal handlers for SIGTERM and SIGINT ensure display is cleared on exit:
```python
from main import is_shutdown_requested
# Check in loops: if is_shutdown_requested(): break
```

**Image Caching**: Large images (marquee.png) are cached in memory at startup via `_load_marquee_image()` to avoid repeated file I/O.

### Key Patterns
- **Manager Pattern**: `ScoreboardManager` provides central LED matrix control
- **Handler Pattern**: Specialized handlers (Game, OffSeason, Weather) contain domain logic
- **Double Buffering**: Canvas swapped on vsync for smooth animations
- **API Caching**: Configurable cache intervals in `GameConfig` (30-60 min default)
- **Type Aliases**: `RGBColor` and `Position` for clarity

### Display Configuration

All display constants are in `scoreboard_config.py`:
- Matrix: 96x48 pixels (`DisplayConfig.MATRIX_COLS`, `DisplayConfig.MATRIX_ROWS`)
- Scroll speed: `GameConfig.SCROLL_SPEED` (default 0.002s)
- Scroll distance: `GameConfig.SCROLL_PIXELS` (default 1 pixel)

### Panel hardware revisions

Both revisions are HUB75 on the same 16-pin ribbon. V2 panels select a row by
clocking a bit through an SM5368 shift register (A=clock, B=enable, C=data)
rather than putting a binary row number on A/B/C, and wire the LEDs BGR.
Driving a V2 panel with V1 settings gives horizontal banding and ghosting
while the software framebuffer renders clean.

`ScoreboardManager._apply_panel_options()` applies the V2 profile only when
config.json has `panel_version: "v2"`, so V1 Pis are unaffected. V2 also needs
Waveshare's rgbmatrix build (`install_panel_v2.sh`) — upstream rejects a
`row_address_type` above 4. Passing `--led-panel-type` the way the Waveshare
docs describe does nothing from Python: that flag is expanded by the C++
argument parser, which the bindings never call.

### Color Constants (in `Colors` class)
- Cubs Blue: `Colors.CUBS_BLUE` - `(0, 51, 102)`
- Yellow: `Colors.YELLOW` - `(255, 223, 0)`
- Bears Navy: `Colors.BEARS_NAVY` - `(11, 22, 42)`
- Bears Orange: `Colors.BEARS_ORANGE` - `(200, 56, 3)`
- PGA colors: `Colors.PGA_BLUE`, `Colors.PGA_NAVY`, `Colors.PGA_GOLD`, `Colors.PGA_GREEN`

## APIs Used

- **MLB Stats API** - Game schedules, scores, lineups, play-by-play
- **Open-Meteo API** - Temperature, forecasts, and ZIP geocoding (no API key). Its `current` block is forecast-model output, not an observation, so it can report overcast during a thunderstorm — the condition shown comes from NWS instead
- **NWS API** (`api.weather.gov`) - Observed condition from the nearest METAR station; a thunder scan over stations within 40 mi; and active thunderstorm/tornado *warnings* (not watches). US only, no API key, but requires a `User-Agent`
- **RainViewer** (`api.rainviewer.com`) - Radar reflectivity at the exact coordinates, the only source that sees what is falling on *this* roof. Free tier caps zoom at 7 (~940 m/pixel) and serves only the Universal Blue palette (scheme 2) whatever you ask for. Pixels are decoded to dBZ from RainViewer's published colour table, not guessed from hue: below 15 dBZ is translucent tan clear-air return (insects/dust — it blankets central Illinois at dusk), magenta is a hail core, snow is its own cyan→blue ramp. Only a ≥20 dBZ median over a ~5 km box counts as precipitation, so clear-air speckle cannot put rain on a partly cloudy sky (2026-09-27)

The current condition is resolved in order of how local the evidence is: Open-Meteo model → nearest station → radar overhead → thunder within 40 mi → active warning. Each step only overrides when it has an opinion, and every source falls back cleanly, so an outage anywhere cannot take weather off the display. Radar is skipped when the nearest station reports a cloudless sky (`CLR`/`SKC`): Rochester is ~30 mi from the KILX radar, and on clear days the bloom of birds and insects around it is coherent and above 20 dBZ, so no pixel filter can tell it from drizzle (2026-10-02).

**Why this is layered:** a station is still miles away. On 2026-08-15 a storm sat over Rochester while KSPI (10 mi west) reported "Cloudy" — its `VCTS` never reaches the NWS structured `presentWeather` field, so only radar (orange pixel overhead) and the 40-mile thunder scan (KIJX, KAAA) caught it. Do not "simplify" this back to a single source.
- **ESPN API** - Bears NFL scores, PGA Tour leaderboards, and college basketball (team schedule, single-game scoreboard, rankings, conference standings, team news). Three things about the college endpoints that are easy to get wrong: the NCAA tournament is a separate season type (`?seasontype=3`), so `_fetch_schedule()` merges two requests or the schedule ends on Selection Sunday; the league scoreboard lists only ranked/featured games by default, so a live game is fetched by id (`scoreboard/{event_id}`); and standings entries arrive unordered with every seed `0` until league play, so `parse_standings()` sorts them (conference record, then overall). The live basketball screen is drawn from ESPN's play-by-play (`sports.core.api.espn.com/.../plays`), not the scoreboard, and shown 30 seconds behind the real game with clock and score in step (`LIVE_DELAY_SECONDS`, `PlayTimeline` in `ncaab_display.py`). The scoreboard cannot drive a clock: its clock only moves on baskets and whistles and its last play arrives separately, about 11 s late. Each play-by-play entry has its own game clock and wallclock and arrives about 7 s after it happened (15 at worst), so 30 s back the next play is usually already known and the clock stops or restarts on time. The delay is the fix, not a side effect: simulated on 39 games there are about 5 backward steps a game at 30 s, 15 at 20 s and 40 at 12 s. New plays are fetched one per request (`?limit=1&page=N`) because ESPN caches the shared last page for 10 s. The timing leans on the Pi's own clock being right (NTP). With no play-by-play the screen falls back to the scoreboard's score and clock, undelayed and not ticking (2026-11-27)
- **RSS Feeds** - Cubs and Bears breaking news

## Configuration

User configuration stored at `/home/pi/config.json`:
- OpenWeather API key (optional - only the admin flight-address lookup uses it)
- Custom display message
- Feature toggles (Bears, PGA, news feeds)
- Weather location
- `team` — active team pack slug (`cubs` default, `cardinals`)
- `nfl_team` — active NFL team pack slug (`bears` default; every team has a pack, slug = nickname in lower case, e.g. `packers`, `49ers`, `commanders`; `buccaneers` shows as `Bucs`). Each pack names its `division`, which groups the admin picker (`teams.NFL_DIVISIONS`). The 29 packs added 2026-11-30 keep `news_keywords` to nickname, coach and stadium rather than a roster. Win GIFs come from `dev/generate_nfl_win_gifs.py`, which puts names of eight letters or more on two lines
- `nfl_teams`, `ncaab_teams` — optional lists that add more teams to a sport (e.g. `"ncaab_teams": ["illini", "kentucky"]`). `nfl_team` / `ncaab_team` stays the main team and always comes first; the rest follow in listed order (`teams.get_active_nfl_teams()` / `get_active_ncaab_teams()`). `OffSeasonHandler` builds one display per team: `bears_display` / `ncaab_display` are the main team, `more_bears_displays` / `more_ncaab_displays` the others. In the rotation every team in season gets each of the sport's screens in turn, so two teams roughly double that sport's share. When two of a sport's teams play at once the main team's game holds the screen and the other is shown once it ends; a lower-priority game already on screen gives way when the main team's starts (`show_live_nfl()` / `show_live_ncaab()`). Baseball is still one team
- `ncaab_team` — active college basketball pack slug (`illini` default). There is a pack for every Big Ten, SEC, ACC, Big 12 and Big East school; the slug is the school in lower case with underscores (`michigan_state`, `texas_am`, `st_johns`, `north_carolina`, `uconn`) and `teams.NCAAB_TEAMS` is the list. The admin groups the picker by each pack's `conference_name`. A pack's background should contrast with its own logo, which is why several are darker than the school's official shade and Rutgers and Ohio State sit on black and gray with a scarlet highlight; a red background or a true-red highlight switches losses to amber. Adding a school is one `NCAABTeamPack` in `teams.py` plus a facts JSON; the logo is already in `logos/ncaab/`
- `enable_nfl_scores` — the league-wide NFL scoreboard (default on). Rotation only: it never takes over the screen. Shown in football season even when `enable_bears` is off
- `nhl_team` — hockey pack slug (`blackhawks` default; slug = nickname in lower case with underscores, e.g. `blues`, `red_wings`, `golden_knights`, `mammoth` for Utah). One team only, unlike football and basketball. The hockey screens are near-black with the team colour in the header bar, so every crest reads; teams whose own colour is black or dark navy (Bruins, Kings, Penguins, Oilers, Kraken, Mammoth, Golden Knights) use their second colour for the bar, and a light bar gets black text
- `enable_nhl`, `enable_nhl_scores`, `enable_nhl_standings` — the hockey game screens, the league scroll and the division standings, all default on. Hockey season is read from the team's ESPN schedule (game within -3/+14 days; Oct–Jun month gate if ESPN is unreachable). A live game takes the whole screen like a basketball game does; `live_priority` decides what happens when another sport is live too
- `enable_ncaab`, `enable_ncaab_rankings`, `enable_ncaab_standings`, `enable_ncaab_news`, `enable_ncaab_facts` — the five college basketball screens, all default on. Basketball season is read from the team's ESPN schedule (game within -3/+14 days; Nov–Apr month gate if ESPN is unreachable). A live game takes the whole screen in `display_mode: auto` after the MLB season, and during the MLB season too (the NCAA tournament overlaps spring training and Opening Day); `live_priority` decides what happens when another sport is live at the same time
- `live_priority`, `live_turn_seconds` — which sport holds the screen when games are live at once (admin: "When games overlap"). `live_priority` is a rank per sport, 1 to 4: `{"mlb": 1, "nfl": 2, "ncaab": 2, "nhl": 2}` by default. The live sport with the best rank holds the screen; sports with the same rank take turns of `live_turn_seconds` (default 90, 30 to 600). One rule, `OffSeasonHandler.screen_holders()`, is used both after the MLB season (`display_mode: auto`; baseball is left out) and during it (`process_game_cycle()`; baseball counts from pre-game through the last out, delays included). A game holding the screen alone gives way within about 15 s when the holders change. The live baseball, warm-up and delay screens take a `yield_to` and return `True` when they step aside, and `route_by_status()` then returns instead of re-entering `process_game_cycle()`, so a game of 90-second turns does not nest a call per turn. With baseball ranked alone at the top (the default) a baseball game never asks ESPN about the other sports. Within one sport the main team's game still holds the screen. `no_games` mode does not take over for live games. The old `nfl_preempt_mlb` switch is gone: a config that still has it on, and no `live_priority`, reads as football 1st, baseball 2nd, the rest 3rd, and the key is dropped on the next admin save. In the rotation the NFL slot still drops to a scheduled card while an MLB game is in progress, unless football outranks or ties baseball
- Football season is detected from the ESPN schedule (game within -3/+14 days), not from a month range, so preseason counts like the regular season; when that schedule is unreachable the code falls back to `extended_month_gate()` (Aug–Feb) so a network blip cannot silently hide all NFL content
- `enable_holiday_facts` (default on), `scroll_speed_holiday_facts` — the holiday facts screen. It shows only on the holiday's own date (America/Chicago), one holiday per day: when two land together, Palm Sunday, Good Friday or Easter wins, so Good Friday never shares the screen with April Fools' or Earth Day. In `display_mode: auto` the rotation does not run before a game or on an off day, and about half the holidays fall in the season, so `GameStateHandler.display_no_game()` also runs one holiday pass per trip round its next-game / standings loop. A pass is the title card plus `GameConfig.HOLIDAY_FACTS_PER_PASS` facts (1), capped at `HOLIDAY_FACTS_DURATION` minutes (not in the `cycle_content` or spring-training paths, where the rotation follows anyway)
- `holiday_preview` — a holiday slug (e.g. `christmas`, `good_friday`); forces that holiday on whatever the date, for checking a screen on real hardware. Hand-set in config.json, not in the admin, and survives admin saves. Remove it when done
- `panel_version` — panel hardware revision (`v1` default, `v2`); set by `install_panel_v2.sh`
- `hardware_mapping` — matrix wiring revision (`regular` default = direct to GPIO; `adafruit-hat` / `adafruit-hat-pwm` for the Adafruit bonnet). Per-Pi, since the units are not wired alike; omit to keep `DisplayConfig.HARDWARE_MAPPING`
- `gpio_slowdown` — optional matrix timing override (Pi 5: 2, Pi 4/earlier: 4). Set the **lowest value that renders clean** — higher costs refresh. Measured: cubsmarquee (Pi 4, bonnet) is clean at **3**, ghosts at 2. Too low shows as ghosting/noisy pixels, and the threshold scales with CPU clock: curing that Pi's undervoltage took it from 600 MHz to 1800 and introduced ghosting that had never appeared before (2026-08-13)
- `limit_refresh_rate_hz` — optional cap that pins the refresh rate so interrupt jitter stops reading as flicker; set below the free-running rate (measure with `show_refresh_rate`). **A cap the Pi cannot sustain causes a flickering line across the panel** — it is not a harmless no-op (cubsmarquee, 2026-08-09). Leave unset unless measured.

Access admin panel at `http://cubsmarquee.local/admin` for GUI configuration.

## Logs

Logs stored at `/home/pi/scoreboard_logs/` with automatic rotation.

View live logs:
```bash
tail -f /home/pi/scoreboard_logs/scoreboard.log
```

## Common Commands

```bash
# Check service status
sudo systemctl status cubs-scoreboard

# Restart scoreboard
sudo systemctl restart cubs-scoreboard

# View logs
sudo journalctl -u cubs-scoreboard -f

# Run diagnostics
./diagnose_connectivity.sh

# Clean up old logs
./cleanup_logs.sh
```

## Testing

Run unit tests with pytest (mocks rgbmatrix for non-Pi environments):
```bash
pytest tests/ -v
```

Test coverage includes:
- Schedule parsing and doubleheader detection
- Score calculations and win/loss detection
- Time formatting and timezone handling
- Bears ESPN API parsing
- College basketball ESPN parsing (recorded payloads in `tests/data/ncaab_*.json`), season window, live takeover

Render every college basketball screen to PNG without a Pi: `python3 tools/render_ncaab_previews.py` (output in `ncaab_previews/`).

Render every hockey screen, and every team's header: `python3 tools/render_nhl_previews.py [team-slug]` (output in `nhl_previews/`).

Render the league-wide NFL scoreboard scroll as GIFs: `python3 tools/render_nfl_scores_previews.py` (output in `nfl_previews/league_scores/`).

Render every holiday card and band the same way: `python3 tools/render_holiday_previews.py` (output in `holiday_previews/`, including `contact_sheet.png`). Adding a holiday is a `_holiday(...)` row in `holiday_display.py`, two PNGs and a facts list; `tests/test_holiday_display.py` fails until all three exist.
- Configuration validation
- Off-season detection logic

Manual testing on Raspberry Pi hardware required for display verification.

## Build/Deploy

1. Install dependencies: `pip install -r requirements.txt`
2. Install rgbmatrix library (requires GPIO access)
3. Configure services: Install systemd unit files
4. Set API keys in `/home/pi/config.json` or via admin panel
5. Start services: `sudo systemctl start cubs-scoreboard`
