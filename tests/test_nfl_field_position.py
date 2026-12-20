"""Field position screen, touchdown and field goal animations (NFL)."""

from __future__ import annotations

from typing import Any

from PIL import Image

import bears_display as bd


def _competition(situation: dict | None) -> dict[str, Any]:
    competition: dict[str, Any] = {
        'competitors': [
            {'team': {'id': '2', 'abbreviation': 'BUF'}},
            {'team': {'id': '3', 'abbreviation': 'CHI'}},
        ]
    }
    if situation is not None:
        competition['situation'] = situation
    return competition


# Recorded from the live scoreboard, CHI @ BUF, 2026-12-19
LIVE_SITUATION = {
    'down': 3, 'yardLine': 34, 'distance': 11,
    'downDistanceText': '3rd & 11 at BUF 34',
    'shortDownDistanceText': '3rd & 11', 'possessionText': 'BUF 34',
    'isRedZone': False, 'homeTimeouts': 3, 'awayTimeouts': 3,
    'possession': '2',
}


class TestFieldSituation:
    def test_opponent_side_is_measured_from_our_goal_line(self) -> None:
        result = bd.extract_situation(_competition(LIVE_SITUATION))
        assert result['ball_on'] == 66
        assert result['to_go'] == 11
        assert result['down_text'] == '3RD & 11'
        assert result['spot'] == 'BUF 34'

    def test_own_side_is_the_yard_number_itself(self) -> None:
        situation = dict(LIVE_SITUATION, possessionText='CHI 25')
        assert bd.extract_situation(_competition(situation))['ball_on'] == 25

    def test_midfield_has_no_team_in_the_text(self) -> None:
        situation = dict(LIVE_SITUATION, possessionText='50')
        assert bd.extract_situation(_competition(situation))['ball_on'] == 50

    def test_unknown_team_in_the_text_gives_no_position(self) -> None:
        situation = dict(LIVE_SITUATION, possessionText='WAS 20')
        assert bd.extract_situation(_competition(situation))['ball_on'] is None

    def test_no_situation_gives_no_position(self) -> None:
        result = bd.extract_situation(_competition(None))
        assert result['ball_on'] is None
        assert result['to_go'] is None


# The live feed right after CHI kicks off to BUF: the down and spot are
# already the receiving team's, but 'possession' still names the kicker.
# The play is copied from ESPN's play-by-play for CHI @ BUF, 2026-12-19.
AFTER_KICKOFF = {
    'down': 1, 'distance': 10, 'shortDownDistanceText': '1st & 10',
    'possessionText': 'BUF 35', 'isRedZone': False, 'possession': '3',
    'lastPlay': {
        'type': {'text': 'Kickoff'},
        'text': 'C.Santos kicks 65 yards from CHI 35 to end zone, Touchback.',
        'start': {'yardLine': 65, 'team': {'id': '3'}},
        'end': {'yardLine': 35, 'team': {'id': '2'}},
    },
}


class TestPossessionAfterKickoff:
    def test_receiving_team_has_the_ball(self) -> None:
        result = bd.extract_situation(_competition(AFTER_KICKOFF))
        assert result['possession'] == 'opponent'
        # so the line to gain is upfield for the Bills, toward our goal
        assert bd.field_markers(
            result['ball_on'], result['to_go'], result['possession']
        ) == (65, 55)

    def test_our_return_after_their_kickoff(self) -> None:
        situation = dict(
            AFTER_KICKOFF, possession='2', possessionText='CHI 30',
            lastPlay={'type': {'text': 'Kickoff'},
                      'start': {'team': {'id': '2'}},
                      'end': {'team': {'id': '3'}}})
        result = bd.extract_situation(_competition(situation))
        assert result['possession'] == 'team'

    def test_kickoff_without_an_end_team_keeps_the_feed_value(self) -> None:
        situation = dict(AFTER_KICKOFF,
                         lastPlay={'type': {'text': 'Kickoff'}})
        result = bd.extract_situation(_competition(situation))
        assert result['possession'] == 'team'

    def test_other_plays_keep_the_feed_value(self) -> None:
        situation = dict(LIVE_SITUATION, lastPlay={
            'type': {'text': 'Sack'}, 'end': {'team': {'id': '3'}}})
        result = bd.extract_situation(_competition(situation))
        assert result['possession'] == 'opponent'


class TestFieldMarkers:
    def test_our_offense_moves_right(self) -> None:
        assert bd.field_markers(30, 10, 'team') == (30, 40)

    def test_their_offense_moves_left(self) -> None:
        assert bd.field_markers(66, 11, 'opponent') == (66, 55)

    def test_goal_to_go_stops_at_the_goal_line(self) -> None:
        assert bd.field_markers(95, 10, 'team') == (95, 100)
        assert bd.field_markers(4, 10, 'opponent') == (4, 0)

    def test_window_centres_on_the_yards_to_gain(self) -> None:
        # 48 yards wide; midpoint of 66 and 55 is 60.5
        assert bd.field_window(66, 55) == 36

    def test_window_stops_inside_each_end_zone(self) -> None:
        assert bd.field_window(2, 12) == -8
        assert bd.field_window(96, 100) == 60


class TestFieldGoalDistance:
    def test_reads_the_distance_from_the_play(self) -> None:
        play = 'C.Santos 42 yard field goal is GOOD, Center-S.Daly.'
        assert bd.field_goal_distance(play) == 42

    def test_other_plays_have_no_distance(self) -> None:
        assert bd.field_goal_distance('J.Allen sacked at BUF 34') is None
        assert bd.field_goal_distance(None) is None


class _Panel:
    """Stands in for ScoreboardManager: keeps the frame so tests can read
    the pixels a screen lit, and the text it wrote."""

    def __init__(self) -> None:
        self.frame = Image.new('RGB', (96, 48))
        self.texts: list[tuple] = []
        self.swaps: list[Image.Image] = []

    def clear_canvas(self) -> None:
        self.frame.paste((0, 0, 0), (0, 0, 96, 48))
        self.texts = []

    def fill_canvas(self, r: int, g: int, b: int) -> None:
        self.frame.paste((r, g, b), (0, 0, 96, 48))

    def draw_pixel(self, x: int, y: int, r: int, g: int, b: int) -> None:
        if 0 <= x < 96 and 0 <= y < 48:
            self.frame.putpixel((int(x), int(y)), (r, g, b))

    def set_image(self, image: Image.Image, x: int = 0, y: int = 0) -> None:
        self.frame.paste(image.convert('RGB'), (x, y))

    def draw_text(self, font, x, y, color, text) -> None:
        self.texts.append((font, x, y, color, text))

    def get_frame_copy(self) -> Image.Image:
        return self.frame.copy()

    def swap_canvas(self) -> None:
        self.swaps.append((self.frame.copy(), [t[4] for t in self.texts]))


def _display(monkeypatch, config=None):
    import teams
    monkeypatch.setattr(teams, 'load_user_config', lambda: config or {})
    monkeypatch.setattr(bd.time, 'sleep', lambda s: None)
    return bd.BearsDisplay(_Panel())


LIVE_SCORE = {
    'status': 'STATUS_IN_PROGRESS', 'state': 'in', 'game_time': '10:38 - 1st',
    'bears_score': '7', 'opp_score': '0', 'opponent_abbr': 'BUF',
    'possession': 'opponent', 'down_distance': '3RD & 11 BUF 34',
    'down_text': '3RD & 11', 'spot': 'BUF 34', 'ball_on': 66, 'to_go': 11,
    'is_red_zone': False, 'last_play': None,
}


class TestFieldScreen:
    def test_lines_sit_at_two_pixels_a_yard(self, monkeypatch) -> None:
        d = _display(monkeypatch)
        d._draw_field_content(LIVE_SCORE)
        frame = d.manager.frame
        # window starts at yard 36: scrimmage (66) x=60, line to gain (55) x=38
        assert frame.getpixel((60, 12)) == bd.SCRIMMAGE_BLUE
        assert frame.getpixel((38, 12)) == Colors_yellow()

    def test_writes_score_clock_down_and_spot(self, monkeypatch) -> None:
        d = _display(monkeypatch)
        d._draw_field_content(LIVE_SCORE)
        written = [t[4] for t in d.manager.texts]
        assert 'CHI 7' in written
        assert '0 BUF' in written
        assert 'Q1 10:38' in written
        assert '3RD & 11' in written
        assert 'BUF 34' in written

    def test_opponent_end_zone_shows_when_the_ball_is_near_it(
            self, monkeypatch) -> None:
        import teams
        d = _display(monkeypatch)
        score = dict(LIVE_SCORE, possession='team', ball_on=88, to_go=8)
        d._draw_field_content(score)
        # window starts at yard 60, so the goal line is x=80
        assert (d.manager.frame.getpixel((88, 20))
                == teams.NFL_TEAMS['bills'].primary_color)

    def test_red_zone_is_red_for_every_team(self, monkeypatch) -> None:
        # The bottom line sits on black, so a red team needs no yellow
        # stand-in (which would match the normal colour of the spot)
        for slug in ('bears', 'chiefs', '49ers'):
            d = _display(monkeypatch, {'nfl_team': slug})
            d._draw_field_content(dict(LIVE_SCORE, is_red_zone=True))
            colors = {t[4]: t[3] for t in d.manager.texts}
            assert colors['3RD & 11'] == bd.RED_ZONE_RED, slug
            assert colors['BUF 34'] == bd.RED_ZONE_RED, slug

    def test_clock_keeps_clear_of_two_double_digit_scores(
            self, monkeypatch) -> None:
        d = _display(monkeypatch)
        d._draw_field_content(
            dict(LIVE_SCORE, bears_score='14', opp_score='10'))
        ink = {t[4]: (t[1], t[1] + len(t[4]) * {'tiny': 5, 'micro': 4}[t[0]]
                      - 2) for t in d.manager.texts if t[2] == 7}
        assert ink['CHI 14'][0] == 0
        assert ink['10 BUF'][1] == 95
        assert ink['Q1 10:38'][0] - ink['CHI 14'][1] >= 4
        assert ink['10 BUF'][0] - ink['Q1 10:38'][1] >= 4


def Colors_yellow():
    from scoreboard_config import Colors
    return Colors.YELLOW


class TestClockText:
    def test_quarter_goes_first(self) -> None:
        assert bd.compact_game_clock('10:38 - 1st') == 'Q1 10:38'
        assert bd.compact_game_clock('0:42 - 4th') == 'Q4 0:42'

    def test_overtime_and_breaks(self) -> None:
        assert bd.compact_game_clock('3:10 - OT') == 'OT 3:10'
        assert bd.compact_game_clock('Halftime') == 'HALFTIME'
        assert bd.compact_game_clock('End of 3rd') == 'END 3RD'


class TestRotation:
    def test_score_screen_goes_first(self) -> None:
        assert not bd.show_field_screen(0, LIVE_SCORE)
        assert not bd.show_field_screen(bd.FIELD_ROTATE_FRAMES - 1, LIVE_SCORE)

    def test_field_screen_takes_the_next_turn(self) -> None:
        assert bd.show_field_screen(bd.FIELD_ROTATE_FRAMES, LIVE_SCORE)
        assert not bd.show_field_screen(
            bd.FIELD_ROTATE_FRAMES * 2, LIVE_SCORE)

    def test_no_ball_spot_holds_the_score_screen(self) -> None:
        halftime = dict(LIVE_SCORE, ball_on=None)
        assert not bd.show_field_screen(bd.FIELD_ROTATE_FRAMES, halftime)

    def test_game_loop_draws_both_screens(self, monkeypatch) -> None:
        d = bd.BearsDisplay.__new__(bd.BearsDisplay)
        d.manager = _Panel()
        d.live_update_interval = 10 ** 9
        drawn: list[str] = []
        monkeypatch.setattr(
            d, '_get_current_scores', lambda g, gid: dict(LIVE_SCORE))
        monkeypatch.setattr(
            d, '_maybe_play_win_celebration', lambda sd, played: played)
        monkeypatch.setattr(d, '_draw_sweater_header', lambda: None)
        monkeypatch.setattr(d, '_draw_live_content',
                            lambda *a, **k: drawn.append('score'))
        monkeypatch.setattr(d, '_draw_field_content',
                            lambda *a, **k: drawn.append('field'))
        monkeypatch.setattr(bd.time, 'sleep', lambda s: None)
        clock = iter(range(10 ** 6))
        monkeypatch.setattr(bd.time, 'time', lambda: next(clock))
        monkeypatch.setattr(bd, 'is_shutdown_requested', lambda: False)
        d._display_game_day({'id': '1'}, bd.FIELD_ROTATE_FRAMES * 5)
        n = bd.FIELD_ROTATE_FRAMES
        assert drawn[:n] == ['score'] * n
        assert drawn[n:2 * n] == ['field'] * n


class TestScoringAnimations:
    def test_touchdown_names_the_team_and_the_new_score(
            self, monkeypatch) -> None:
        d = _display(monkeypatch)
        d._play_scoring_celebration(7, dict(LIVE_SCORE, bears_score='14'))
        shown = {t for _, texts in d.manager.swaps for t in texts}
        assert {'TOUCHDOWN!', 'BEARS', '14 - 0'} <= shown

    def test_touchdown_team_name_clears_crest_and_referee_for_every_team(
            self, monkeypatch) -> None:
        import teams
        for slug, pack in teams.NFL_TEAMS.items():
            d = _display(monkeypatch, {'nfl_team': slug})
            d._play_scoring_celebration(6, dict(LIVE_SCORE, bears_score='6'))
            name = pack.short_name.upper()
            font, x, _, color, _ = next(
                t for t in reversed(d.manager.texts) if t[4] == name)
            assert color == d.TEXT_WHITE
            ink_end = x + {'small_bold': 6, 'tiny_bold': 5}[font] * len(name) - 2
            # crest ends at x22, the referee's arm is at x79
            assert x >= 26 and ink_end <= 75, (slug, font, x, ink_end)

    def test_touchdown_team_name_has_a_shadow(self, monkeypatch) -> None:
        # white on the Chargers' light blue needs the dark edge
        d = _display(monkeypatch, {'nfl_team': 'chargers'})
        d._play_scoring_celebration(6, dict(LIVE_SCORE, bears_score='6'))
        drawn = [t for t in d.manager.texts if t[4] == 'CHARGERS']
        assert [t[3] for t in drawn] == [(0, 0, 0), d.TEXT_WHITE]
        assert (drawn[0][1], drawn[0][2]) == (drawn[1][1] + 1, drawn[1][2] + 1)

    def test_field_goal_ball_ends_between_the_uprights(
            self, monkeypatch) -> None:
        d = _display(monkeypatch)
        d._play_scoring_celebration(3, dict(LIVE_SCORE, bears_score='10'))
        flight = [f for f, texts in d.manager.swaps if not texts]
        assert flight, 'the kick is drawn before any text'
        last = flight[-1]
        ball = [(x, y) for x in range(96) for y in range(34)
                if last.getpixel((x, y)) == bd.BearsDisplay.FOOTBALL_BROWN]
        assert ball
        assert all(37 < x < 59 and y < 24 for x, y in ball)

    def test_field_goal_gives_the_distance_when_the_play_has_it(
            self, monkeypatch) -> None:
        d = _display(monkeypatch)
        score = dict(LIVE_SCORE, bears_score='10',
                     last_play='C.Santos 42 yard field goal is GOOD.')
        d._play_scoring_celebration(3, score)
        shown = {t for _, texts in d.manager.swaps for t in texts}
        assert "IT'S" in shown and 'GOOD!' in shown
        assert '42 YD FG  CHI 10-0' in shown

    def test_field_goal_without_a_distance_shows_the_score(
            self, monkeypatch) -> None:
        d = _display(monkeypatch)
        d._play_scoring_celebration(3, dict(LIVE_SCORE, bears_score='10'))
        shown = {t for _, texts in d.manager.swaps for t in texts}
        assert 'CHI 10 - BUF 0' in shown

    def test_safety_keeps_the_text_flash(self, monkeypatch) -> None:
        d = _display(monkeypatch)
        d._play_scoring_celebration(2, dict(
            LIVE_SCORE, bears_score='9',
            last_play='J.Allen sacked in End Zone for -7 yards, SAFETY.'))
        shown = {t for _, texts in d.manager.swaps for t in texts}
        assert 'SAFETY!' in shown

    def test_two_point_conversion_is_not_called_a_safety(
            self, monkeypatch) -> None:
        d = _display(monkeypatch)
        d._play_scoring_celebration(2, dict(
            LIVE_SCORE, bears_score='8',
            last_play='C.Williams pass to DJ Moore for 9 yards, TOUCHDOWN. '
                      'TWO-POINT CONVERSION ATTEMPT. C.Williams pass to '
                      'C.Kmet is complete. ATTEMPT SUCCEEDS.'))
        shown = {t for _, texts in d.manager.swaps for t in texts}
        assert 'TWO-POINT GOOD!' in shown
        assert 'SAFETY!' not in shown

    def test_no_score_data_falls_back_to_the_text_flash(
            self, monkeypatch) -> None:
        d = _display(monkeypatch)
        d._play_scoring_celebration(7)
        shown = {t for _, texts in d.manager.swaps for t in texts}
        assert 'TOUCHDOWN!' in shown

    def test_extra_point_plays_nothing(self, monkeypatch) -> None:
        # The touchdown animation has just run; the point after arrives
        # on a later poll and needs no flash of its own
        d = _display(monkeypatch)
        d._play_scoring_celebration(1, dict(LIVE_SCORE, bears_score='14'))
        d._play_scoring_celebration(1)
        assert d.manager.swaps == []


class TestLivePoll:
    def test_live_game_is_polled_every_15_seconds(self, monkeypatch) -> None:
        # ESPN caches the scoreboard for up to 10 s, so faster gains little
        assert _display(monkeypatch).live_update_interval == 15
