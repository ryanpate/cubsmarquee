"""NHL: team packs, ESPN parsing, the team screens and the league scroll"""

from __future__ import annotations

import json
import os
from unittest.mock import MagicMock, patch

import pendulum
import pytest

import nhl_display as nd
import teams

DATA = os.path.join(os.path.dirname(__file__), 'data')
HAWKS = teams.NHL_TEAMS['blackhawks']


def _fixture(name: str) -> dict:
    with open(os.path.join(DATA, name)) as f:
        return json.load(f)


def _at(text: str):
    return pendulum.parse(text, tz='America/Chicago')


# --- Team packs -----------------------------------------------------------

def test_every_nhl_team_has_a_pack():
    assert len(teams.NHL_TEAMS) == 32


def test_each_division_has_eight_teams():
    for division in teams.NHL_DIVISIONS:
        members = [p for p in teams.NHL_TEAMS.values()
                   if p.division == division]
        assert len(members) == 8, division


def test_packs_match_espns_divisions():
    """The recorded standings are the authority on who plays where"""
    by_id = {p.espn_team_id: p for p in teams.NHL_TEAMS.values()}
    for conference in _fixture('nhl_standings.json')['children']:
        for division in conference['children']:
            name = division['name'].replace(' Division', '').upper()
            for entry in division['standings']['entries']:
                pack = by_id[entry['team']['id']]
                assert pack.division == name, pack.slug
                assert pack.abbrev == entry['team']['abbreviation'], pack.slug


@pytest.mark.parametrize('slug', sorted(teams.NHL_TEAMS))
def test_pack_is_usable(slug):
    pack = teams.NHL_TEAMS[slug]
    assert pack.slug == slug
    assert os.path.exists(pack.logo_path), pack.logo_path
    # The header is drawn in the 7 px bold font across a 96 px panel
    assert len(pack.header_name) <= 13 and pack.header_name.isupper()


def test_the_default_team_is_the_blackhawks():
    assert teams.get_active_nhl_team({}).slug == 'blackhawks'


def test_the_configured_team_is_used():
    assert teams.get_active_nhl_team({'nhl_team': 'blues'}).abbrev == 'STL'


def test_an_unknown_team_falls_back_to_the_default():
    assert teams.get_active_nhl_team({'nhl_team': 'nope'}).slug == 'blackhawks'


# --- Status text ----------------------------------------------------------

def _status(state='in', name='STATUS_IN_PROGRESS', period=2, clock='12:44',
            detail='12:44 - 2nd') -> dict:
    return {'period': period, 'displayClock': clock,
            'type': {'state': state, 'name': name, 'shortDetail': detail}}


def test_live_status_names_the_period_and_clock():
    assert nd.status_text(_status(), '') == '2ND 12:44'


def test_intermission():
    assert nd.status_text(_status(name='STATUS_END_PERIOD', period=1,
                                  clock='0:00'), '') == 'END 1ST'


def test_live_overtime_and_shootout():
    assert nd.status_text(_status(period=4, clock='3:10'), '') == 'OT 3:10'
    assert nd.status_text(_status(period=5, clock='0:00',
                                  detail='Shootout'), '') == 'SO'


def test_final_states():
    final = dict(state='post', name='STATUS_FINAL', clock='0:00')
    assert nd.status_text(_status(period=3, detail='Final', **final),
                          '') == 'FINAL'
    assert nd.status_text(_status(period=4, detail='Final/OT', **final),
                          '') == 'F/OT'
    assert nd.status_text(_status(period=5, detail='Final/SO', **final),
                          '') == 'F/SO'
    assert nd.status_text(_status(period=5, detail='Final/2OT', **final),
                          '') == 'F/2OT'


def test_upcoming_status_is_the_central_puck_drop():
    status = _status(state='pre', name='STATUS_SCHEDULED', period=0)
    # 00:00Z on the 27th is 6 PM Saturday in Chicago
    assert nd.status_text(status, '2026-12-27T00:00Z') == 'SAT 6:00'


def test_a_postponed_game():
    assert nd.status_text(_status(state='post', name='STATUS_POSTPONED',
                                  period=0, detail='Postponed'), '') == 'PPD'


# --- One game -------------------------------------------------------------

def _recorded(short_name: str) -> dict:
    return next(e for e in _fixture('nhl_scoreboard_finals.json')['events']
                if e['shortName'] == short_name)


def test_a_final_is_read_from_the_teams_side():
    islanders = teams.NHL_TEAMS['islanders'].espn_team_id
    game = nd.parse_game(_recorded('BOS @ NYI'), islanders)
    assert (game['team_score'], game['opp_score']) == (5, 2)
    assert game['opp_abbr'] == 'BOS'
    assert game['home'] is True
    assert game['state'] == 'post' and game['status'] == 'FINAL'
    assert game['team_lines'] == [2, 2, 1]
    assert game['opp_lines'] == [0, 1, 1]


def test_shots_are_the_other_goalies_saves_plus_goals():
    islanders = teams.NHL_TEAMS['islanders'].espn_team_id
    game = nd.parse_game(_recorded('BOS @ NYI'), islanders)
    # Boston's goalie made 19 saves and let in 5
    assert game['team_shots'] == 24
    assert game['opp_shots'] == 19


def test_a_shootout_win_counts_in_the_score_but_not_the_shots():
    blues = teams.NHL_TEAMS['blues'].espn_team_id
    game = nd.parse_game(_recorded('STL @ TB'), blues)
    assert (game['team_score'], game['opp_score']) == (2, 1)
    assert game['status'] == 'F/SO'
    assert game['home'] is False
    assert game['team_lines'] == [1, 0, 0, 0, 1]
    assert game['team_shots'] == 32   # 31 saves by Tampa plus one goal


def test_an_upcoming_schedule_game_has_no_scores_or_shots():
    event = next(e for e in _fixture('nhl_schedule.json')['events']
                 if e['shortName'] == 'PHI @ CHI')
    game = nd.parse_game(event, HAWKS.espn_team_id)
    assert game['team_score'] is None and game['opp_score'] is None
    assert game['team_shots'] is None
    assert game['opp_abbr'] == 'PHI' and game['home'] is True
    assert game['status'] == 'SUN 2:00'


def test_a_finished_schedule_game_reads_its_score_objects():
    event = next(e for e in _fixture('nhl_schedule.json')['events']
                 if e['shortName'] == 'OTT @ CHI')
    game = nd.parse_game(event, HAWKS.espn_team_id)
    assert (game['team_score'], game['opp_score']) == (2, 5)


def test_period_columns():
    assert nd.period_columns(3) == ['1', '2', '3']
    assert nd.period_columns(4) == ['1', '2', '3', 'OT']
    assert nd.period_columns(5, shootout=True) == ['1', '2', '3', 'OT', 'SO']


# --- Which game, and is it hockey season ----------------------------------

EVENTS = _fixture('nhl_schedule.json')['events']


def test_on_a_game_day_the_current_game_is_todays():
    game = nd.current_game(EVENTS, _at('2026-12-27 09:00'))
    assert game['shortName'] == 'PHI @ CHI'


def test_a_late_game_stays_current_past_midnight():
    # VGK @ CHI drops the puck at 7 PM on the 29th
    game = nd.current_game(EVENTS, _at('2026-12-30 00:30'))
    assert game['shortName'] == 'VGK @ CHI'


def test_there_is_no_current_game_on_an_off_day():
    assert nd.current_game(EVENTS, _at('2026-12-28 12:00')) is None


def test_the_next_game_is_the_first_one_still_to_come():
    game = nd.next_game(EVENTS, _at('2026-12-28 12:00'))
    assert game['shortName'] == 'VGK @ CHI'


def test_in_season_when_a_game_is_near():
    assert nd.in_season(EVENTS, _at('2026-12-26 12:00')) is True


def test_out_of_season_when_no_game_is_near():
    assert nd.in_season(EVENTS, _at('2026-07-15 12:00')) is False


# --- Standings ------------------------------------------------------------

def test_standings_are_the_teams_division_in_points_order():
    table = nd.parse_standings(_fixture('nhl_standings.json'),
                               HAWKS.espn_team_id)
    assert table['division'] == 'CENTRAL'
    assert [r['abbrev'] for r in table['rows']] == [
        'MIN', 'COL', 'DAL', 'NSH', 'STL', 'UTA', 'WPG', 'CHI']
    last = table['rows'][-1]
    assert last == {'position': 8, 'abbrev': 'CHI', 'record': '13-21-2',
                    'points': 28, 'is_team': True}
    assert sum(r['is_team'] for r in table['rows']) == 1


def test_standings_for_a_team_espn_does_not_list():
    assert nd.parse_standings(_fixture('nhl_standings.json'), '0') is None


# --- The team display -----------------------------------------------------

def _display(now='2026-12-27 09:00', scoreboard=None):
    manager = MagicMock()
    display = nd.HockeyDisplay(manager, HAWKS)
    display.schedule = _fixture('nhl_schedule.json')
    display._schedule_fetched = 1e18     # never refetch
    display._now = lambda: _at(now)
    display._fetch_scoreboard = lambda date: scoreboard
    return display, manager


def _texts(manager) -> list[str]:
    return [call.args[4] for call in manager.draw_text.call_args_list]


def _live_event(state='in', name='STATUS_IN_PROGRESS') -> dict:
    return {
        'id': '401893005', 'date': '2026-12-27T20:00Z',
        'shortName': 'PHI @ CHI',
        'competitions': [{
            'status': _status(state=state, name=name),
            'competitors': [
                {'homeAway': 'home', 'score': '3',
                 'linescores': [{'value': 2.0}, {'value': 1.0}],
                 'statistics': [{'name': 'saves', 'displayValue': '17'},
                                {'name': 'goals', 'displayValue': '3'}],
                 'team': {'id': '4', 'abbreviation': 'CHI'}},
                {'homeAway': 'away', 'score': '2',
                 'linescores': [{'value': 1.0}, {'value': 1.0}],
                 'statistics': [{'name': 'saves', 'displayValue': '21'},
                                {'name': 'goals', 'displayValue': '2'}],
                 'team': {'id': '15', 'abbreviation': 'PHI'}},
            ]}]}


def test_the_display_is_in_season_in_december():
    assert _display()[0].has_game_within() is True


def test_no_live_game_before_the_puck_drops():
    display, _ = _display(scoreboard={'events': [
        _live_event(state='pre', name='STATUS_SCHEDULED')]})
    assert display.live_game() is None


def test_a_live_game_is_reported_from_the_scoreboard():
    display, _ = _display(now='2026-12-27 15:00',
                          scoreboard={'events': [_live_event()]})
    assert display.live_game() is not None


def test_no_live_game_on_an_off_day_without_asking_espn():
    display, _ = _display(now='2026-12-28 12:00')
    display._fetch_scoreboard = MagicMock()
    assert display.live_game() is None
    assert display._fetch_scoreboard.call_count == 0


def test_the_scoreboard_is_asked_for_the_games_eastern_date():
    display, _ = _display(now='2026-12-30 00:30')
    display._fetch_scoreboard = MagicMock(return_value=None)
    display.live_game()
    # 7 PM Central on the 29th is still the 29th in New York
    display._fetch_scoreboard.assert_called_once_with('20261229')


def test_the_up_next_card_names_the_opponent_and_time():
    display, manager = _display(now='2026-12-28 12:00')
    with patch.object(nd.time, 'sleep'):
        display.display_game_info(duration=1)
    drawn = _texts(manager)
    assert 'UP NEXT' in drawn
    assert 'TUE DEC 29 7:00 PM' in drawn
    assert '13-21-2  8TH CENTRAL' in drawn


def test_the_live_screen_shows_score_period_and_shots():
    display, manager = _display(now='2026-12-27 15:00',
                                scoreboard={'events': [_live_event()]})
    with patch.object(nd.time, 'sleep'):
        display.display_game_info(duration=1)
    drawn = _texts(manager)
    assert {'3', '2', '2ND', '12:44'} <= set(drawn)
    # Chicago: 21 Flyers saves plus 3 goals; Flyers: 17 plus 2
    assert 'SOG 24-19' in drawn


def test_the_final_screen_shows_the_period_box():
    final = _live_event(state='post', name='STATUS_FINAL')
    final['competitions'][0]['status'] = _status(
        state='post', name='STATUS_FINAL', period=3, clock='0:00',
        detail='Final')
    display, manager = _display(now='2026-12-27 18:00',
                                scoreboard={'events': [final]})
    with patch.object(nd.time, 'sleep'):
        display.display_game_info(duration=1)
    drawn = _texts(manager)
    assert 'FINAL' in drawn
    assert {'CHI', 'PHI', 'T'} <= set(drawn)


def test_the_live_takeover_ends_when_the_game_does():
    states = iter([{'events': [_live_event()]},
                   {'events': [_live_event(state='post',
                                           name='STATUS_FINAL')]}])
    display, manager = _display(now='2026-12-27 15:00')
    display._fetch_scoreboard = lambda date: next(states)
    with patch.object(nd.time, 'sleep'), \
            patch.object(nd, 'LIVE_POLL_SECONDS', 0):
        display.display_game_info(loop_until_final=True)
    assert manager.swap_canvas.call_count >= 1


def test_the_live_takeover_gives_way_when_asked():
    display, manager = _display(now='2026-12-27 15:00',
                                scoreboard={'events': [_live_event()]})
    with patch.object(nd.time, 'sleep'):
        display.display_game_info(loop_until_final=True,
                                  yield_to=lambda: True)
    assert manager.swap_canvas.call_count <= 1


def test_standings_pages_cover_the_whole_division():
    display, manager = _display()
    display._fetch_standings = lambda: _fixture('nhl_standings.json')
    with patch.object(nd.time, 'sleep'):
        assert display.display_standings(duration=10) is True
    drawn = set(_texts(manager))
    assert {'MIN', 'CHI', 'CENTRAL', '13-21-2'} <= drawn


def test_standings_draw_nothing_when_espn_is_unreachable():
    display, manager = _display()
    display._fetch_standings = lambda: None
    assert display.display_standings(duration=10) is False
    assert manager.swap_canvas.call_count == 0


# --- League scroll --------------------------------------------------------

def test_the_league_scroll_lists_every_game_tonight():
    manager = MagicMock()
    display = nd.NHLScoresDisplay(manager)
    display._fetch = lambda: _fixture('nhl_scoreboard.json')
    with patch('nfl_scores_display.time.sleep'):
        assert display.display_scores() is True
    drawn = _texts(manager)
    assert drawn.count('SAT 6:00') >= 5      # the 7 PM Eastern starts
    assert 'NHL TODAY' in drawn


def test_the_league_scroll_reads_hockey_finals():
    manager = MagicMock()
    display = nd.NHLScoresDisplay(manager)
    display._fetch = lambda: _fixture('nhl_scoreboard_finals.json')
    with patch('nfl_scores_display.time.sleep'):
        display.display_scores()
    assert {'F/SO', 'F/OT', 'FINAL'} <= set(_texts(manager))


def test_the_league_scroll_uses_hockey_crests():
    display = nd.NHLScoresDisplay(MagicMock())
    assert display._logo('CHI') is not None
    assert display._logo('UTA') is not None


# --- Off-season handler hooks ---------------------------------------------

def _handler(config=None, live=False, mlb_active=False, in_season=True):
    import off_season_handler as osh
    h = osh.OffSeasonHandler.__new__(osh.OffSeasonHandler)
    h.config = config or {}
    h.hockey_display = MagicMock()
    h.hockey_display.live_game.return_value = {'id': '1'} if live else None
    h.hockey_display.has_game_within.return_value = in_season
    h.mlb_game_active = lambda on_error=True: mlb_active
    return h


def test_hockey_screens_are_on_by_default():
    import off_season_handler as osh
    h = osh.OffSeasonHandler.__new__(osh.OffSeasonHandler)
    defaults = osh.OffSeasonHandler._load_config(h)
    for key in ('enable_nhl', 'enable_nhl_scores', 'enable_nhl_standings'):
        assert defaults[key] is True, key


def test_a_live_hockey_game_fills_an_idle_screen():
    assert _handler(live=True).nhl_fills_idle_screen() is True


def test_a_baseball_game_keeps_the_screen_from_hockey():
    assert _handler(live=True, mlb_active=True).nhl_fills_idle_screen() is False


def test_hockey_switched_off_never_takes_over_or_calls_espn():
    h = _handler(config={'enable_nhl': False}, live=True)
    assert h.nhl_fills_idle_screen() is False
    h.hockey_display.live_game.assert_not_called()


def test_a_failed_live_check_reads_as_not_live():
    h = _handler(live=True)
    h.hockey_display.live_game.side_effect = RuntimeError('down')
    assert h._nhl_live() is False


def test_showing_the_live_game_holds_it_until_final():
    h = _handler(live=True)
    gives_way = lambda: False
    h.show_live_nhl(yield_to=gives_way)
    h.hockey_display.display_game_info.assert_called_once_with(
        loop_until_final=True, yield_to=gives_way)


def test_sharing_the_screen_shows_hockey_for_a_fixed_time():
    h = _handler(live=True)
    h.show_live_nhl(duration=90)
    h.hockey_display.display_game_info.assert_called_once_with(duration=90)


# --- Rotation -------------------------------------------------------------

def _rotation(config, in_season=True):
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
    h.hockey_display = MagicMock()
    h.hockey_display.has_game_within.return_value = in_season
    h.nhl_scores_display = MagicMock()
    h._display_rotation_cycle()
    return h


def test_rotation_shows_each_hockey_screen_once():
    h = _rotation({'enable_nhl': True, 'enable_nhl_scores': True,
                   'enable_nhl_standings': True})
    assert h.hockey_display.display_game_info.call_count == 1
    assert h.nhl_scores_display.display_scores.call_count == 1
    assert h.hockey_display.display_standings.call_count == 1


def test_rotation_skips_hockey_out_of_season():
    h = _rotation({'enable_nhl': True, 'enable_nhl_scores': True,
                   'enable_nhl_standings': True}, in_season=False)
    assert h.hockey_display.display_game_info.call_count == 0
    assert h.nhl_scores_display.display_scores.call_count == 0
    assert h.hockey_display.display_standings.call_count == 0


def test_each_hockey_screen_has_its_own_switch():
    h = _rotation({'enable_nhl_scores': True})
    assert h.hockey_display.display_game_info.call_count == 0
    assert h.nhl_scores_display.display_scores.call_count == 1
    assert h.hockey_display.display_standings.call_count == 0


# --- Live games in the off-season loop ------------------------------------

class _Stop(BaseException):
    """Escapes the off-season loop's broad `except Exception`"""


def _off_season(monkeypatch, live):
    """Run one pass of the off-season loop with the given sports live and
    report which live screens it showed, in order"""
    import off_season_handler as osh
    h = osh.OffSeasonHandler.__new__(osh.OffSeasonHandler)
    config = {'display_mode': 'auto', 'zip_code': '62563'}
    h.config = config
    monkeypatch.setattr(h, '_load_config', lambda: dict(config))
    monkeypatch.setattr(osh.time, 'sleep', lambda s: None)
    shown = []
    monkeypatch.setattr(h, '_off_season_nfl_live', lambda: 'nfl' in live)
    monkeypatch.setattr(h, '_nfl_takeover_pending', lambda: False)
    monkeypatch.setattr(h, '_ncaab_live', lambda: 'ncaab' in live)
    monkeypatch.setattr(h, '_ncaab_plays_today', lambda: 'ncaab' in live)
    monkeypatch.setattr(h, '_nhl_live', lambda: 'nhl' in live)
    monkeypatch.setattr(h, '_nhl_plays_today', lambda: 'nhl' in live)
    for sport in ('nfl', 'ncaab', 'nhl'):
        monkeypatch.setattr(
            h, f'show_live_{sport}',
            lambda yield_to=None, duration=None, sport=sport: shown.append(
                (sport, duration, yield_to is not None)))

    def stop(**kwargs):
        raise _Stop()

    # The loop's second pass (or the rotation, with nothing live) ends it
    passes = {'n': 0}

    def load():
        passes['n'] += 1
        if passes['n'] > 1:
            raise _Stop()
        return dict(config)

    monkeypatch.setattr(h, '_load_config', load)
    monkeypatch.setattr(h, '_display_rotation_cycle', stop)
    with pytest.raises(_Stop):
        h.display_off_season_content()
    return shown, osh.OffSeasonHandler.SHARED_LIVE_SECONDS


def test_a_live_hockey_game_alone_holds_the_screen(monkeypatch):
    shown, _ = _off_season(monkeypatch, {'nhl'})
    assert shown == [('nhl', None, True)]


def test_hockey_and_football_live_together_take_turns(monkeypatch):
    shown, share = _off_season(monkeypatch, {'nfl', 'nhl'})
    assert shown == [('nfl', share, False), ('nhl', share, False)]


def test_three_live_sports_all_take_turns(monkeypatch):
    shown, share = _off_season(monkeypatch, {'nfl', 'ncaab', 'nhl'})
    assert [s[0] for s in shown] == ['nfl', 'ncaab', 'nhl']
    assert {s[1] for s in shown} == {share}


def test_football_and_basketball_together_are_unchanged(monkeypatch):
    shown, share = _off_season(monkeypatch, {'nfl', 'ncaab'})
    assert shown == [('nfl', share, False), ('ncaab', share, False)]


def test_nothing_live_goes_to_the_rotation(monkeypatch):
    shown, _ = _off_season(monkeypatch, set())
    assert shown == []
