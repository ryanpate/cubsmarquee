"""League-wide NFL scoreboard: ESPN parsing, ordering, paging, rotation"""

from __future__ import annotations

import json
import os
from unittest.mock import MagicMock, patch

import nfl_scores_display as nsd

DATA = os.path.join(os.path.dirname(__file__), 'data')


def _payload() -> dict:
    """ESPN's NFL scoreboard for week 16 of 2026, recorded 2026-12-26:
    four finals and twelve games still to play"""
    with open(os.path.join(DATA, 'nfl_scoreboard.json')) as f:
        return json.load(f)


def _event(state='in', name='STATUS_IN_PROGRESS', period=3, clock='5:12',
           away=('KC', '24'), home=('BUF', '17'),
           date='2026-12-27T18:00Z') -> dict:
    return {
        'date': date,
        'competitions': [{
            'status': {'period': period, 'displayClock': clock,
                       'type': {'name': name, 'state': state}},
            'competitors': [
                {'homeAway': 'home', 'score': home[1],
                 'team': {'abbreviation': home[0]}},
                {'homeAway': 'away', 'score': away[1],
                 'team': {'abbreviation': away[0]}},
            ]}]}


def _one(**kwargs) -> dict:
    return nsd.parse_scoreboard({'events': [_event(**kwargs)]})[0]


# --- Parsing --------------------------------------------------------------

def test_every_game_of_the_week_is_parsed():
    assert len(nsd.parse_scoreboard(_payload())) == 16


def test_a_final_has_both_teams_and_scores_away_first():
    games = nsd.parse_scoreboard(_payload())
    game = next(g for g in games if g['home'] == 'CHI')
    assert (game['away'], game['away_score']) == ('GB', 19)
    assert game['home_score'] == 21
    assert game['state'] == 'post'
    assert game['status'] == ('FINAL',)


def test_an_upcoming_game_shows_day_and_central_kickoff():
    games = nsd.parse_scoreboard(_payload())
    game = next(g for g in games if g['home'] == 'IND')
    # 21:30Z on Saturday the 26th is 3:30 PM Central
    assert game['status'] == ('SAT', '3:30')
    assert game['away_score'] is None and game['home_score'] is None


def test_a_night_game_keeps_its_local_day():
    # 01:15Z on Tuesday is Monday night in Chicago
    game = _one(state='pre', name='STATUS_SCHEDULED', period=0,
                clock='0:00', date='2026-12-29T01:15Z')
    assert game['status'] == ('MON', '7:15')


def test_a_live_game_shows_quarter_and_clock():
    assert _one()['status'] == ('Q3 5:12',)


def test_halftime():
    assert _one(name='STATUS_HALFTIME', period=2,
                clock='0:00')['status'] == ('HALF',)


def test_end_of_a_quarter():
    assert _one(name='STATUS_END_PERIOD', period=1,
                clock='0:00')['status'] == ('END Q1',)


def test_live_overtime():
    assert _one(period=5, clock='7:03')['status'] == ('OT 7:03',)


def test_a_final_in_overtime_is_f_ot():
    assert _one(state='post', name='STATUS_FINAL', period=5,
                clock='0:00')['status'] == ('F/OT',)


def test_a_postponed_game_has_no_scores():
    game = _one(state='post', name='STATUS_POSTPONED', period=0,
                clock='0:00', away=('KC', '0'), home=('BUF', '0'))
    assert game['status'] == ('PPD',)
    assert game['away_score'] is None


def test_an_event_without_two_teams_is_skipped():
    broken = _event()
    broken['competitions'][0]['competitors'].pop()
    assert nsd.parse_scoreboard({'events': [broken, _event()]}) == [
        nsd.parse_scoreboard({'events': [_event()]})[0]]


# --- Ordering -------------------------------------------------------------

def test_live_games_come_first_then_upcoming_then_finals():
    payload = {'events': [
        _event(state='post', name='STATUS_FINAL', period=4,
               away=('GB', '19'), home=('CHI', '21'),
               date='2026-12-25T18:00Z'),
        _event(state='pre', name='STATUS_SCHEDULED', period=0,
               away=('NYG', '0'), home=('DET', '0'),
               date='2026-12-29T01:15Z'),
        _event(state='pre', name='STATUS_SCHEDULED', period=0,
               away=('TB', '0'), home=('ATL', '0'),
               date='2026-12-27T18:00Z'),
        _event(),
    ]}
    order = [g['home'] for g in nsd.parse_scoreboard(payload)]
    assert order == ['BUF', 'ATL', 'DET', 'CHI']


# --- Header ---------------------------------------------------------------

def test_header_names_the_week():
    assert nsd.week_label(_payload()) == 'NFL WEEK 16'


def test_header_in_the_playoffs():
    assert nsd.week_label(
        {'season': {'type': 3}, 'week': {'number': 2}}) == 'NFL PLAYOFFS'


def test_header_in_the_preseason():
    assert nsd.week_label(
        {'season': {'type': 1}, 'week': {'number': 2}}) == 'NFL PRESEASON'


def test_header_without_week_data():
    assert nsd.week_label({}) == 'NFL SCORES'


# --- Paging ---------------------------------------------------------------

def test_a_full_week_is_eight_pages():
    assert nsd.page_count(16) == 8


def test_an_odd_number_of_games_gets_a_last_short_page():
    assert nsd.page_count(13) == 7


# --- The screen -----------------------------------------------------------

def _display(payload):
    manager = MagicMock()
    display = nsd.NFLScoresDisplay(manager)
    display._fetch = lambda: payload
    return display, manager


def test_one_pass_shows_every_page_once():
    display, manager = _display(_payload())
    with patch.object(nsd.time, 'sleep'):
        assert display.display_scores() is True
    assert manager.swap_canvas.call_count == 8


def test_each_page_is_held_for_the_page_time():
    display, _ = _display(_payload())
    with patch.object(nsd.time, 'sleep') as sleep:
        display.display_scores()
    assert sum(call.args[0] for call in sleep.call_args_list) == (
        8 * nsd.PAGE_SECONDS)


def test_nothing_is_drawn_when_espn_is_unreachable():
    display, manager = _display(None)
    assert display.display_scores() is False
    assert manager.swap_canvas.call_count == 0


def test_nothing_is_drawn_in_a_week_with_no_games():
    display, manager = _display({'events': []})
    assert display.display_scores() is False
    assert manager.swap_canvas.call_count == 0


def test_the_losing_score_of_a_final_is_dimmed():
    display, manager = _display({'events': [
        _event(state='post', name='STATUS_FINAL', period=4,
               away=('GB', '19'), home=('CHI', '21'))]})
    with patch.object(nsd.time, 'sleep'):
        display.display_scores()
    color_of = {call.args[4]: call.args[3]
                for call in manager.draw_text.call_args_list}
    assert color_of['19'] == nsd.GRAY
    assert color_of['21'] == nsd.WHITE


def test_live_scores_are_both_full_brightness():
    display, manager = _display({'events': [_event()]})
    with patch.object(nsd.time, 'sleep'):
        display.display_scores()
    color_of = {call.args[4]: call.args[3]
                for call in manager.draw_text.call_args_list}
    assert color_of['24'] == color_of['17'] == nsd.WHITE


def test_a_fetch_error_is_reported_as_unreachable():
    display = nsd.NFLScoresDisplay(MagicMock())
    with patch.object(nsd, 'retry_http_request',
                      side_effect=RuntimeError('down')):
        assert display._fetch() is None


# --- Rotation -------------------------------------------------------------

def _rotation_handler(config):
    import off_season_handler as osh
    h = osh.OffSeasonHandler.__new__(osh.OffSeasonHandler)
    off = {key: False for key in osh.OffSeasonHandler._load_config(h)
           if key.startswith('enable_')}
    h.config = {**off, **config}
    h.rotation_schedule = MagicMock()
    h._mlb_in_progress = lambda: False
    h.holiday_display = MagicMock()
    h.bears_display, h.more_bears_displays = MagicMock(), []
    h.ncaab_display, h.more_ncaab_displays = MagicMock(), []
    h.nfl_scores_display = MagicMock()
    return h


def test_the_league_scoreboard_is_on_by_default():
    import off_season_handler as osh
    h = osh.OffSeasonHandler.__new__(osh.OffSeasonHandler)
    assert osh.OffSeasonHandler._load_config(h)['enable_nfl_scores'] is True


def test_rotation_shows_league_scores_in_football_season():
    h = _rotation_handler({'enable_nfl_scores': True})
    h._display_rotation_cycle()
    assert h.nfl_scores_display.display_scores.call_count == 1


def test_rotation_skips_league_scores_out_of_season():
    h = _rotation_handler({'enable_nfl_scores': True})
    h.bears_display.has_game_within.return_value = False
    h._display_rotation_cycle()
    assert h.nfl_scores_display.display_scores.call_count == 0


def test_rotation_skips_league_scores_when_switched_off():
    h = _rotation_handler({'enable_nfl_scores': False})
    h._display_rotation_cycle()
    assert h.nfl_scores_display.display_scores.call_count == 0


def test_league_scores_work_with_the_team_game_screen_off():
    h = _rotation_handler({'enable_nfl_scores': True, 'enable_bears': False})
    h._display_rotation_cycle()
    assert h.nfl_scores_display.display_scores.call_count == 1
    assert h.bears_display.display_bears_info.call_count == 0
