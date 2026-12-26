"""League-wide NFL scoreboard: every game of the week, scrolling upward"""

from __future__ import annotations

import time
from typing import TYPE_CHECKING, Any

import pendulum
from PIL import Image

from bears_display import is_shutdown_requested
from retry import retry_http_request
from scoreboard_config import Colors, Fonts, RGBColor

if TYPE_CHECKING:
    from scoreboard_manager import ScoreboardManager

SCOREBOARD_URL = (
    'https://site.api.espn.com/apis/site/v2/sports/football/nfl/scoreboard')
TIMEZONE = 'America/Chicago'

SCROLL_SECONDS = 0.08   # one pixel a frame, about 12 px a second

BLACK: RGBColor = (0, 0, 0)
WHITE: RGBColor = Colors.WHITE
GRAY: RGBColor = (130, 130, 130)
LIVE: RGBColor = Colors.YELLOW
DIVIDER: RGBColor = (40, 40, 40)

PANEL_WIDTH, PANEL_HEIGHT = 96, 48
HEADER_HEIGHT = 7
WINDOW_HEIGHT = PANEL_HEIGHT - HEADER_HEIGHT
LOGO_SIZE = 20          # the crest files' own size; resampling softens them
SCORED_ROW_HEIGHT = 30  # crests and scores, the clock beneath, a divider
UPCOMING_ROW_HEIGHT = 23  # crests with the kickoff between, a divider

_STATE_ORDER = {'in': 0, 'pre': 1, 'post': 2}


def _status(status: dict, kickoff: str) -> str:
    """The line under (or, before kickoff, between) the two teams"""
    kind = status.get('type') or {}
    state, name = kind.get('state'), kind.get('name') or ''
    period = status.get('period') or 0
    clock = status.get('displayClock') or ''
    if state == 'pre':
        local = pendulum.parse(kickoff).in_timezone(TIMEZONE)
        return f"{local.format('ddd').upper()} {local.format('h:mm')}"
    if state == 'post':
        if name != 'STATUS_FINAL':
            return 'PPD'
        return 'F/OT' if period > 4 else 'FINAL'
    if name == 'STATUS_HALFTIME':
        return 'HALF'
    if name == 'STATUS_END_PERIOD':
        return f'END Q{period}'
    if period > 4:
        return f'OT {clock}'
    return f'Q{period} {clock}'


def _score(competitor: dict) -> int | None:
    try:
        return int(competitor.get('score'))
    except (TypeError, ValueError):
        return None


def parse_scoreboard(payload: dict, status_text=_status
                     ) -> list[dict[str, Any]]:
    """Games from ESPN's scoreboard: live first, then upcoming, then
    finals, each group in kickoff order. `status_text` turns a game's
    status into its line of text, so another league can supply its own."""
    games = []
    for event in payload.get('events', []):
        competition = (event.get('competitions') or [{}])[0]
        sides = {c.get('homeAway'): c
                 for c in competition.get('competitors', [])}
        if 'home' not in sides or 'away' not in sides:
            continue
        status = competition.get('status') or {}
        kind = status.get('type') or {}
        state = kind.get('state')
        played = state == 'in' or kind.get('name') == 'STATUS_FINAL'
        games.append({
            'away': sides['away']['team']['abbreviation'],
            'home': sides['home']['team']['abbreviation'],
            'away_score': _score(sides['away']) if played else None,
            'home_score': _score(sides['home']) if played else None,
            'state': state,
            'status': status_text(status, event.get('date', '')),
            'kickoff': event.get('date', ''),
        })
    games.sort(key=lambda g: (_STATE_ORDER.get(g['state'], 3), g['kickoff']))
    for game in games:
        del game['kickoff']
    return games


def week_label(payload: dict) -> str:
    season_type = (payload.get('season') or {}).get('type')
    week = (payload.get('week') or {}).get('number')
    if season_type == 1:
        return 'NFL PRESEASON'
    if season_type == 3:
        return 'NFL PLAYOFFS'
    if season_type == 2 and week:
        return f'NFL WEEK {week}'
    return 'NFL SCORES'


def row_height(game: dict) -> int:
    if game['away_score'] is None:
        return UPCOMING_ROW_HEIGHT
    return SCORED_ROW_HEIGHT


class NFLScoresDisplay:
    """One pass through every NFL game of the week, scrolling upward.
    Another league's scoreboard is a subclass that changes the four
    things below."""

    URL = SCOREBOARD_URL
    LOGO_DIR = './logos/nfl'

    def _games(self, payload: dict) -> list[dict[str, Any]]:
        return parse_scoreboard(payload)

    def _title(self, payload: dict) -> str:
        return week_label(payload)

    def __init__(self, scoreboard_manager: ScoreboardManager) -> None:
        self.manager = scoreboard_manager
        self._logo_cache: dict[str, Image.Image | None] = {}

    def _fetch(self) -> dict | None:
        try:
            return retry_http_request(self.URL, timeout=10).json()
        except Exception as e:
            print(f'Error fetching scoreboard {self.URL}: {e}')
            return None

    def display_scores(self) -> bool:
        """Scroll every game up the panel once. Returns False (drawing
        nothing) when the scoreboard is unreachable or the week has no
        games."""
        payload = self._fetch()
        if not payload:
            return False
        games = self._games(payload)
        if not games:
            return False
        title = self._title(payload)
        total = sum(row_height(game) for game in games)
        try:
            # From the first game entering at the bottom edge until the
            # last has left under the header
            for top in range(PANEL_HEIGHT - 1, HEADER_HEIGHT - total - 1, -1):
                if is_shutdown_requested():
                    break
                self._draw_frame(title, games, top)
                self.manager.swap_canvas()
                time.sleep(SCROLL_SECONDS)
        except Exception as e:
            print(f'Error displaying league scoreboard: {e}')
        return True

    def _logo(self, abbrev: str) -> Image.Image | None:
        if abbrev not in self._logo_cache:
            try:
                logo = Image.open(
                    f'{self.LOGO_DIR}/{abbrev}.png').convert('RGBA')
                if logo.size != (LOGO_SIZE, LOGO_SIZE):
                    logo = logo.resize((LOGO_SIZE, LOGO_SIZE), Image.LANCZOS)
                flat = Image.new('RGB', logo.size, BLACK)
                flat.paste(logo, (0, 0), logo)
                self._logo_cache[abbrev] = flat
            except OSError:
                self._logo_cache[abbrev] = None
        return self._logo_cache[abbrev]

    def _blit(self, image: Image.Image, x: int, y: int) -> None:
        """set_image clipped to the panel: a row sliding in or out is
        partly off it, and not every rgbmatrix build clips for us"""
        upper = max(0, -y)
        lower = min(image.height, PANEL_HEIGHT - y)
        if upper >= lower:
            return
        if (upper, lower) != (0, image.height):
            image = image.crop((0, upper, image.width, lower))
        self.manager.set_image(image, x, y + upper)

    def _draw_frame(self, title: str, games: list[dict], top: int) -> None:
        """One frame with the first game's row starting at y=`top`"""
        self.manager.fill_canvas(*BLACK)
        y = top
        for game in games:
            height = row_height(game)
            if y < PANEL_HEIGHT and y + height > HEADER_HEIGHT:
                self._draw_game(game, y)
            y += height
        # The header goes on last so rows slide away underneath it
        self._blit(Image.new('RGB', (PANEL_WIDTH, HEADER_HEIGHT), BLACK),
                   0, 0)
        self.manager.draw_text('micro', 1, 6, LIVE, title)

    def _draw_team(self, abbrev: str, x: int, top: int) -> None:
        logo = self._logo(abbrev)
        if logo is not None:
            self._blit(logo, x, top)
        else:
            self.manager.draw_text('tiny', x + 2, top + 14, WHITE, abbrev)

    def _draw_centred(self, text: str, baseline: int, color: RGBColor) -> None:
        x = (PANEL_WIDTH - len(text) * Fonts.CHAR_WIDTH_TINY) // 2
        self.manager.draw_text('tiny', x, baseline, color, text)

    def _draw_game(self, game: dict, top: int) -> None:
        """Away crest and score on the left, home on the right, with the
        clock or FINAL on a line beneath; before kickoff the day and
        time sit between the crests instead"""
        self._draw_team(game['away'], 1, top + 1)
        self._draw_team(game['home'], PANEL_WIDTH - LOGO_SIZE - 1, top + 1)
        self._blit(Image.new('RGB', (PANEL_WIDTH, 1), DIVIDER),
                   0, top + row_height(game) - 1)

        color = {'in': LIVE, 'post': GRAY}.get(game['state'], WHITE)
        away, home = game['away_score'], game['home_score']
        if away is None or home is None:
            self._draw_centred(game['status'], top + 15, color)
            return

        final = game['state'] == 'post'
        away_color = GRAY if final and away < home else WHITE
        home_color = GRAY if final and home < away else WHITE
        self.manager.draw_text(
            'medium_bold', LOGO_SIZE + 4, top + 17, away_color, str(away))
        home_text = str(home)
        self.manager.draw_text(
            'medium_bold',
            PANEL_WIDTH - LOGO_SIZE - 4
            - len(home_text) * Fonts.CHAR_WIDTH_MEDIUM,
            top + 17, home_color, home_text)
        self.manager.draw_text('tiny', 46, top + 14, GRAY, '-')
        self._draw_centred(game['status'], top + 27, color)
