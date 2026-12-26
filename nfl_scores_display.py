"""League-wide NFL scoreboard: every game of the week, two to a page"""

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

GAMES_PER_PAGE = 2
PAGE_SECONDS = 5
SLEEP_STEP = 0.5

# The crests of all 32 teams have to read on one background. Several are
# dark (Jets, Ravens, Rams) and vanish on near-black, so the field is a
# mid slate rather than a team colour.
BACKGROUND: RGBColor = (44, 52, 68)
HEADER: RGBColor = (1, 51, 105)
DIVIDER: RGBColor = (78, 88, 108)
WHITE: RGBColor = Colors.WHITE
GRAY: RGBColor = (150, 156, 168)
LIVE: RGBColor = Colors.YELLOW

LOGO_SIZE = 16
ROW_HEIGHT = 20
FIRST_ROW_Y = 9

_STATE_ORDER = {'in': 0, 'pre': 1, 'post': 2}


def _status(status: dict, kickoff: str) -> tuple[str, ...]:
    """The centre text for one game: one line, or day over time for a
    game that has not started"""
    kind = status.get('type') or {}
    state, name = kind.get('state'), kind.get('name') or ''
    period = status.get('period') or 0
    clock = status.get('displayClock') or ''
    if state == 'pre':
        local = pendulum.parse(kickoff).in_timezone(TIMEZONE)
        return (local.format('ddd').upper(), local.format('h:mm'))
    if state == 'post':
        if name != 'STATUS_FINAL':
            return ('PPD',)
        return ('F/OT',) if period > 4 else ('FINAL',)
    if name == 'STATUS_HALFTIME':
        return ('HALF',)
    if name == 'STATUS_END_PERIOD':
        return (f'END Q{period}',)
    if period > 4:
        return (f'OT {clock}',)
    return (f'Q{period} {clock}',)


def _score(competitor: dict) -> int | None:
    try:
        return int(competitor.get('score'))
    except (TypeError, ValueError):
        return None


def parse_scoreboard(payload: dict) -> list[dict[str, Any]]:
    """Games from ESPN's scoreboard: live first, then upcoming, then
    finals, each group in kickoff order"""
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
            'status': _status(status, event.get('date', '')),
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


def page_count(game_count: int) -> int:
    return max(1, -(-game_count // GAMES_PER_PAGE))


class NFLScoresDisplay:
    """One pass through every NFL game of the week"""

    def __init__(self, scoreboard_manager: ScoreboardManager) -> None:
        self.manager = scoreboard_manager
        self._logo_cache: dict[str, Image.Image | None] = {}

    def _fetch(self) -> dict | None:
        try:
            return retry_http_request(SCOREBOARD_URL, timeout=10).json()
        except Exception as e:
            print(f'Error fetching NFL scoreboard: {e}')
            return None

    def display_scores(self) -> bool:
        """Show each page once. Returns False (drawing nothing) when the
        scoreboard is unreachable or the week has no games."""
        payload = self._fetch()
        if not payload:
            return False
        games = parse_scoreboard(payload)
        if not games:
            return False
        title = week_label(payload)
        pages = page_count(len(games))
        try:
            for page in range(pages):
                self._draw_page(title, games, page, pages)
                self.manager.swap_canvas()
                for _ in range(int(PAGE_SECONDS / SLEEP_STEP)):
                    if is_shutdown_requested():
                        return True
                    time.sleep(SLEEP_STEP)
        except Exception as e:
            print(f'Error displaying NFL scoreboard: {e}')
        return True

    def _logo(self, abbrev: str) -> Image.Image | None:
        if abbrev not in self._logo_cache:
            try:
                logo = Image.open(f'./logos/nfl/{abbrev}.png').convert('RGBA')
                logo = logo.resize((LOGO_SIZE, LOGO_SIZE), Image.LANCZOS)
                flat = Image.new('RGB', logo.size, BACKGROUND)
                flat.paste(logo, (0, 0), logo)
                self._logo_cache[abbrev] = flat
            except OSError:
                self._logo_cache[abbrev] = None
        return self._logo_cache[abbrev]

    def _draw_page(self, title: str, games: list[dict], page: int,
                   pages: int) -> None:
        self.manager.fill_canvas(*BACKGROUND)
        self.manager.set_image(Image.new('RGB', (96, 7), HEADER), 0, 0)
        self.manager.draw_text('micro', 1, 6, WHITE, title)
        tag = f'{page + 1}/{pages}'
        self.manager.draw_text(
            'micro', 96 - len(tag) * Fonts.CHAR_WIDTH_MICRO, 6, WHITE, tag)
        rows = games[page * GAMES_PER_PAGE:(page + 1) * GAMES_PER_PAGE]
        for index, game in enumerate(rows):
            self._draw_game(game, FIRST_ROW_Y + index * ROW_HEIGHT)
        if len(rows) > 1:
            self.manager.set_image(
                Image.new('RGB', (96, 1), DIVIDER), 0,
                FIRST_ROW_Y + ROW_HEIGHT - 2)

    def _draw_team(self, abbrev: str, x: int, top: int) -> None:
        logo = self._logo(abbrev)
        if logo is not None:
            self.manager.set_image(logo, x, top)
        else:
            self.manager.draw_text('micro', x + 2, top + 10, WHITE, abbrev)

    def _draw_game(self, game: dict, top: int) -> None:
        """Away crest and score on the left, home on the right, the
        clock, kickoff or FINAL between them"""
        baseline = top + 12
        self._draw_team(game['away'], 1, top)
        self._draw_team(game['home'], 96 - LOGO_SIZE - 1, top)

        away, home = game['away_score'], game['home_score']
        if away is not None and home is not None:
            final = game['state'] == 'post'
            away_color = GRAY if final and away < home else WHITE
            home_color = GRAY if final and home < away else WHITE
            self.manager.draw_text(
                'small_bold', LOGO_SIZE + 3, baseline, away_color, str(away))
            home_text = str(home)
            self.manager.draw_text(
                'small_bold',
                96 - LOGO_SIZE - 3 - len(home_text) * Fonts.CHAR_WIDTH_SMALL,
                baseline, home_color, home_text)

        color = {'in': LIVE, 'post': GRAY}.get(game['state'], WHITE)
        lines = game['status']
        # One line sits level with the scores; two straddle that line
        baselines = (baseline - 2,) if len(lines) == 1 else (
            baseline - 5, baseline + 2)
        for text, y in zip(lines, baselines):
            x = 48 - len(text) * Fonts.CHAR_WIDTH_MICRO // 2
            self.manager.draw_text('micro', x, y, color, text)
