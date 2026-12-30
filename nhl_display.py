"""NHL screens for one team (next game, live score, final, division
standings) and the league-wide scores scroll"""

from __future__ import annotations

import time
from typing import TYPE_CHECKING, Any

import pendulum
from PIL import Image

from bears_display import TAKEOVER_MAX_SECONDS, is_shutdown_requested
from nfl_scores_display import NFLScoresDisplay, parse_scoreboard
from retry import retry_http_request
from scoreboard_config import Colors, Fonts, GameConfig, RGBColor
from teams import NHLTeamPack, get_active_nhl_team

if TYPE_CHECKING:
    from scoreboard_manager import ScoreboardManager

ESPN = 'https://site.api.espn.com/apis'
SCOREBOARD_URL = f'{ESPN}/site/v2/sports/hockey/nhl/scoreboard'
SCHEDULE_URL = f'{ESPN}/site/v2/sports/hockey/nhl/teams/{{slug}}/schedule'
# level=3 splits the table into divisions; the default is conferences
STANDINGS_URL = f'{ESPN}/v2/sports/hockey/nhl/standings?level=3'
TIMEZONE = 'America/Chicago'

FRAME_SECONDS = 0.5
LIVE_POLL_SECONDS = GameConfig.LIVE_SCORE_UPDATE_INTERVAL
STANDINGS_CACHE_SECONDS = 1800
NEXT_CARD_SECONDS = 60     # the up-next card never changes
PAGE_SECONDS = 5
ROWS_PER_PAGE = 5
# A game stays "the current game" this long after the puck drops, so a
# late West Coast start is still followed past midnight Central
CURRENT_GAME_HOURS = 12

BACKGROUND: RGBColor = (10, 10, 10)
WHITE: RGBColor = Colors.WHITE
BLACK: RGBColor = (0, 0, 0)
GRAY: RGBColor = (130, 130, 130)
YELLOW: RGBColor = Colors.YELLOW

_PERIODS = {1: '1ST', 2: '2ND', 3: '3RD'}


# --- Parsing --------------------------------------------------------------

def status_text(status: dict, kickoff: str) -> str:
    """One line for a game's state: the period and clock, the puck drop,
    or how it finished"""
    kind = status.get('type') or {}
    state, name = kind.get('state'), kind.get('name') or ''
    detail = kind.get('shortDetail') or ''
    period = status.get('period') or 0
    clock = status.get('displayClock') or ''
    if state == 'pre':
        local = pendulum.parse(kickoff).in_timezone(TIMEZONE)
        return f"{local.format('ddd').upper()} {local.format('h:mm')}"
    if state == 'post':
        if name != 'STATUS_FINAL':
            return 'PPD'
        # 'Final/OT', 'Final/SO', and 'Final/2OT' in the playoffs
        if '/' in detail:
            return 'F/' + detail.split('/', 1)[1].upper()
        return 'FINAL'
    label = _PERIODS.get(period, 'OT')
    if name == 'STATUS_END_PERIOD':
        return f'END {label}'
    if period > 3 and 'shootout' in detail.lower():
        return 'SO'
    return f'{label} {clock}'


def _score(competitor: dict) -> int | None:
    """A score from either endpoint: the scoreboard gives '3', the team
    schedule {'value': 3.0}"""
    score = competitor.get('score')
    if isinstance(score, dict):
        score = score.get('value')
    try:
        return int(float(score))
    except (TypeError, ValueError):
        return None


def _stat(competitor: dict, name: str) -> int | None:
    for stat in competitor.get('statistics') or []:
        if stat.get('name') == name:
            try:
                return int(stat.get('displayValue'))
            except (TypeError, ValueError):
                return None
    return None


def _shots(shooter: dict, goalie_side: dict) -> int | None:
    """ESPN's scoreboard has no shots on goal, but every shot on goal is
    either saved or scored: the other goalie's saves plus these goals.
    The 'goals' stat is used, not the score, which counts a shootout."""
    saves, goals = _stat(goalie_side, 'saves'), _stat(shooter, 'goals')
    if saves is None or goals is None:
        return None
    return saves + goals


def parse_game(event: dict, team_id: str) -> dict[str, Any]:
    """One game from the team's point of view. The team is found by id:
    ESPN's abbreviation for Utah differs between endpoints."""
    competition = event['competitions'][0]
    sides = competition['competitors']
    team = next(c for c in sides if str(c['team']['id']) == str(team_id))
    opponent = next(c for c in sides if c is not team)
    status = competition.get('status') or {}
    state = (status.get('type') or {}).get('state')
    played = state != 'pre'
    text = status_text(status, event.get('date', ''))

    def lines(side):
        return [int(line.get('value') or 0)
                for line in side.get('linescores') or []]

    return {
        'state': state,
        'status': text,
        'period': status.get('period') or 0,
        'clock': status.get('displayClock') or '',
        'kickoff': event.get('date', ''),
        'home': team.get('homeAway') == 'home',
        'opp_abbr': opponent['team'].get('abbreviation', ''),
        'team_score': _score(team) if played else None,
        'opp_score': _score(opponent) if played else None,
        'team_lines': lines(team) if played else [],
        'opp_lines': lines(opponent) if played else [],
        # Before the puck drops these stats are season totals
        'team_shots': _shots(team, opponent) if played else None,
        'opp_shots': _shots(opponent, team) if played else None,
        'shootout': text in ('SO', 'F/SO'),
    }


def period_columns(count: int, shootout: bool = False) -> list[str]:
    """Headings for the period box: 1 2 3, then OT (2OT, 3OT in the
    playoffs), with a shootout as the last column"""
    labels = []
    for period in range(1, count + 1):
        if period <= 3:
            labels.append(str(period))
        elif shootout and period == count:
            labels.append('SO')
        else:
            extra = period - 3
            labels.append('OT' if extra == 1 else f'{extra}OT')
    return labels


def _when(event: dict):
    return pendulum.parse(event['date']).in_timezone(TIMEZONE)


def current_game(events: list[dict], now) -> dict | None:
    """The game to follow right now: one that started in the last
    CURRENT_GAME_HOURS, else one still to come today"""
    earliest = now.subtract(hours=CURRENT_GAME_HOURS)
    candidates = sorted(
        (e for e in events if earliest <= _when(e) <= now.end_of('day')),
        key=_when)
    started = [e for e in candidates if _when(e) <= now]
    if started:
        return started[-1]
    return candidates[0] if candidates else None


def next_game(events: list[dict], now) -> dict | None:
    upcoming = sorted((e for e in events if _when(e) > now), key=_when)
    return upcoming[0] if upcoming else None


def in_season(events: list[dict], now, days_back: int = 3,
              days_ahead: int = 14) -> bool:
    """True with a game in the recent past or near future, so preseason
    and playoffs count without a date range"""
    start, end = now.subtract(days=days_back), now.add(days=days_ahead)
    return any(start <= _when(e) <= end for e in events)


def parse_standings(payload: dict, team_id: str) -> dict[str, Any] | None:
    """The team's division in points order, or None when it is not
    listed"""
    for conference in payload.get('children', []):
        for division in conference.get('children', []):
            entries = (division.get('standings') or {}).get('entries', [])
            if not any(str(e['team']['id']) == str(team_id)
                       for e in entries):
                continue
            rows = []
            for entry in entries:
                stats = {s.get('name'): s.get('displayValue')
                         for s in entry.get('stats', [])}

                def number(name):
                    try:
                        return int(stats.get(name))
                    except (TypeError, ValueError):
                        return 0

                rows.append({
                    'abbrev': entry['team'].get('abbreviation', ''),
                    'record': (f"{number('wins')}-{number('losses')}"
                               f"-{number('otLosses')}"),
                    'points': number('points'),
                    'wins': number('wins'),
                    'played': number('gamesPlayed'),
                    'is_team': str(entry['team']['id']) == str(team_id),
                })
            # Level on points, the team with games in hand ranks higher
            rows.sort(key=lambda r: (-r['points'], r['played'], -r['wins']))
            for position, row in enumerate(rows, start=1):
                row['position'] = position
                del row['wins'], row['played']
            name = division.get('name', '').replace(' Division', '')
            return {'division': name.upper(), 'rows': rows}
    return None


def _season_month_gate() -> bool:
    """October through June, used only when the schedule is unreachable"""
    month = pendulum.now().month
    return month >= 10 or month <= 6


# --- Team display ---------------------------------------------------------

class HockeyDisplay:
    """NHL screens for one team: the one passed in, or the configured one"""

    def __init__(self, scoreboard_manager: ScoreboardManager,
                 pack: NHLTeamPack | None = None) -> None:
        self.manager = scoreboard_manager
        self.team = pack or get_active_nhl_team()
        self.schedule: dict | None = None
        self._schedule_fetched: float = 0
        self._standings: dict | None = None
        self._standings_fetched: float = 0
        self._logo_cache: dict[tuple[str, int], Image.Image | None] = {}

    # --- Data ---

    def _now(self):
        return pendulum.now(TIMEZONE)

    def _events(self) -> list[dict]:
        if (time.time() - self._schedule_fetched
                > GameConfig.SCHEDULE_UPDATE_INTERVAL):
            try:
                url = SCHEDULE_URL.format(slug=self.team.espn_slug)
                self.schedule = retry_http_request(url, timeout=10).json()
                self._schedule_fetched = time.time()
            except Exception as e:
                print(f'Error fetching NHL schedule: {e}')
        return (self.schedule or {}).get('events', [])

    def _fetch_scoreboard(self, date: str) -> dict | None:
        try:
            return retry_http_request(
                f'{SCOREBOARD_URL}?dates={date}', timeout=10).json()
        except Exception as e:
            print(f'Error fetching NHL scoreboard: {e}')
            return None

    def _fetch_standings(self) -> dict | None:
        try:
            return retry_http_request(STANDINGS_URL, timeout=10).json()
        except Exception as e:
            print(f'Error fetching NHL standings: {e}')
            return None

    def _fresh(self, event: dict) -> dict:
        """The scoreboard's copy of a game, which has the live score, the
        period scores and the saves; the schedule's copy if it is not
        there. ESPN files a game under its Eastern date."""
        date = pendulum.parse(event['date']).in_timezone(
            'America/New_York').format('YYYYMMDD')
        payload = self._fetch_scoreboard(date) or {}
        for fresh in payload.get('events', []):
            if fresh.get('id') == event.get('id'):
                return fresh
        return event

    def has_game_within(self) -> bool:
        try:
            events = self._events()
            if not events:
                return _season_month_gate()
            return in_season(events, self._now())
        except Exception as e:
            print(f'NHL season check failed: {e}')
            return _season_month_gate()

    def plays_today(self) -> bool:
        """True with a game to follow now. No network call beyond the
        hourly schedule."""
        try:
            return current_game(self._events(), self._now()) is not None
        except Exception:
            return False

    def live_game(self) -> dict | None:
        """The current game when ESPN reports it in progress, else None.
        An off day answers from the cached schedule alone."""
        try:
            event = current_game(self._events(), self._now())
            if event is None:
                return None
            fresh = self._fresh(event)
            state = fresh['competitions'][0]['status']['type']['state']
            return event if state == 'in' else None
        except Exception as e:
            print(f'NHL live check failed: {e}')
            return None

    # --- Game screens ---

    def display_game_info(self, duration=120, loop_until_final=False,
                          yield_to=None) -> None:
        """The current game (countdown card, live score or final), or
        the next game's card on an off day.

        loop_until_final: hold a live game on screen until it ends.
        yield_to: optional callable polled each frame of a takeover;
            returning True hands the screen back.
        """
        try:
            events = self._events()
            event = current_game(events, self._now())
            if event is None:
                upcoming = next_game(events, self._now())
                if upcoming is None:
                    return
                game = parse_game(upcoming, self.team.espn_team_id)
                self._hold(lambda: self._draw_up_next(game, 'UP NEXT'),
                           min(duration, NEXT_CARD_SECONDS))
                return

            poll_frames = max(1, int(LIVE_POLL_SECONDS / FRAME_SECONDS))
            frame, game = 0, None
            while not is_shutdown_requested():
                if frame % poll_frames == 0:
                    game = parse_game(self._fresh(event),
                                      self.team.espn_team_id)
                self.manager.fill_canvas(*BACKGROUND)
                if game['state'] == 'pre':
                    self._draw_up_next(game, 'TODAY')
                elif game['state'] == 'in':
                    self._draw_live(game)
                else:
                    self._draw_final(game)
                self.manager.swap_canvas()
                frame += 1
                elapsed = frame * FRAME_SECONDS
                if loop_until_final:
                    if (game['state'] != 'in'
                            or (yield_to is not None and yield_to())
                            or elapsed >= TAKEOVER_MAX_SECONDS):
                        break
                elif elapsed >= duration:
                    break
                time.sleep(FRAME_SECONDS)
        except Exception as e:
            print(f'Error displaying NHL game: {e}')

    def _hold(self, draw, seconds: float) -> None:
        """Keep one unchanging screen up for `seconds`"""
        for _ in range(max(1, int(seconds / FRAME_SECONDS))):
            if is_shutdown_requested():
                break
            self.manager.fill_canvas(*BACKGROUND)
            draw()
            self.manager.swap_canvas()
            time.sleep(FRAME_SECONDS)

    # --- Drawing ---

    def _logo(self, abbrev: str, size: int = 20) -> Image.Image | None:
        key = (abbrev, size)
        if key not in self._logo_cache:
            try:
                # Crests bigger than 20 px have their own folder, cut
                # from the full-size art
                folder = f'./logos/nhl/{size}' if size > 20 else './logos/nhl'
                logo = Image.open(f'{folder}/{abbrev}.png').convert('RGBA')
                if logo.size != (size, size):
                    logo = logo.resize((size, size), Image.LANCZOS)
                flat = Image.new('RGB', logo.size, BACKGROUND)
                flat.paste(logo, (0, 0), logo)
                self._logo_cache[key] = flat
            except OSError:
                self._logo_cache[key] = None
        return self._logo_cache[key]

    def _draw_logo(self, abbrev: str, x: int, y: int, size: int = 20) -> None:
        logo = self._logo(abbrev, size)
        if logo is not None:
            self.manager.set_image(logo, x, y)
        elif size >= 20:
            self.manager.draw_text('tiny_bold', x + 2, y + 13, WHITE, abbrev)

    def _bar_text_color(self) -> RGBColor:
        """Black on a light bar (Bruins gold, Kings silver), else white"""
        r, g, b = self.team.primary_color
        return BLACK if 0.299 * r + 0.587 * g + 0.114 * b > 140 else WHITE

    def _draw_header(self) -> None:
        self.manager.set_image(
            Image.new('RGB', (96, 12), self.team.primary_color), 0, 0)
        self.manager.set_image(Image.new('RGB', (96, 1), WHITE), 0, 12)
        title, color = self.team.header_name, self._bar_text_color()
        x = (96 - len(title) * Fonts.CHAR_WIDTH_STANDARD) // 2
        # Drawn twice a pixel apart: faux bold thickens the thin stems
        self.manager.draw_text('standard_bold', x, 11, color, title)
        self.manager.draw_text('standard_bold', x + 1, 11, color, title)

    def _draw_centred(self, text: str, baseline: int, color: RGBColor,
                      font: str = 'tiny') -> None:
        width = (Fonts.CHAR_WIDTH_MICRO if font == 'micro'
                 else Fonts.CHAR_WIDTH_TINY)
        self.manager.draw_text(
            font, (96 - len(text) * width) // 2, baseline, color, text)

    def _summary_line(self) -> str:
        """'13-21-2  8TH CENTRAL' from the schedule's team block"""
        team = (self.schedule or {}).get('team') or {}
        record = team.get('recordSummary') or ''
        # '8th in Central Division' -> '8TH CENTRAL'
        place = (team.get('standingSummary') or '').upper()
        place = place.replace(' IN ', ' ').replace(' DIVISION', '')
        return '  '.join(part for part in (record, place) if part)

    def _draw_up_next(self, game: dict, label: str) -> None:
        self._draw_header()
        # Home crest on the right, as the schedule line reads
        left, right = ((game['opp_abbr'], self.team.abbrev) if game['home']
                       else (self.team.abbrev, game['opp_abbr']))
        self._draw_logo(left, 6, 14)
        self._draw_logo(right, 70, 14)
        self._draw_centred(label, 21, GRAY)
        self._draw_centred('AT', 30, WHITE, 'tiny_bold')
        puck_drop = pendulum.parse(game['kickoff']).in_timezone(TIMEZONE)
        self._draw_centred(
            puck_drop.format('ddd MMM D h:mm A').upper(), 40, WHITE)
        summary = self._summary_line()
        if summary:
            self._draw_centred(summary, 47, GRAY, 'micro')

    def _draw_live(self, game: dict) -> None:
        self._draw_header()
        # 26 px crests against both edges; scores, period and clock share
        # the 44 px between them
        self._draw_logo(self.team.abbrev, 0, 14, size=26)
        self._draw_logo(game['opp_abbr'], 70, 14, size=26)
        team_score, opp_score = str(game['team_score']), str(game['opp_score'])
        # '2ND 12:44' splits in two; 'END 1ST' and 'SO' too
        top, _, bottom = game['status'].partition(' ')
        top_width = len(top) * Fonts.CHAR_WIDTH_TINY
        # A double-digit score in the big font would run into the period
        if max(len(team_score), len(opp_score)) > 1:
            font, width, baseline = (
                'standard_bold', Fonts.CHAR_WIDTH_STANDARD, 26)
        else:
            font, width, baseline = 'large_bold', Fonts.CHAR_WIDTH_LARGE, 28
        gap = (top_width + 1) // 2 + (1 if width < 10 else 2)
        self.manager.draw_text(
            font, 48 - gap - len(team_score) * width, baseline, WHITE,
            team_score)
        self.manager.draw_text(font, 48 + gap, baseline, WHITE, opp_score)
        self._draw_centred(top, 25, YELLOW, 'tiny_bold')
        self.manager.draw_text(
            'standard_bold',
            (96 - len(bottom) * Fonts.CHAR_WIDTH_STANDARD) // 2, 39,
            YELLOW, bottom)
        if game['team_shots'] is not None and game['opp_shots'] is not None:
            # One line the full width: each count under its own crest
            self.manager.draw_text(
                'tiny_bold', 1, 47, WHITE, str(game['team_shots']))
            opp_shots = str(game['opp_shots'])
            self.manager.draw_text(
                'tiny_bold', 96 - len(opp_shots) * Fonts.CHAR_WIDTH_TINY, 47,
                WHITE, opp_shots)
            self._draw_centred('SHOTS ON GOAL', 47, GRAY)

    def _draw_final(self, game: dict) -> None:
        self._draw_header()
        self._draw_centred(game['status'], 21, YELLOW, 'tiny_bold')
        team_won = (game['team_score'] or 0) > (game['opp_score'] or 0)
        periods = max(len(game['team_lines']), len(game['opp_lines']))
        labels = period_columns(periods, game['shootout'])
        # Period columns sit against the total, closing up when a
        # shootout or extra overtimes add more of them
        step = min(11, 50 // max(1, len(labels)))
        first_x = 84 - step * len(labels)
        for index, label in enumerate(labels):
            self.manager.draw_text(
                'micro', first_x + index * step, 28, GRAY, label)
        self.manager.draw_text('micro', 89, 28, GRAY, 'T')
        rows = ((37, self.team.abbrev, game['team_lines'],
                 game['team_score'], WHITE if team_won else GRAY),
                (46, game['opp_abbr'], game['opp_lines'],
                 game['opp_score'], GRAY if team_won else WHITE))
        for y, abbrev, lines, total, color in rows:
            self._draw_logo(abbrev, 1, y - 8, size=9)
            self.manager.draw_text('tiny_bold', 12, y, color, abbrev)
            for index, goals in enumerate(lines):
                self.manager.draw_text(
                    'tiny', first_x + index * step, y, color, str(goals))
            total_text = '' if total is None else str(total)
            self.manager.draw_text(
                'tiny_bold', 93 - len(total_text) * Fonts.CHAR_WIDTH_TINY,
                y, color, total_text)

    # --- Standings ---

    def _get_standings(self) -> dict | None:
        if (self._standings is None or time.time() - self._standings_fetched
                > STANDINGS_CACHE_SECONDS):
            payload = self._fetch_standings()
            if payload:
                table = parse_standings(payload, self.team.espn_team_id)
                if table:
                    self._standings = table
                    self._standings_fetched = time.time()
        return self._standings

    def display_standings(self, duration=60) -> bool:
        """The team's division, five rows a page. Returns False (drawing
        nothing) when the standings are unavailable."""
        table = self._get_standings()
        if not table or not table['rows']:
            return False
        pages = max(1, -(-len(table['rows']) // ROWS_PER_PAGE))
        frames_per_page = int(PAGE_SECONDS / FRAME_SECONDS)
        try:
            for frame in range(int(duration / FRAME_SECONDS)):
                if is_shutdown_requested():
                    break
                page = (frame // frames_per_page) % pages
                self.manager.fill_canvas(*BACKGROUND)
                self._draw_standings_page(table, page)
                self.manager.swap_canvas()
                time.sleep(FRAME_SECONDS)
        except Exception as e:
            print(f'Error displaying NHL standings: {e}')
        return True

    def _draw_standings_page(self, table: dict, page: int) -> None:
        self.manager.set_image(
            Image.new('RGB', (96, 9), self.team.primary_color), 0, 0)
        bar_text = self._bar_text_color()
        self.manager.draw_text('tiny_bold', 2, 7, bar_text, table['division'])
        columns = 'W-L-OT PTS'
        self.manager.draw_text(
            'micro', 95 - len(columns) * Fonts.CHAR_WIDTH_MICRO, 7,
            bar_text, columns)
        rows = table['rows'][page * ROWS_PER_PAGE:(page + 1) * ROWS_PER_PAGE]
        for index, row in enumerate(rows):
            y = 17 + index * 7
            color = YELLOW if row['is_team'] else WHITE
            self.manager.draw_text('tiny', 2, y, color, str(row['position']))
            self.manager.draw_text('tiny', 11, y, color, row['abbrev'])
            self.manager.draw_text(
                'tiny', 36, y, color if row['is_team'] else GRAY,
                row['record'])
            points = str(row['points'])
            self.manager.draw_text(
                'tiny', 96 - len(points) * Fonts.CHAR_WIDTH_TINY, y,
                color, points)


# --- League scroll --------------------------------------------------------

class NHLScoresDisplay(NFLScoresDisplay):
    """Every NHL game of the day, scrolling like the NFL scoreboard"""

    URL = SCOREBOARD_URL
    LOGO_DIR = './logos/nhl'

    def _games(self, payload: dict) -> list[dict[str, Any]]:
        return parse_scoreboard(payload, status_text)

    def _title(self, payload: dict) -> str:
        return 'NHL TODAY'
