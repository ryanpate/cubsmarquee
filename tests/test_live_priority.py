"""Which sport holds the screen when games are live at once: a rank per
sport, the best rank wins, equal ranks take turns"""

from __future__ import annotations

import json

import pytest


# ----------------------------------------------------------- settings

class TestRanksFromConfig:
    def test_default_is_baseball_first_and_the_rest_level(self):
        from teams import get_live_priority
        assert get_live_priority({}) == {
            'mlb': 1, 'nfl': 2, 'ncaab': 2, 'nhl': 2}

    def test_saved_ranks_are_used(self):
        from teams import get_live_priority
        saved = {'mlb': 1, 'nfl': 2, 'ncaab': 3, 'nhl': 3}
        assert get_live_priority({'live_priority': saved}) == saved

    def test_old_football_first_switch_still_puts_football_first(self):
        from teams import get_live_priority
        ranks = get_live_priority({'nfl_preempt_mlb': True})
        assert ranks['nfl'] < ranks['mlb'] < ranks['ncaab'] == ranks['nhl']

    def test_saved_ranks_beat_the_old_switch(self):
        from teams import get_live_priority
        saved = {'mlb': 1, 'nfl': 1, 'ncaab': 1, 'nhl': 1}
        config = {'live_priority': saved, 'nfl_preempt_mlb': True}
        assert get_live_priority(config) == saved

    @pytest.mark.parametrize('bad', [0, 5, '2', None, 2.5, True])
    def test_a_bad_rank_falls_back_for_that_sport_only(self, bad):
        from teams import get_live_priority
        ranks = get_live_priority(
            {'live_priority': {'mlb': 3, 'nfl': bad, 'nhl': 4}})
        assert ranks == {'mlb': 3, 'nfl': 2, 'ncaab': 2, 'nhl': 4}


class TestTurnSeconds:
    @pytest.mark.parametrize('saved, expected', [
        (None, 90), (45, 45), (5, 30), (9999, 600), ('abc', 90), ('120', 120)])
    def test_turn_length(self, saved, expected):
        from teams import get_live_turn_seconds
        config = {} if saved is None else {'live_turn_seconds': saved}
        assert get_live_turn_seconds(config) == expected


# ------------------------------------------------------ who holds it

def _handler(monkeypatch, live, mlb_active=False, config=None):
    import off_season_handler as osh
    h = osh.OffSeasonHandler.__new__(osh.OffSeasonHandler)
    h.config = config or {}
    live = set(live)
    monkeypatch.setattr(h, '_sport_live', lambda sport: sport in live)
    monkeypatch.setattr(h, '_sport_plays_today', lambda sport: sport in live)
    monkeypatch.setattr(h, 'mlb_game_active', lambda **k: mlb_active)
    h._live_set = live
    return h


RANKS_FOOTBALL_SECOND = {'mlb': 1, 'nfl': 2, 'ncaab': 3, 'nhl': 3}
RANKS_FOOTBALL_FIRST = {'mlb': 2, 'nfl': 1, 'ncaab': 3, 'nhl': 3}
RANKS_ALL_LEVEL = {'mlb': 1, 'nfl': 1, 'ncaab': 1, 'nhl': 1}


class TestScreenHolders:
    @pytest.mark.parametrize('ranks, live, mlb, expected', [
        (None, [], True, []),
        (None, ['nfl'], False, ['nfl']),
        (None, ['nfl'], True, ['mlb']),
        (None, ['nfl', 'nhl'], False, ['nfl', 'nhl']),
        (None, ['nfl', 'ncaab', 'nhl'], False, ['nfl', 'ncaab', 'nhl']),
        (RANKS_FOOTBALL_SECOND, ['nfl', 'nhl'], False, ['nfl']),
        (RANKS_FOOTBALL_SECOND, ['ncaab', 'nhl'], False, ['ncaab', 'nhl']),
        (RANKS_FOOTBALL_FIRST, ['nfl'], True, ['nfl']),
        (RANKS_FOOTBALL_FIRST, ['nhl'], True, ['mlb']),
        (RANKS_ALL_LEVEL, ['ncaab'], True, ['mlb', 'ncaab']),
    ])
    def test_best_rank_holds_and_equal_ranks_share(
            self, monkeypatch, ranks, live, mlb, expected):
        config = {'live_priority': ranks} if ranks else {}
        h = _handler(monkeypatch, live, mlb_active=mlb, config=config)
        assert h.screen_holders(with_mlb=True) == expected

    def test_baseball_is_left_out_after_its_season(self, monkeypatch):
        h = _handler(monkeypatch, ['nhl'], mlb_active=True)
        assert h.screen_holders(with_mlb=False) == ['nhl']

    def test_baseball_is_not_asked_about_when_nothing_else_is_live(
            self, monkeypatch):
        h = _handler(monkeypatch, [])
        monkeypatch.setattr(h, 'mlb_game_active', lambda **k: 1 / 0)
        assert h.screen_holders(with_mlb=True) == []


def _record_shows(monkeypatch, h):
    shown = []
    for sport in ('nfl', 'ncaab', 'nhl'):
        monkeypatch.setattr(
            h, f'show_live_{sport}',
            lambda sport=sport, **kwargs: shown.append((sport, kwargs)))
    return shown


class TestShowLiveHolders:
    def test_level_sports_take_turns_of_the_chosen_length(self, monkeypatch):
        h = _handler(monkeypatch, ['nfl', 'nhl'],
                     config={'live_turn_seconds': 45})
        shown = _record_shows(monkeypatch, h)
        h.show_live_holders(['nfl', 'nhl'], with_mlb=False)
        assert shown == [('nfl', {'duration': 45}), ('nhl', {'duration': 45})]

    def test_baseball_sharing_the_screen_is_left_to_the_caller(
            self, monkeypatch):
        h = _handler(monkeypatch, ['ncaab'], mlb_active=True,
                     config={'live_priority': RANKS_ALL_LEVEL})
        shown = _record_shows(monkeypatch, h)
        h.show_live_holders(['mlb', 'ncaab'], with_mlb=True)
        assert shown == [('ncaab', {'duration': 90})]

    def test_a_lone_game_with_no_rival_today_runs_to_the_final(
            self, monkeypatch):
        h = _handler(monkeypatch, ['nfl'])
        shown = _record_shows(monkeypatch, h)
        h.show_live_holders(['nfl'], with_mlb=False)
        assert shown == [('nfl', {})]

    def test_a_lone_game_gives_way_when_the_holders_change(self, monkeypatch):
        h = _handler(monkeypatch, ['nhl', 'nfl'],
                     config={'live_priority': RANKS_FOOTBALL_SECOND})
        h._live_set.discard('nfl')      # football has not kicked off yet
        monkeypatch.setattr(h, '_sport_plays_today', lambda s: True)
        shown = _record_shows(monkeypatch, h)
        h.show_live_holders(['nhl'], with_mlb=False)
        (sport, kwargs), = shown
        assert sport == 'nhl'
        assert kwargs['yield_to']() is False
        h._live_set.add('nfl')          # kickoff: football outranks hockey
        h._holders_checked = None       # skip the throttle
        assert kwargs['yield_to']() is True


# ------------------------------------------------- off-season loop

class _Stop(BaseException):
    pass


def test_higher_rank_holds_the_off_season_screen(monkeypatch):
    """Football above hockey: with both live only football is shown,
    where level ranks would have them take turns"""
    import off_season_handler as osh
    h = _handler(monkeypatch, ['nfl', 'nhl'],
                 config={'zip_code': '60613',
                         'live_priority': RANKS_FOOTBALL_SECOND})
    monkeypatch.setattr(h, '_load_config', lambda: dict(h.config))
    monkeypatch.setattr(osh.time, 'sleep', lambda s: None)
    shown = []

    def nfl(**kwargs):
        shown.append(('nfl', kwargs))
        raise _Stop

    monkeypatch.setattr(h, 'show_live_nfl', nfl)
    monkeypatch.setattr(h, 'show_live_nhl',
                        lambda **k: shown.append(('nhl', k)))
    with pytest.raises(_Stop):
        h.display_off_season_content()
    assert [sport for sport, _ in shown] == ['nfl']
    assert 'duration' not in shown[0][1]


# ----------------------------------------------------- baseball season

def _board(monkeypatch, holders):
    import main as m
    from unittest.mock import Mock
    board = m.CubsScoreboard.__new__(m.CubsScoreboard)
    board.manager = Mock()
    board.manager.get_schedule.return_value = []
    board.allstar_display = Mock()
    board.allstar_display.asg_is_live.return_value = False
    board.allstar_display.derby_is_live.return_value = False
    board.off_season_handler = Mock()
    board.off_season_handler.in_season_holders.return_value = holders
    board.off_season_handler.screen_holders.return_value = holders
    board.off_season_handler.config = {'live_priority': RANKS_ALL_LEVEL}
    board._mlb_turn_started = None
    board._gives_way_checked = None
    monkeypatch.setattr(board, '_sleep_interruptibly', lambda s: None)
    return board


class TestBaseballSeasonCycle:
    def test_a_game_that_outranks_baseball_takes_the_cycle(self, monkeypatch):
        board = _board(monkeypatch, ['nfl'])
        board.process_game_cycle()
        board.off_season_handler.show_live_holders.assert_called_once_with(
            ['nfl'], with_mlb=True)
        board.manager.get_schedule.assert_not_called()

    def test_a_screen_that_draws_nothing_still_takes_the_floor(
            self, monkeypatch):
        # A failed schedule fetch returns at once; without the floor the
        # cycle would spin on the liveness checks with a frozen panel
        import main as m
        board = _board(monkeypatch, ['nfl'])
        waits = []
        monkeypatch.setattr(board, '_sleep_interruptibly', waits.append)
        board.process_game_cycle()
        assert waits and waits[0] > m.NFL_PREEMPT_MIN_SECONDS - 1

    def test_baseball_holding_the_screen_runs_the_normal_cycle(
            self, monkeypatch):
        board = _board(monkeypatch, ['mlb'])
        board.process_game_cycle()
        board.off_season_handler.show_live_holders.assert_not_called()
        board.manager.get_schedule.assert_called_once()

    def test_a_shared_screen_gives_the_other_game_then_baseball_a_turn(
            self, monkeypatch):
        board = _board(monkeypatch, ['mlb', 'nhl'])
        board.process_game_cycle()
        board.off_season_handler.show_live_holders.assert_called_once()
        board.manager.get_schedule.assert_called_once()
        assert board._mlb_turn_started is not None


class TestBaseballGivesWay:
    def _clock(self, monkeypatch, start=1000.0):
        import main as m
        clock = {'t': start}
        monkeypatch.setattr(m.time, 'time', lambda: clock['t'])
        return clock

    def test_not_while_baseball_holds_the_screen(self, monkeypatch):
        self._clock(monkeypatch)
        assert _board(monkeypatch, ['mlb'])._mlb_gives_way() is False
        assert _board(monkeypatch, [])._mlb_gives_way() is False

    def test_at_once_to_a_higher_rank(self, monkeypatch):
        self._clock(monkeypatch)
        assert _board(monkeypatch, ['nfl'])._mlb_gives_way() is True

    def test_after_its_turn_when_sharing(self, monkeypatch):
        clock = self._clock(monkeypatch)
        board = _board(monkeypatch, ['mlb', 'nfl'])
        board.off_season_handler.config['live_turn_seconds'] = 60
        board._mlb_turn_started = clock['t']
        assert board._mlb_gives_way() is False
        clock['t'] += 61
        assert board._mlb_gives_way() is True

    def test_baseball_ranked_alone_at_the_top_never_asks_the_other_sports(
            self, monkeypatch):
        # The default. A baseball game then costs no ESPN requests.
        self._clock(monkeypatch)
        board = _board(monkeypatch, ['mlb'])
        board.off_season_handler.config = {}
        assert board._mlb_gives_way() is False
        board.off_season_handler.screen_holders.assert_not_called()

    def test_the_other_sports_are_asked_at_most_every_15_seconds(
            self, monkeypatch):
        clock = self._clock(monkeypatch)
        board = _board(monkeypatch, ['mlb'])
        for _ in range(5):
            board._mlb_gives_way()
            clock['t'] += 1
        assert board.off_season_handler.screen_holders.call_count == 1


def test_live_baseball_screen_steps_aside_when_asked():
    import live_game_handler as lgh
    from unittest.mock import Mock
    handler = lgh.LiveGameHandler.__new__(lgh.LiveGameHandler)
    handler.team = Mock(mlb_team_id=112)
    handler.manager = Mock()
    game = {'home_id': 112, 'home_score': 1, 'away_score': 0,
            'status': 'In Progress'}
    handler.manager.get_schedule.return_value = [game]
    assert handler.display_game_on([game], 0, 1, yield_to=lambda: True) is True
    handler.manager.clear_canvas.assert_not_called()


# ------------------------------------------------------------ admin

@pytest.fixture
def client(tmp_path, monkeypatch):
    import wifi_config_server as wcs
    monkeypatch.setattr(wcs, 'CONFIG_PATH', str(tmp_path / 'config.json'))
    wcs.app.config['TESTING'] = True
    return wcs.app.test_client()


class TestAdmin:
    def test_page_has_a_rank_per_sport_and_a_turn_length(self, client):
        html = client.get('/admin').data.decode()
        for sport in ('mlb', 'nfl', 'ncaab', 'nhl'):
            assert f'<select id="live_rank_{sport}"' in html
        assert 'id="live_turn_seconds"' in html
        assert 'id="nfl_preempt_mlb"' not in html

    def test_defaults(self, client):
        import wifi_config_server as wcs
        cfg = wcs.load_config()
        assert cfg['live_priority'] == {
            'mlb': 1, 'nfl': 2, 'ncaab': 2, 'nhl': 2}
        assert cfg['live_turn_seconds'] == 90

    def test_old_football_first_switch_loads_as_ranks(self, client, tmp_path):
        import wifi_config_server as wcs
        (tmp_path / 'config.json').write_text(
            json.dumps({'nfl_preempt_mlb': True}))
        ranks = wcs.load_config()['live_priority']
        assert ranks['nfl'] == 1 and ranks['mlb'] == 2

    def test_round_trip(self, client, tmp_path):
        ranks = {'mlb': 1, 'nfl': 2, 'ncaab': 3, 'nhl': 3}
        body = client.post('/save_config', json={
            'live_priority': ranks, 'live_turn_seconds': 45}).get_json()
        assert body['success'] and not body['reboot_required']
        saved = json.loads((tmp_path / 'config.json').read_text())
        assert saved['live_priority'] == ranks
        assert saved['live_turn_seconds'] == 45

    def test_bad_values_are_tidied_on_save(self, client, tmp_path):
        client.post('/save_config', json={
            'live_priority': {'mlb': 9, 'nfl': 1}, 'live_turn_seconds': 2})
        saved = json.loads((tmp_path / 'config.json').read_text())
        assert saved['live_priority'] == {
            'mlb': 1, 'nfl': 1, 'ncaab': 2, 'nhl': 2}
        assert saved['live_turn_seconds'] == 30

    def test_saving_something_else_keeps_the_ranks(self, client, tmp_path):
        ranks = {'mlb': 2, 'nfl': 1, 'ncaab': 3, 'nhl': 3}
        client.post('/save_config', json={'live_priority': ranks})
        client.post('/save_config', json={'enable_nhl': False})
        saved = json.loads((tmp_path / 'config.json').read_text())
        assert saved['live_priority'] == ranks
