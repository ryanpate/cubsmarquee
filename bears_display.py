"""NFL team game display - Classic sweater style, themed by the active NFL pack"""

from __future__ import annotations

import math
import re
import time
import requests
import pendulum
from PIL import Image, ImageDraw
from typing import TYPE_CHECKING, Any

from scoreboard_config import (
    Colors, Fonts, GameConfig, RGBColor, get_scroll_delay, load_user_config)
from retry import retry_http_request
from teams import NFL_TEAMS, NFLTeamPack, get_active_nfl_team
from holiday_display import draw_effect

if TYPE_CHECKING:
    from scoreboard_manager import ScoreboardManager


def extract_situation(competition: dict, team_abbrev: str = 'CHI') -> dict:
    """Extract the live in-game situation from an ESPN competition dict.

    All fields are optional in the ESPN payload (absent between plays,
    at halftime, and for non-live games) and degrade to None/False.
    """
    result: dict[str, Any] = {
        'possession': None,
        'down_distance': None,
        'is_red_zone': False,
        'last_play': None,
        'down_text': None,   # '3RD & 11'
        'spot': None,        # 'BUF 34'
        'ball_on': None,     # yards from the team's own goal line, 0-100
        'to_go': None,
    }
    situation = competition.get('situation')
    if not situation:
        return result

    possession_id = situation.get('possession')
    # Right after a kickoff the feed's 'possession' still names the
    # kicking team while the down and spot are already the receiver's
    # (CHI @ BUF, 2026-12-19: the line to gain was drawn the wrong way).
    # The kickoff play itself ends with the receiving team.
    last_play = situation.get('lastPlay') or {}
    if 'kickoff' in ((last_play.get('type') or {}).get('text') or '').lower():
        receiver = ((last_play.get('end') or {}).get('team') or {}).get('id')
        possession_id = receiver or possession_id
    if possession_id:
        for competitor in competition.get('competitors', []):
            team = competitor.get('team', {})
            if str(team.get('id')) == str(possession_id):
                if team.get('abbreviation') == team_abbrev:
                    result['possession'] = 'team'
                else:
                    result['possession'] = 'opponent'
                break

    down_distance = situation.get('shortDownDistanceText')
    possession_text = situation.get('possessionText')
    if down_distance and possession_text:
        result['down_distance'] = f'{down_distance} {possession_text}'.upper()
    elif down_distance:
        result['down_distance'] = down_distance.upper()

    result['is_red_zone'] = bool(situation.get('isRedZone'))
    result['last_play'] = last_play.get('text')

    if down_distance:
        result['down_text'] = down_distance.upper()
    if possession_text:
        result['spot'] = possession_text.upper()
        opponents = {c.get('team', {}).get('abbreviation')
                     for c in competition.get('competitors', [])}
        opponents.discard(team_abbrev)
        result['ball_on'] = _yards_from_own_goal(
            result['spot'], team_abbrev, opponents)
    distance = situation.get('distance')
    if isinstance(distance, (int, float)):
        result['to_go'] = int(distance)
    return result


def _yards_from_own_goal(spot: str, team_abbrev: str,
                         opponents: set) -> int | None:
    """Turn ESPN's 'BUF 34' / 'CHI 25' / '50' into yards from the team's
    own goal line. A side that is neither team (an abbreviation ESPN
    spells differently from the pack) gives None rather than a guess,
    which would put the ball on the wrong half of the field."""
    match = re.fullmatch(r'(?:([A-Z]+) )?(\d{1,2})', spot.strip())
    if not match:
        return None
    side, yards = match.group(1), int(match.group(2))
    if side is None:
        return yards if yards == 50 else None
    if side == team_abbrev:
        return yards
    if side in opponents:
        return 100 - yards
    return None


def field_markers(ball_on: int, to_go: int | None,
                  possession: str | None) -> tuple[int, int]:
    """Line of scrimmage and line to gain, in yards from the team's own
    goal line. The team always attacks to the right."""
    step = to_go or 0
    if possession == 'opponent':
        step = -step
    return ball_on, max(0, min(100, ball_on + step))


FIELD_WINDOW_YARDS = 48   # 96 px at 2 px a yard


def field_window(scrimmage: int, first_down: int) -> int:
    """Leftmost yard of the zoomed field view. It centres on the yards
    to gain and stops 8 yards into either end zone."""
    left = int(round((scrimmage + first_down) / 2 - FIELD_WINDOW_YARDS / 2))
    return max(-8, min(108 - FIELD_WINDOW_YARDS, left))


def field_goal_distance(play_text: str | None) -> int | None:
    """Kick distance from a play description, e.g. '42 yard field goal'"""
    match = re.search(r'(\d+)[ -]yard field goal', play_text or '',
                      re.IGNORECASE)
    return int(match.group(1)) if match else None


def compact_game_clock(short_detail: str) -> str:
    """ESPN's '10:38 - 1st' as 'Q1 10:38', to fit the field screen's
    36 px clock slot (9 characters)"""
    match = re.fullmatch(r'(\d+:\d+) - (\S+)', short_detail.strip())
    if not match:
        return short_detail.upper().replace(' OF ', ' ')[:9]
    clock, period = match.groups()
    if period[0].isdigit():
        return f'Q{period[0]} {clock}'
    return f'{period.upper()} {clock}'[:9]


FIELD_ROTATE_FRAMES = 20   # 10 s a screen at the live loop's 0.5 s frame


def show_field_screen(frame_count: int, score_data: dict) -> bool:
    """During a live game the score and field screens take turns. With
    no ball spot (halftime, a kickoff, between drives) the score screen
    holds."""
    if score_data.get('ball_on') is None:
        return False
    return (frame_count // FIELD_ROTATE_FRAMES) % 2 == 1


SCRIMMAGE_BLUE: RGBColor = (70, 150, 255)
RED_ZONE_RED: RGBColor = (255, 60, 60)


def extract_broadcast(competition: dict) -> str | None:
    """TV network from either ESPN shape: scoreboard uses broadcasts[].names,
    the schedule endpoint uses broadcasts[].media.shortName."""
    broadcasts = competition.get('broadcasts') or []
    if not broadcasts:
        return None
    first = broadcasts[0]
    names = first.get('names')
    if names:
        return names[0]
    return (first.get('media') or {}).get('shortName')


def extract_week(event: dict) -> int | None:
    """NFL week number from an ESPN event"""
    return (event.get('week') or {}).get('number')


def _centred_x(text: str, char_width: int, span: int = 96,
               origin: int = 0) -> int:
    """X that centres `text` by its ink width within `span` from `origin`.

    Every glyph cell carries a blank trailing column for letter spacing,
    so the drawn ink is one pixel narrower than len(text) * char_width.
    Centring on the advance width therefore lands a string half a pixel
    to a full pixel left of true centre - visible at this scale."""
    ink = len(text) * char_width - 1
    return origin + max(0, (span - ink) // 2)


def _is_live(score_data: dict) -> bool:
    """True while the game is underway. ESPN's state is 'in' through
    halftime and end-of-quarter breaks, whose status names are not
    STATUS_IN_PROGRESS; the name is the fallback when state is absent."""
    return (score_data.get('state') == 'in'
            or score_data.get('status') == 'STATUS_IN_PROGRESS')


def _score_pair(team_score, opp_score) -> tuple[int | None, int | None]:
    """Both scores as ints, or (None, None) when either will not parse."""
    try:
        return int(float(team_score)), int(float(opp_score))
    except (ValueError, TypeError):
        return None, None


def extract_linescores(competitor: dict) -> list[str]:
    """Per-quarter points for one ESPN competitor, as display strings.

    Periods past the fourth sum into a single trailing OT column so the
    box score never outgrows the five columns the panel has room for."""
    periods = competitor.get('linescores') or []
    values = []
    for period in periods:
        display = period.get('displayValue')
        if display is not None:
            values.append(str(display))
        else:
            values.append(str(int(float(period.get('value', 0)))))

    if len(values) > 4:
        overtime = sum(int(v) for v in values[4:])
        values = values[:4] + [str(overtime)]
    return values


def format_countdown(seconds: float) -> str:
    """Format seconds until kickoff as '2D 14H', '3H 22M', or '22M'"""
    total_minutes = int(seconds // 60)
    days, remainder = divmod(total_minutes, 24 * 60)
    hours, minutes = divmod(remainder, 60)
    if days > 0:
        return f'{days}D {hours}H'
    if hours > 0:
        return f'{hours}H {minutes}M'
    return f'{minutes}M'


def countdown_color(seconds: float, yellow_under: float,
                    orange_under: float) -> RGBColor:
    """Countdown text color: white, yellow when close, orange when imminent"""
    if seconds < orange_under:
        return (255, 120, 0)
    if seconds < yellow_under:
        return Colors.YELLOW
    return Colors.WHITE


def celebration_message(delta: int, team_name: str = 'BEARS',
                        last_play: str | None = None) -> str:
    """Pick the scoring celebration text from the score change.

    Two points is a safety or a two-point conversion, and only the play
    text tells them apart: ESPN writes 'SAFETY' for one and 'TWO-POINT
    CONVERSION ATTEMPT' (appended to the touchdown play) for the other.
    When it says neither, the plain team score message is never wrong."""
    if delta in (6, 7, 8):
        return 'TOUCHDOWN!'
    if delta == 3:
        return 'FIELD GOAL!'
    if delta == 2:
        play = (last_play or '').upper()
        if 'TWO-POINT' in play:
            return 'TWO-POINT GOOD!'
        if 'SAFETY' in play:
            return 'SAFETY!'
    return f'{team_name} SCORE!'


def score_flash_font(message: str) -> tuple[str, int]:
    """Font and character width for the scoring flash: the usual small
    bold, or tiny when the text ('COMMANDERS SCORE!') would run off"""
    if len(message) * Fonts.CHAR_WIDTH_SMALL <= 96:
        return 'small_bold', Fonts.CHAR_WIDTH_SMALL
    return 'tiny_bold', Fonts.CHAR_WIDTH_TINY


def format_kickoff_time(dt) -> str:
    """Kickoff time in Central, with 12:00 PM shown as NOON"""
    if dt.hour == 12 and dt.minute == 0:
        return 'NOON'
    return dt.format('h:mm A')


def extended_month_gate() -> bool:
    """Fallback season window when the schedule cannot be reached.

    August through February, so preseason still counts. Used only when the
    ESPN schedule is unavailable -- returning False there would silently
    hide every NFL screen on a network blip.
    """
    month = pendulum.now().month
    return month >= 8 or month <= 2


def is_shutdown_requested() -> bool:
    """Lazy import to avoid a circular dependency with main.py."""
    try:
        from main import is_shutdown_requested as _check
        return _check()
    except Exception:
        return False


# A takeover holds the display until the game ends. Nothing in an ESPN
# payload should be able to freeze a panel bolted to a wall, so the loop
# carries a hard backstop well beyond any real game, delays included.
TAKEOVER_MAX_SECONDS = 6 * 60 * 60


class BearsDisplay:
    """Handles NFL game information display for one team: the one
    passed in, or the configured main team"""

    def __init__(self, scoreboard_manager: ScoreboardManager,
                 nfl_team: NFLTeamPack | None = None) -> None:
        """Initialize Bears display"""
        self.manager = scoreboard_manager
        self.bears_data: dict[str, Any] | None = None
        self.last_update: float | None = None
        self.update_interval: int = GameConfig.SCHEDULE_UPDATE_INTERVAL
        self.live_update_interval: int = GameConfig.LIVE_SCORE_UPDATE_INTERVAL

        # Team pack drives all theming; with none passed in, the default
        # (missing/unknown key) is the Bears, so existing boards render
        # exactly as before.
        self.nfl_team = nfl_team or get_active_nfl_team()
        self.schedule_url = (
            'https://site.api.espn.com/apis/site/v2/sports/football/nfl/'
            f'teams/{self.nfl_team.espn_slug}/schedule')

        self.PRIMARY: RGBColor = self.nfl_team.primary_color
        self.ACCENT: RGBColor = self.nfl_team.accent_color
        self.TEXT_WHITE: RGBColor = Colors.WHITE
        self.TEXT_GRAY: RGBColor = (170, 170, 170)
        # Brighter than pure red, which goes muddy against navy on the panel
        self.LOSS_RED: RGBColor = (220, 60, 60)

        # Team logos keyed by (abbrev, size); None = file missing
        self._logo_cache: dict[tuple[str, int], Image.Image | None] = {}

        # Pre-generate cached background image for performance
        self._bears_sweater_bg: Image.Image = self._create_bears_sweater_background()

    def _create_bears_sweater_background(self) -> Image.Image:
        """Pre-generate compact Bears sweater header background for performance

        Full 96x48 navy frame with orange stripes at y0-1 and y11-12; the
        header band is y0-12 and content draws on navy from y13 down.
        """
        img = Image.new("RGB", (96, 48), self.PRIMARY)
        pixels = img.load()
        for y in (0, 1, 11, 12):
            for x in range(96):
                pixels[x, y] = self.ACCENT
        print("Bears sweater background cached")
        return img

    def _load_scroll_config(self) -> dict:
        """Load scroll speed settings from config file"""
        return load_user_config()

    def _fetch_live_scores(self, game_id):
        """
        Fetch live scores from the scoreboard endpoint
        The schedule endpoint doesn't always have live scores immediately
        """
        try:
            url = "https://site.api.espn.com/apis/site/v2/sports/football/nfl/scoreboard"

            response = retry_http_request(url, timeout=10)
            data = response.json()

            # Find the game by ID
            for event in data.get('events', []):
                if event.get('id') == game_id:
                    return event

            return None

        except Exception as e:
            print(f"Error fetching live scores: {e}")
            return None

    def _fetch_bears_schedule(self):
        """
        Fetch Bears schedule from ESPN API
        ESPN API is free and doesn't require authentication
        """
        try:
            url = self.schedule_url

            response = retry_http_request(url, timeout=10)
            data = response.json()

            self.bears_data = data
            self.last_update = time.time()
            print(f"{self.nfl_team.short_name} schedule updated")
            return True

        except Exception as e:
            print(f"Error fetching Bears schedule: {e}")
            return False

    def _should_update_schedule(self):
        """Check if schedule needs updating"""
        if not self.bears_data or not self.last_update:
            return True
        return (time.time() - self.last_update) > self.update_interval

    def _get_todays_game(self):
        """Get today's Bears game if there is one"""
        if not self.bears_data:
            return None

        # Get today's date in Chicago timezone
        today = pendulum.now('America/Chicago').format('YYYY-MM-DD')

        try:
            events = self.bears_data.get('events', [])

            for event in events:
                # Parse the UTC date and convert to Chicago timezone before comparing
                game_datetime = pendulum.parse(event['date'])
                game_date = game_datetime.in_timezone('America/Chicago').format('YYYY-MM-DD')

                if game_date == today:
                    return event

            return None

        except Exception as e:
            print(f"Error parsing Bears game: {e}")
            return None

    def _get_next_game(self):
        """Get next upcoming Bears game"""
        if not self.bears_data:
            return None

        now = pendulum.now()

        try:
            events = self.bears_data.get('events', [])

            for event in events:
                game_date = pendulum.parse(event['date'])

                if game_date > now:
                    return event

            return None

        except Exception as e:
            print(f"Error parsing Bears game: {e}")
            return None

    def has_game_within(self, days_back: int = 3, days_ahead: int = 14) -> bool:
        """True when the schedule holds a game in the recent past or near future.

        This replaces a hardcoded month gate, so preseason, regular season
        and playoffs all count without a code change. The window deliberately
        stays narrow: ESPN publishes next season's schedule months ahead, and
        a bare "are there any events?" test would light up NFL screens in
        spring.
        """
        try:
            if self._should_update_schedule():
                self._fetch_bears_schedule()
            if not self.bears_data:
                return extended_month_gate()

            now = pendulum.now('America/Chicago')
            window_start = now.subtract(days=days_back)
            window_end = now.add(days=days_ahead)

            for event in self.bears_data.get('events', []):
                when = pendulum.parse(
                    event['date']).in_timezone('America/Chicago')
                if window_start <= when <= window_end:
                    return True
            return False
        except Exception as e:
            print(f"NFL schedule window check failed: {e}")
            return extended_month_gate()

    def live_game(self) -> dict | None:
        """Today's game when ESPN reports it in progress, else None.

        Liveness is read from the scoreboard endpoint rather than the
        schedule, because the schedule is cached for an hour
        (GameConfig.SCHEDULE_UPDATE_INTERVAL) and its state field would lag
        kickoff badly. Falls back to the schedule event's own state if the
        scoreboard call comes back empty.
        """
        try:
            if self._should_update_schedule():
                self._fetch_bears_schedule()
            game = self._get_todays_game()
            if not game:
                return None
            fresh = self._fetch_live_scores(game.get('id')) or game
            state = fresh['competitions'][0]['status']['type']['state']
            return game if state == 'in' else None
        except Exception as e:
            print(f"NFL live check failed: {e}")
            return None

    def _get_current_scores(self, game, game_id):
        """
        Get current scores for a game
        Returns dict with: status, game_time, bears_score, opp_score, opponent_abbr, opponent_name
        """
        try:
            # Parse game data
            competition = game['competitions'][0]
            home_team = competition['competitors'][0]
            away_team = competition['competitors'][1]

            # Determine if Bears are home or away
            bears_home = home_team['team']['abbreviation'] == self.nfl_team.abbrev

            if bears_home:
                bears = home_team
                opponent = away_team
            else:
                bears = away_team
                opponent = home_team

            opponent_name = opponent['team']['displayName']
            opponent_abbr = opponent['team']['abbreviation']

            # Get game status. 'state' is ESPN's coarse pre/in/post field,
            # which the takeover exits on - 'post' covers cancellations and
            # suspensions that never reach STATUS_FINAL.
            status = competition['status']['type']['name']
            state = competition['status']['type'].get('state')
            game_time_raw = competition['status']['type']['shortDetail']

            # Check if scores exist in schedule data
            bears_has_score = 'score' in bears
            opp_has_score = 'score' in opponent

            # For today's games, always fetch from scoreboard to get most current status
            # This ensures we get final scores and status updates immediately
            # The schedule endpoint never carries `linescores` - only the
            # scoreboard does - so a FINAL game must refetch too or the box
            # score silently falls back to the plain card. A final screen
            # calls this once, so that is one extra request, not one a frame.
            needs_linescores = (status == 'STATUS_FINAL'
                                and not bears.get('linescores'))
            # state 'in' also covers halftime and end-of-quarter, whose
            # status names are not STATUS_IN_PROGRESS
            if (not bears_has_score or not opp_has_score or needs_linescores
                    or state == 'in'
                    or status in ['STATUS_IN_PROGRESS', 'STATUS_SCHEDULED']):
                print("Fetching from scoreboard for current status...")
                live_game = self._fetch_live_scores(game_id)

                if live_game:
                    # Update game data with live scoreboard data
                    competition = live_game['competitions'][0]
                    home_team = competition['competitors'][0]
                    away_team = competition['competitors'][1]

                    # Re-determine Bears and opponent with fresh data
                    if home_team['team']['abbreviation'] == self.nfl_team.abbrev:
                        bears = home_team
                        opponent = away_team
                    else:
                        bears = away_team
                        opponent = home_team

                    # Update status from live data
                    status = competition['status']['type']['name']
                    state = competition['status']['type'].get('state')
                    game_time_raw = competition['status']['type']['shortDetail']
                    print(f"Updated from scoreboard - Status: {status}")

            # Extract scores - they're in format {"value": 24.0, "displayValue": "24"}
            bears_score_obj = bears.get('score')
            opp_score_obj = opponent.get('score')

            # Parse Bears score
            if isinstance(bears_score_obj, dict):
                bears_score = bears_score_obj.get('displayValue', '0')
            elif bears_score_obj is not None:
                bears_score = str(int(float(bears_score_obj)))
            else:
                bears_score = '0'

            # Parse opponent score
            if isinstance(opp_score_obj, dict):
                opp_score = opp_score_obj.get('displayValue', '0')
            elif opp_score_obj is not None:
                opp_score = str(int(float(opp_score_obj)))
            else:
                opp_score = '0'

            # Live in-game situation (possession, down & distance, last play).
            # Uses the final `competition` value, which is the live scoreboard
            # data when a refetch happened above.
            situation = extract_situation(competition, self.nfl_team.abbrev)

            return {
                'status': status,
                'state': state,
                'game_time': game_time_raw,
                'bears_score': bears_score,
                'opp_score': opp_score,
                'opponent_abbr': opponent_abbr,
                'opponent_name': opponent_name,
                'team_linescores': extract_linescores(bears),
                'opp_linescores': extract_linescores(opponent),
                'possession': situation['possession'],
                'down_distance': situation['down_distance'],
                'is_red_zone': situation['is_red_zone'],
                'last_play': situation['last_play'],
                'down_text': situation['down_text'],
                'spot': situation['spot'],
                'ball_on': situation['ball_on'],
                'to_go': situation['to_go'],
            }

        except Exception as e:
            print(f"Error getting current scores: {e}")
            import traceback
            traceback.print_exc()
            return None

    def _draw_sweater_header(self):
        """Draw the compact sweater header using the cached background"""
        self.manager.set_image(self._bears_sweater_bg, 0, 0)
        header = self.nfl_team.header_name
        # Big bold title when it fits; long names (Chiefs) drop to tiny.
        # The big title is drawn twice 1px apart - faux-bold thickens the
        # hinted stems (tiny's 5px cells have no room for that).
        if len(header) * Fonts.CHAR_WIDTH_STANDARD <= 96:
            font, char_width, baseline = (
                'standard_bold', Fonts.CHAR_WIDTH_STANDARD, 11)
        else:
            font, char_width, baseline = 'tiny_bold', Fonts.CHAR_WIDTH_TINY, 10
        x = max(0, (96 - len(header) * char_width) // 2)
        self.manager.draw_text(font, x, baseline, self.TEXT_WHITE, header)
        if font == 'standard_bold':
            self.manager.draw_text(
                font, x + 1, baseline, self.TEXT_WHITE, header)

    def _get_team_logo(self, abbrev: str, size: int) -> Image.Image | None:
        """Team logo flattened onto the sweater color, or None if missing"""
        key = (abbrev, size)
        if key not in self._logo_cache:
            try:
                logo = Image.open(f'./logos/nfl/{abbrev}.png').convert('RGBA')
                # Sources are 20x20; resampling below that is what made the
                # crests mushy, so only resize when the size differs.
                if logo.size != (size, size):
                    logo = logo.resize((size, size), Image.LANCZOS)
                flat = Image.new('RGB', (size, size), self.PRIMARY)
                flat.paste(logo, (0, 0), logo)
                self._logo_cache[key] = flat
            except OSError:
                self._logo_cache[key] = None
        return self._logo_cache[key]

    def _draw_score_row(self, score_data, logo_size=14, logo_x=7,
                        font='small_bold', char_width=Fonts.CHAR_WIDTH_SMALL,
                        baseline=24, dim_loser=False):
        """Both scores on one row, each side with a crest when the file
        exists; a missing logo falls back to a text-only row for that side.

        `logo_size` 20 draws the crests at their native resolution (the
        final screen). Scores are mirrored about the panel centre so a
        two-digit score stays balanced."""
        team_score = str(score_data['bears_score'])
        opp_score = str(score_data['opp_score'])
        opp_abbr = score_data['opponent_abbr']

        team_color = self.TEXT_WHITE
        opp_color = self.TEXT_WHITE
        if dim_loser:
            team_int, opp_int = _score_pair(team_score, opp_score)
            if team_int is not None and team_int != opp_int:
                if team_int < opp_int:
                    team_color = self.TEXT_GRAY
                else:
                    opp_color = self.TEXT_GRAY

        right_x = 96 - logo_size - logo_x

        # Scores mirrored about the centre gap, each backing off from it
        gap = 4
        team_text_x = 48 - gap - len(team_score) * char_width
        opp_text_x = 48 + gap

        team_logo = self._get_team_logo(self.nfl_team.abbrev, logo_size)
        if team_logo is not None:
            self.manager.set_image(team_logo, logo_x, 13)
            self.manager.draw_text(font, team_text_x, baseline,
                                   team_color, team_score)
        else:
            self.manager.draw_text(
                font, 8, baseline, team_color,
                f'{self.nfl_team.abbrev} {team_score}')

        opp_logo = self._get_team_logo(opp_abbr, logo_size)
        if opp_logo is not None:
            self.manager.draw_text(font, opp_text_x, baseline,
                                   opp_color, opp_score)
            self.manager.set_image(opp_logo, right_x, 13)
        else:
            self.manager.draw_text(font, 52, baseline, opp_color,
                                   f'{opp_abbr} {opp_score}')

    def display_bears_info(self, duration=180, loop_until_final=False,
                           force_scheduled=False, yield_to=None):
        """Display NFL game information.

        loop_until_final: keep the live game on screen until it ends,
            mirroring how MLB owns the display (preempt mode).
        force_scheduled: show today's game as an upcoming card instead of
            live scores, because MLB currently owns the day.
        yield_to: optional callable, polled at each live-score refresh;
            returning True hands the screen back (an MLB game started).
        """
        # Fetch schedule if needed
        if self._should_update_schedule():
            if not self._fetch_bears_schedule():
                return  # Failed to fetch

        if not self.bears_data:
            return

        # Check for today's game
        todays_game = self._get_todays_game()

        if todays_game:
            if force_scheduled:
                self._display_next_game(todays_game, duration)
            else:
                self._display_game_day(
                    todays_game, duration, loop_until_final=loop_until_final,
                    yield_to=yield_to)
        else:
            next_game = self._get_next_game()
            if next_game:
                self._display_next_game(next_game, min(
                    duration, GameConfig.NFL_NEXT_GAME_CARD_SECONDS))

    def _display_game_day(self, game, duration, loop_until_final=False,
                          yield_to=None):
        """Display today's Bears game with live score updates"""
        start_time = time.time()
        last_score_update = 0
        frame_count = 0
        prev_bears_score = None
        last_scrolled_play = None
        win_gif_played = False

        try:
            game_id = game.get('id')

            score_data = self._get_current_scores(game, game_id)
            if not score_data:
                return

            try:
                prev_bears_score = int(float(score_data['bears_score']))
            except (ValueError, TypeError):
                prev_bears_score = None

            print(f"Game status: {score_data['status']}, "
                  f"Detail: {score_data['game_time']}")

            while True:
                if loop_until_final:
                    # The takeover is entered on state == 'in', so it has to
                    # leave on state != 'in'. Keying the exit on
                    # STATUS_FINAL alone would hold the screen for the full
                    # backstop after a game is canceled, postponed or
                    # suspended past kickoff (all state 'post'). The
                    # STATUS_FINAL test stays as the fallback for payloads
                    # with no state field.
                    state = score_data.get('state')
                    if ((state is not None and state != 'in')
                            or score_data['status'] == 'STATUS_FINAL'
                            or is_shutdown_requested()
                            or time.time() - start_time >= TAKEOVER_MAX_SECONDS):
                        break
                elif time.time() - start_time >= duration:
                    break

                # Refresh live scores every LIVE_SCORE_UPDATE_INTERVAL seconds.
                # In takeover mode this must not be gated on the exact
                # 'STATUS_IN_PROGRESS' string - ESPN's live-but-not-that
                # sub-states (e.g. halftime) would otherwise never refresh
                # again, so 'status' could never advance to final and the
                # loop's only exit would be process shutdown.
                current_time = time.time()
                if ((loop_until_final or _is_live(score_data)) and
                        current_time - last_score_update >= self.live_update_interval):
                    print("Updating live scores...")
                    updated_data = self._get_current_scores(game, game_id)

                    if updated_data:
                        try:
                            new_score = int(float(updated_data['bears_score']))
                        except (ValueError, TypeError):
                            new_score = prev_bears_score

                        # Bears scored since the last poll - celebrate
                        if (prev_bears_score is not None and
                                new_score is not None and
                                new_score > prev_bears_score):
                            self._play_scoring_celebration(
                                new_score - prev_bears_score, updated_data)

                        if new_score is not None:
                            prev_bears_score = new_score
                        score_data = updated_data
                        print(f"Scores updated - Bears: {score_data['bears_score']}, "
                              f"Opponent: {score_data['opp_score']}")

                    last_score_update = current_time

                    if yield_to is not None and yield_to():
                        break

                win_gif_played = self._maybe_play_win_celebration(
                    score_data, win_gif_played)

                self.manager.clear_canvas()

                status = score_data['status']
                live = _is_live(score_data)
                # The field screen has its own score strip, no header
                on_field = live and show_field_screen(frame_count, score_data)
                if not on_field:
                    self._draw_sweater_header()
                if on_field:
                    self._draw_field_content(score_data)
                elif live:
                    self._draw_live_content(score_data, frame_count)
                elif status == 'STATUS_FINAL':
                    self._draw_final_content(score_data, frame_count)
                else:
                    self._draw_pregame_content(game)

                self.manager.swap_canvas()
                frame_count += 1
                time.sleep(0.5)

                # Scroll each new play description once across the bottom strip
                if _is_live(score_data):
                    play = score_data.get('last_play')
                    if play and play != last_scrolled_play:
                        self._scroll_last_play(play)
                        last_scrolled_play = play

        except Exception as e:
            print(f"Error displaying Bears game: {e}")
            import traceback
            traceback.print_exc()

    def _draw_live_content(self, score_data, frame_count):
        """Draw scores, possession ball, down & distance, and clock (y12-47)"""
        # Each team gets its own half: [ball] logo score | [ball] logo score
        possession = score_data.get('possession')
        self._draw_live_team(
            0, self.nfl_team.abbrev, score_data['bears_score'],
            possession == 'team')
        self._draw_live_team(
            48, score_data['opponent_abbr'], score_data['opp_score'],
            possession == 'opponent')

        # Down & distance (ink y34-39, clear of the crests ending at y32);
        # alert-colored in the red zone
        down_distance = score_data.get('down_distance')
        if down_distance:
            if score_data.get('is_red_zone'):
                color = self._red_zone_alert_color()
            else:
                color = self.TEXT_WHITE
            x = max(0, (96 - len(down_distance) * Fonts.CHAR_WIDTH_TINY) // 2)
            self.manager.draw_text('tiny', x, 39, color, down_distance)

        # Quarter / clock on the bottom strip (y41-47); a new play's
        # scroll takes this strip over, then hands it back
        game_time = score_data.get('game_time') or ''
        if game_time:
            x = max(0, (96 - len(game_time) * Fonts.CHAR_WIDTH_MICRO) // 2)
            self.manager.draw_text('micro', x, 47, self.ACCENT, game_time)

    def _draw_live_team(self, half_x, abbrev, score, has_ball):
        """One team's half of the live score row: possession ball, 20px
        crest (native size, y13-32), then the score beside it. A missing
        crest falls back to the abbreviation in its place."""
        score = str(score)
        logo_x = half_x + 5
        if has_ball:
            self._draw_possession_ball(half_x)
        logo = self._get_team_logo(abbrev, 20)
        if logo is not None:
            self.manager.set_image(logo, logo_x, 13)
            self.manager.draw_text('medium_bold', logo_x + 22, 29,
                                   self.TEXT_WHITE, score)
        else:
            self.manager.draw_text('small_bold', logo_x, 27,
                                   self.TEXT_WHITE, f'{abbrev} {score}')

    # 5x5 football tilted like a ball in flight: 'b' leather, 'w' laces
    FOOTBALL_ICON = (
        '..bb.',
        '.bbwb',
        'bbwbb',
        'bwbb.',
        '.bb..',
    )
    FOOTBALL_BROWN: RGBColor = (185, 95, 30)

    def _draw_possession_ball(self, x, y=20):
        """Draw the 5x5 football at the given x (y20-24 by default),
        beside the crest of the team that has the ball"""
        colors = {'b': self.FOOTBALL_BROWN, 'w': self.TEXT_WHITE}
        for row, line in enumerate(self.FOOTBALL_ICON):
            for col, cell in enumerate(line):
                if cell in colors:
                    self.manager.draw_pixel(x + col, y + row, *colors[cell])

    TURF: RGBColor = (0, 95, 30)
    TURF_TO_GAIN: RGBColor = (40, 120, 40)   # dither over the yards needed
    YARD_LINE: RGBColor = (150, 190, 150)
    YARD_NUMBER: RGBColor = (200, 225, 200)
    FIELD_TOP = 10
    FIELD_ROWS = 29   # y10-38

    def _draw_field_content(self, score_data):
        """Field position screen: score strip (y0-8), the field zoomed to
        48 yards around the ball at 2 px a yard (y10-38), then down &
        distance and the spot (y41-47, the strip a play scroll borrows).
        The team's end zone is on the left, so it always attacks right."""
        opp_abbr = score_data['opponent_abbr']
        self._draw_score_strip(score_data, opp_abbr)

        scrimmage, first_down = field_markers(
            score_data['ball_on'], score_data.get('to_go'),
            score_data.get('possession'))
        left = field_window(scrimmage, first_down)
        top, rows = self.FIELD_TOP, self.FIELD_ROWS

        def x_of(yard):
            return (yard - left) * 2

        field = Image.new('RGB', (96, rows), self.TURF)
        draw = ImageDraw.Draw(field)
        for yard in range(0, 101, 5):
            x = x_of(yard)
            if 0 <= x < 96:
                color = (self.TEXT_WHITE if yard in (0, 50, 100)
                         else self.YARD_LINE)
                draw.line([(x, 0), (x, rows - 1)], fill=color)
        for yard in range(1, 100):          # hash marks between the lines
            x = x_of(yard)
            if yard % 5 and 0 <= x < 96:
                for y in (0, 9, rows - 10, rows - 1):
                    field.putpixel((x, y), self.YARD_LINE)

        opp_pack = next(
            (p for p in NFL_TEAMS.values() if p.abbrev == opp_abbr), None)
        opp_colors = ((opp_pack.primary_color, opp_pack.accent_color)
                      if opp_pack else ((60, 60, 60), (150, 150, 150)))
        # (first yard, last yard, colours, letters): the goal line itself
        # stays white, so each end zone starts 1 px beyond it
        end_zones = (
            (x_of(-10), x_of(0) - 1, (self.PRIMARY, self.ACCENT),
             self.nfl_team.abbrev),
            (x_of(100) + 1, x_of(110), opp_colors, opp_abbr))
        for x0, x1, (fill, outline), _ in end_zones:
            if x1 >= 0 and x0 < 96:
                draw.rectangle([x0, 0, x1, rows - 1],
                               fill=fill, outline=outline)

        scrim_x, first_x = x_of(scrimmage), x_of(first_down)
        for x in range(min(scrim_x, first_x) + 1, max(scrim_x, first_x)):
            for y in range(rows):
                if (x + y) % 2 == 0 and field.getpixel((x, y)) == self.TURF:
                    field.putpixel((x, y), self.TURF_TO_GAIN)
        if first_down not in (0, 100):      # goal to go: the goal line is it
            draw.line([(first_x, 0), (first_x, rows - 1)], fill=Colors.YELLOW)
        draw.line([(scrim_x, 0), (scrim_x, rows - 1)], fill=SCRIMMAGE_BLUE)
        self.manager.set_image(field, 0, top)

        # Yard numbers along the bottom, skipped where a marker crosses
        for yard in range(10, 100, 10):
            x = x_of(yard)
            if (8 <= x <= 88 and abs(x - scrim_x) > 8
                    and abs(x - first_x) > 8):
                tens = str((yard if yard <= 50 else 100 - yard) // 10)
                self.manager.draw_text('ultra_micro', x - 4, top + rows - 3,
                                       self.YARD_NUMBER, tens)
                self.manager.draw_text('ultra_micro', x + 2, top + rows - 3,
                                       self.YARD_NUMBER, '0')
        # End zone lettering, top to bottom
        for x0, x1, _, letters in end_zones:
            x = (x0 + x1) // 2 - 1
            if 0 <= x <= 92:
                for i, letter in enumerate(letters[:3]):
                    self.manager.draw_text(
                        'ultra_micro', x, top + 11 + i * 6,
                        self.TEXT_WHITE, letter)

        self._draw_possession_ball(scrim_x - 2, top + rows // 2 - 2)

        # This line is on black, so red reads for every team (the score
        # screen's alert swaps to yellow on a red sweater)
        red_zone = score_data.get('is_red_zone')
        alert = RED_ZONE_RED
        down_text = score_data.get('down_text') or ''
        self.manager.draw_text('tiny', 1, 47,
                               alert if red_zone else self.TEXT_WHITE,
                               down_text)
        spot = score_data.get('spot') or ''
        self.manager.draw_text('tiny', 95 - len(spot) * Fonts.CHAR_WIDTH_TINY,
                               47, alert if red_zone else Colors.YELLOW, spot)

    def _draw_score_strip(self, score_data, opp_abbr):
        """Score and clock on one line (y0-8): CHI 7 | Q1 10:38 | 0 BUF"""
        strip = Image.new('RGB', (96, 9), self.PRIMARY)
        ImageDraw.Draw(strip).line([(0, 8), (95, 8)], fill=self.ACCENT)
        self.manager.set_image(strip, 0, 0)
        ours = f"{self.nfl_team.abbrev} {score_data['bears_score']}"
        theirs = f"{score_data['opp_score']} {opp_abbr}"
        # Ink runs edge to edge (x0 and x95) so the clock keeps a gap
        # when both scores have two digits
        self.manager.draw_text('tiny', 0, 7, self.TEXT_WHITE, ours)
        self.manager.draw_text(
            'tiny', 97 - len(theirs) * Fonts.CHAR_WIDTH_TINY, 7,
            self.TEXT_WHITE, theirs)
        clock = compact_game_clock(score_data.get('game_time') or '')
        self.manager.draw_text(
            'micro', _centred_x(clock, Fonts.CHAR_WIDTH_MICRO), 7,
            self.ACCENT, clock)

    def _maybe_play_win_celebration(self, score_data, already_played):
        """Play the win GIF once when the final score shows a team win.
        Returns the new played state (True after any final is handled,
        win or not, so the check doesn't repeat every frame)."""
        if already_played or score_data.get('status') != 'STATUS_FINAL':
            return already_played
        try:
            team_score = int(float(score_data['bears_score']))
            opp_score = int(float(score_data['opp_score']))
        except (ValueError, TypeError):
            return already_played
        if team_score > opp_score:
            self._play_win_celebration()
        return True

    def _play_win_celebration(self):
        """Play the pack's win GIF for two loops; skip if the file is
        missing so a pack without a GIF degrades to text-only"""
        try:
            gif = Image.open(self.nfl_team.celebration_path)
        except OSError:
            return
        frames = []
        durations = []
        try:
            while True:
                frames.append(gif.copy().convert('RGB').resize((96, 48)))
                durations.append(gif.info.get('duration', 200) / 1000)
                gif.seek(gif.tell() + 1)
        except EOFError:
            pass
        for _ in range(2):
            for frame, delay in zip(frames, durations):
                self.manager.clear_canvas()
                self.manager.set_image(frame, 0, 0)
                self.manager.swap_canvas()
                time.sleep(delay)

    def _red_zone_alert_color(self) -> RGBColor:
        """Red alert text, except on a red-dominant sweater (Chiefs)
        where red-on-red vanishes - bright yellow pops there instead."""
        r, g, b = self.PRIMARY
        if r > max(g, b) + 60:
            return Colors.BRIGHT_YELLOW
        return RED_ZONE_RED

    def _scroll_last_play(self, text):
        """Scroll a play description once across the bottom strip (y41-47)"""
        original = self.manager.get_frame_copy()
        snapshot = original.copy()

        # Clear the strip to plain navy so the text scrolls over clean rows
        pixels = snapshot.load()
        for y in range(41, 48):
            for x in range(96):
                pixels[x, y] = self.PRIMARY

        text = text.upper()
        text_width = len(text) * Fonts.CHAR_WIDTH_MICRO
        config = self._load_scroll_config()
        scroll_delay = get_scroll_delay(config.get('scroll_speed_bears', 5))

        scroll_x = 96
        while scroll_x + text_width >= 0:
            self.manager.set_image(snapshot, 0, 0)
            self.manager.draw_text('micro', scroll_x, 47,
                                   self.TEXT_WHITE, text)
            self.manager.swap_canvas()
            time.sleep(scroll_delay)
            scroll_x -= 1

        # Restore the pre-scroll frame
        self.manager.set_image(original, 0, 0)
        self.manager.swap_canvas()

    def _play_scoring_celebration(self, delta, score_data=None):
        """Celebrate a team score: the end zone animation for a
        touchdown, the kick through the uprights for a field goal, and a
        ~4 second text flash for anything else (or when the scores to
        print are not known)"""
        if delta == 1:
            # The point after: its touchdown was celebrated a poll ago
            return
        if score_data is not None and delta in (6, 7, 8):
            self._play_touchdown(score_data)
            return
        if score_data is not None and delta == 3:
            self._play_field_goal(score_data)
            return
        message = celebration_message(
            delta, self.nfl_team.short_name.upper(),
            (score_data or {}).get('last_play'))
        font, char_width = score_flash_font(message)
        x = max(0, (96 - len(message) * char_width) // 2)

        for i in range(8):
            self.manager.clear_canvas()
            self._draw_sweater_header()
            color = self.ACCENT if i % 2 == 0 else self.TEXT_WHITE
            self.manager.draw_text(font, x, 32, color, message)
            self.manager.swap_canvas()
            time.sleep(0.5)

    # 15x17 referee signalling a score: 'k' black, 'w' white, 's' skin
    REFEREE = (
        '.s...........s.',
        '.s...........s.',
        '.w....kkk....w.',
        '.k...sssss...k.',
        '.w...sssss...w.',
        '.k....sss....k.',
        '.wkwkwkwkwkwkw.',
        '....kwkwkwk....',
        '....wkwkwkw....',
        '....kwkwkwk....',
        '....wkwkwkw....',
        '....kwkwkwk....',
        '....kkkkkkk....',
        '....kk...kk....',
        '....kk...kk....',
        '....kk...kk....',
        '...kkk...kkk...',
    )
    REFEREE_COLORS = {'k': (15, 15, 15), 'w': (255, 255, 255),
                      's': (235, 180, 140)}
    GOALPOST_YELLOW: RGBColor = (255, 215, 0)
    NIGHT_SKY: RGBColor = (4, 8, 22)

    def _play_touchdown(self, score_data):
        """~5 s: end zone stripes sliding past, the crest, a referee with
        both arms up, TOUCHDOWN! flashing and confetti in team colours"""
        # One strip 24 px wider than the panel; each frame crops it one
        # pixel further along (the stripe pattern repeats every 24)
        stripe = tuple(int(a * 0.3 + p * 0.7)
                       for a, p in zip(self.ACCENT, self.PRIMARY))
        stripes = Image.new('RGB', (120, 48), self.PRIMARY)
        pixels = stripes.load()
        for y in range(48):
            for x in range(120):
                if ((x + y) // 6) % 4 == 0:
                    pixels[x, y] = stripe

        logo = self._get_team_logo(self.nfl_team.abbrev, 20)
        name = self.nfl_team.short_name.upper()
        # The name sits in x26-75, clear of the crest (to x22) and the
        # referee's arm (x79); nine letters or more drop to the tiny font
        if len(name) * Fonts.CHAR_WIDTH_SMALL - 1 <= 50:
            name_font, name_width = 'small_bold', Fonts.CHAR_WIDTH_SMALL
        else:
            name_font, name_width = 'tiny_bold', Fonts.CHAR_WIDTH_TINY
        name_x = _centred_x(name, name_width, span=50, origin=26)
        score = f"{score_data['bears_score']} - {score_data['opp_score']}"
        confetti = (self.TEXT_WHITE, self.ACCENT, Colors.YELLOW)

        for frame in range(50):
            if is_shutdown_requested():
                return
            self.manager.clear_canvas()
            shift = frame % 24
            self.manager.set_image(stripes.crop((shift, 0, shift + 96, 48)))
            if logo is not None:
                self.manager.set_image(logo, 3, 2)
            self._draw_sprite(self.REFEREE, 78, 3 + (frame // 4) % 2,
                              self.REFEREE_COLORS)
            # Black drop shadows keep white text readable on a light
            # sweater (Chargers, Jets, Giants)
            self.manager.draw_text(name_font, name_x + 1, 18, (0, 0, 0), name)
            self.manager.draw_text(name_font, name_x, 17,
                                   self.TEXT_WHITE, name)
            color = self.TEXT_WHITE if (frame // 3) % 2 == 0 else Colors.YELLOW
            self.manager.draw_text('medium_bold', 4, 39, (0, 0, 0),
                                   'TOUCHDOWN!')
            self.manager.draw_text('medium_bold', 3, 38, color, 'TOUCHDOWN!')
            score_x = _centred_x(score, Fonts.CHAR_WIDTH_TINY)
            self.manager.draw_text('tiny', score_x + 1, 47, (0, 0, 0), score)
            self.manager.draw_text('tiny', score_x, 46, self.TEXT_WHITE, score)
            draw_effect(self.manager, 'confetti', frame * 0.26, 48, confetti)
            self.manager.swap_canvas()
            time.sleep(0.1)

    def _draw_sprite(self, rows, x, y, colors):
        for row, line in enumerate(rows):
            for col, cell in enumerate(line):
                if cell in colors:
                    self.manager.draw_pixel(x + col, y + row, *colors[cell])

    def _play_field_goal(self, score_data):
        """~5 s, seen from behind the kicker: the ball climbs through the
        uprights and shrinks into the distance, then IT'S GOOD! with the
        kick distance (when the play text gives one) and the score"""
        scene = Image.new('RGB', (96, 48), self.NIGHT_SKY)
        draw = ImageDraw.Draw(scene)
        draw.rectangle([0, 38, 95, 47], fill=self.TURF)
        draw.line([(0, 38), (95, 38)], fill=self.YARD_LINE)
        draw.rectangle([0, 34, 95, 37], fill=self.PRIMARY)   # end zone wall
        draw.line([(0, 34), (95, 34)], fill=self.ACCENT)
        post = self.GOALPOST_YELLOW
        draw.rectangle([35, 4, 36, 25], fill=post)      # left upright
        draw.rectangle([60, 4, 61, 25], fill=post)      # right upright
        draw.rectangle([35, 24, 61, 25], fill=post)     # crossbar
        draw.rectangle([47, 26, 48, 37], fill=post)     # stanchion

        flight = 16
        for frame in range(flight):
            if is_shutdown_requested():
                return
            progress = frame / (flight - 1)
            ball_x = int(40 + progress * 8)
            ball_y = int(44 - math.sin(progress * math.pi * 0.6) * 34)
            size = 3 if progress < 0.45 else 2 if progress < 0.8 else 1
            self.manager.clear_canvas()
            self.manager.set_image(scene)
            for dx in range(size):
                for dy in range(size):
                    self.manager.draw_pixel(ball_x + dx, ball_y + dy,
                                            *self.FOOTBALL_BROWN)
            self.manager.swap_canvas()
            time.sleep(0.11)

        abbrev = self.nfl_team.abbrev
        ours, theirs = score_data['bears_score'], score_data['opp_score']
        distance = field_goal_distance(score_data.get('last_play'))
        line = f'{distance} YD FG  {abbrev} {ours}-{theirs}'
        if distance is None or len(line) * Fonts.CHAR_WIDTH_TINY > 96:
            line = f"{abbrev} {ours} - {score_data['opponent_abbr']} {theirs}"
        banner = Image.new('RGB', (96, 10), self.PRIMARY)
        ImageDraw.Draw(banner).line([(0, 0), (95, 0)], fill=self.ACCENT)

        for frame in range(30):
            if is_shutdown_requested():
                return
            self.manager.clear_canvas()
            self.manager.set_image(scene)
            self.manager.set_image(banner, 0, 38)
            color = Colors.YELLOW if (frame // 3) % 2 == 0 else self.TEXT_WHITE
            self.manager.draw_text('small_bold', 1, 14, color, "IT'S")
            self.manager.draw_text('small_bold', 66, 14, color, 'GOOD!')
            self.manager.draw_text(
                'tiny', _centred_x(line, Fonts.CHAR_WIDTH_TINY), 46,
                self.TEXT_WHITE, line)
            self.manager.swap_canvas()
            time.sleep(0.11)

    def _draw_pregame_content(self, game):
        """Draw the pregame card: opponent, kickoff, countdown, week/TV"""
        competition = game['competitions'][0]
        home_team = competition['competitors'][0]
        away_team = competition['competitors'][1]
        bears_home = home_team['team']['abbreviation'] == self.nfl_team.abbrev
        opponent = away_team if bears_home else home_team
        vs_at = 'VS' if bears_home else 'AT'

        # Nickname always fits 96px (longest is BUCCANEERS = 50px in tiny_bold)
        opp_name = (opponent['team'].get('shortDisplayName')
                    or opponent['team']['displayName']).upper()

        if getattr(self, '_pregame_kickoff_date', None) != game['date']:
            self._pregame_kickoff_date = game['date']
            self._pregame_kickoff = pendulum.parse(
                game['date']).in_timezone('America/Chicago')
        kickoff = self._pregame_kickoff

        line1 = f'TODAY {vs_at}'
        x = max(0, (96 - len(line1) * Fonts.CHAR_WIDTH_TINY) // 2)
        self.manager.draw_text('tiny', x, 19, self.TEXT_WHITE, line1)

        x = max(0, (96 - len(opp_name) * Fonts.CHAR_WIDTH_TINY) // 2)
        self.manager.draw_text('tiny_bold', x, 27, self.ACCENT, opp_name)

        time_str = format_kickoff_time(kickoff)
        x = max(0, (96 - len(time_str) * Fonts.CHAR_WIDTH_TINY) // 2)
        self.manager.draw_text('tiny', x, 35, self.TEXT_WHITE, time_str)

        # Live countdown, recomputed each frame
        seconds = (kickoff - pendulum.now('America/Chicago')).total_seconds()
        if seconds > 0:
            countdown = f'KICKOFF IN {format_countdown(seconds)}'
            color = countdown_color(seconds, yellow_under=3 * 3600,
                                    orange_under=3600)
            x = max(0, (96 - len(countdown) * Fonts.CHAR_WIDTH_MICRO) // 2)
            self.manager.draw_text('micro', x, 42, color, countdown)

        # Week and TV network, either part omitted when missing
        parts = []
        week = extract_week(game)
        if week:
            parts.append(f'WK {week}')
        network = extract_broadcast(competition)
        if network:
            parts.append(network.upper())
        if parts:
            line = ' '.join(parts)
            x = max(0, (96 - len(line) * Fonts.CHAR_WIDTH_MICRO) // 2)
            self.manager.draw_text('micro', x, 47, self.TEXT_GRAY, line)

    # Box score geometry: labelled grid, result badge to its right.
    # Three rows need a 7px pitch to stay legible and y33-47 only holds
    # two, so the quarter header sits at y33 - in the band beside the
    # crests that the score text leaves empty. The grid is anchored by
    # its right edge (BOX_GRID_RIGHT) so an OT column grows leftward
    # into the label gap instead of crowding the badge.
    BOX_LABEL_X = 2
    BOX_GRID_RIGHT = 69
    BOX_ROW_Y = (33, 40, 47)
    BADGE_X = 72
    BADGE_W = 22

    def _draw_final_content(self, score_data, frame_count):
        """Draw the final-score screen: native crests, mirrored scores, a
        quarter-by-quarter box score, and a result badge beside it."""
        team_lines = score_data.get('team_linescores') or []
        opp_lines = score_data.get('opp_linescores') or []
        has_box = bool(team_lines) and bool(opp_lines)

        self._draw_score_row(
            score_data,
            logo_size=20, logo_x=2, font='standard_bold',
            char_width=Fonts.CHAR_WIDTH_STANDARD, baseline=27,
            dim_loser=True)

        if has_box:
            self._draw_box_score(score_data, team_lines, opp_lines)
            self._draw_result_badge(score_data, frame_count,
                                    x=self.BADGE_X, centered=False)
        else:
            # No linescores in the payload - fall back to the plain stack
            self._draw_result_badge(score_data, frame_count, x=0,
                                    centered=True)

    def _draw_box_score(self, score_data, team_lines, opp_lines):
        """Quarter grid: header row, then one row per team.

        Digits are ultra_micro - micro's 4x6 zero carries a slash that
        reads as 'A' on the panel and its N passes for an H, where
        tom-thumb stays clean at both."""
        columns = max(len(team_lines), len(opp_lines))
        headers = [str(q + 1) for q in range(min(columns, 4))]
        if columns > 4:
            headers.append('OT')
        # The grid is anchored to its right edge against the badge, so an
        # OT column grows leftward into the label gap rather than
        # squeezing the pitch that keeps '3 14' from reading as '314'.
        pitch = 12 if columns <= 4 else 11

        def cell_x(index, text):
            """Right-align within the column, so a 2-digit score keeps a
            gap from its neighbour instead of reading as one number."""
            width = len(text) * Fonts.CHAR_WIDTH_ULTRA_MICRO
            right = self.BOX_GRID_RIGHT - (columns - 1 - index) * pitch
            return right - width

        head_y, team_y, opp_y = self.BOX_ROW_Y
        for i, head in enumerate(headers):
            self.manager.draw_text('ultra_micro', cell_x(i, head),
                                   head_y, self.ACCENT, head)

        # tiny's 5px letters keep MIN from reading as MIM, and four
        # columns leave room for them. An OT column does not, so those
        # rows fall back to the narrower tom-thumb label.
        label_font = 'tiny' if columns <= 4 else 'ultra_micro'

        rows = ((self.nfl_team.abbrev, team_lines, team_y),
                (score_data['opponent_abbr'], opp_lines, opp_y))
        for label, values, y in rows:
            self.manager.draw_text(label_font, self.BOX_LABEL_X, y,
                                   self.TEXT_GRAY, label.upper())
            for i, value in enumerate(values):
                self.manager.draw_text(
                    'ultra_micro', cell_x(i, value), y,
                    self.TEXT_WHITE, value)

    def _draw_result_badge(self, score_data, frame_count, x, centered):
        """WIN/LOSS/TIE over FINAL, either in the badge slot or centered"""
        team_int, opp_int = _score_pair(score_data['bears_score'],
                                        score_data['opp_score'])

        result = None
        if team_int is None:
            pass
        elif team_int > opp_int:
            # Alternate orange/white every second (frames are 0.5s)
            color = self.ACCENT if (frame_count // 2) % 2 == 0 else self.TEXT_WHITE
            result = ('WIN!', color)
        elif team_int < opp_int:
            result = ('LOSS', self.LOSS_RED)
        else:
            result = ('TIE', self.TEXT_WHITE)

        if centered:
            if result:
                text, color = result
                rx = _centred_x(text, Fonts.CHAR_WIDTH_TINY)
                self.manager.draw_text('tiny_bold', rx, 37, color, text)
            fx = _centred_x('FINAL', Fonts.CHAR_WIDTH_TINY)
            self.manager.draw_text('tiny', fx, 46, self.ACCENT, 'FINAL')
            return

        if result:
            text, color = result
            rx = _centred_x(text, Fonts.CHAR_WIDTH_TINY,
                            span=self.BADGE_W, origin=x)
            self.manager.draw_text('tiny_bold', rx, 40, color, text)
        # ultra_micro, not tiny: 20px instead of 25px keeps the badge clear
        # of the box score, and tom-thumb's N stays readable where micro's
        # would pass for an H.
        fx = _centred_x('FINAL', Fonts.CHAR_WIDTH_ULTRA_MICRO,
                        span=self.BADGE_W, origin=x)
        self.manager.draw_text('ultra_micro', fx, 47, self.ACCENT, 'FINAL')

    def _display_next_game(self, game, duration):
        """Display the next upcoming Bears game as a structured card"""
        start_time = time.time()

        try:
            competition = game['competitions'][0]
            home_team = competition['competitors'][0]
            away_team = competition['competitors'][1]
            bears_home = home_team['team']['abbreviation'] == self.nfl_team.abbrev
            opponent = away_team if bears_home else home_team
            vs_at = 'VS' if bears_home else 'AT'
            opp_name = (opponent['team'].get('shortDisplayName')
                        or opponent['team']['displayName']).upper()
            opp_line = f'{vs_at} {opp_name}'

            team_logo = self._get_team_logo(self.nfl_team.abbrev, 20)
            opp_logo = self._get_team_logo(
                opponent['team'].get('abbreviation', ''), 20)
            use_logos = team_logo is not None and opp_logo is not None

            kickoff = pendulum.parse(game['date']).in_timezone('America/Chicago')
            date_line = (f"{kickoff.format('ddd MMM D').upper()} "
                         f"{format_kickoff_time(kickoff)}")

            parts = []
            week = extract_week(game)
            if week:
                parts.append(f'WK {week}')
            network = extract_broadcast(competition)
            if network:
                parts.append(network.upper())
            week_line = ' '.join(parts)

            while time.time() - start_time < duration:
                self.manager.clear_canvas()
                self._draw_sweater_header()

                if use_logos:
                    self.manager.draw_text('ultra_micro', 36, 18,
                                           (150, 150, 150), 'UP NEXT')
                    self.manager.set_image(team_logo, 8, 14)
                    self.manager.draw_text(
                        'tiny_bold', 43, 27, self.TEXT_WHITE, vs_at)
                    self.manager.set_image(opp_logo, 68, 14)

                    x = max(0, (96 - len(date_line) * Fonts.CHAR_WIDTH_TINY) // 2)
                    self.manager.draw_text('tiny', x, 40,
                                           self.TEXT_WHITE, date_line)

                    seconds = (kickoff
                               - pendulum.now('America/Chicago')).total_seconds()
                    parts = [week_line] if week_line else []
                    if seconds > 0:
                        parts.append(f'IN {format_countdown(seconds)}')
                        color = countdown_color(seconds, yellow_under=24 * 3600,
                                                orange_under=3 * 3600)
                    else:
                        color = self.TEXT_GRAY
                    if parts:
                        line = ' '.join(parts)
                        x = max(0, (96 - len(line) * Fonts.CHAR_WIDTH_MICRO) // 2)
                        self.manager.draw_text('micro', x, 47, color, line)
                else:
                    self.manager.draw_text('ultra_micro', 36, 18,
                                           (150, 150, 150), 'UP NEXT')

                    x = max(0, (96 - len(opp_line) * Fonts.CHAR_WIDTH_TINY) // 2)
                    self.manager.draw_text('tiny_bold', x, 26,
                                           self.TEXT_WHITE, opp_line)

                    x = max(0, (96 - len(date_line) * Fonts.CHAR_WIDTH_TINY) // 2)
                    self.manager.draw_text('tiny', x, 34,
                                           self.TEXT_WHITE, date_line)

                    if week_line:
                        x = max(0, (96 - len(week_line) * Fonts.CHAR_WIDTH_MICRO) // 2)
                        self.manager.draw_text('micro', x, 41,
                                               self.TEXT_GRAY, week_line)

                    seconds = (kickoff
                               - pendulum.now('America/Chicago')).total_seconds()
                    if seconds > 0:
                        countdown = f'IN {format_countdown(seconds)}'
                        color = countdown_color(seconds, yellow_under=24 * 3600,
                                                orange_under=3 * 3600)
                        x = max(0, (96 - len(countdown) * Fonts.CHAR_WIDTH_MICRO) // 2)
                        self.manager.draw_text('micro', x, 47, color, countdown)

                self.manager.swap_canvas()
                time.sleep(0.5)

        except Exception as e:
            print(f"Error displaying Bears game: {e}")
            import traceback
            traceback.print_exc()
