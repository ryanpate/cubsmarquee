"""More than one team per sport: the ordered team lists, one display per
team, which live game holds the screen, and the admin pickers"""

import json
from unittest.mock import MagicMock

import pytest


# --- teams.py -------------------------------------------------------------

class TestTeamLists:
    def test_default_is_just_the_default_team(self):
        from teams import get_active_ncaab_teams, get_active_nfl_teams
        assert [p.slug for p in get_active_ncaab_teams({})] == ['illini']
        assert [p.slug for p in get_active_nfl_teams({})] == ['bears']

    def test_single_team_config_still_means_one_team(self):
        from teams import get_active_ncaab_teams, get_active_nfl_teams
        assert [p.slug for p in get_active_ncaab_teams(
            {'ncaab_team': 'kentucky'})] == ['kentucky']
        assert [p.slug for p in get_active_nfl_teams(
            {'nfl_team': 'chiefs'})] == ['chiefs']

    def test_main_team_comes_first_then_the_others_in_listed_order(self):
        from teams import get_active_ncaab_teams
        packs = get_active_ncaab_teams({
            'ncaab_team': 'kentucky',
            'ncaab_teams': ['illini', 'kentucky', 'indiana']})
        assert [p.slug for p in packs] == ['kentucky', 'illini', 'indiana']

    def test_unknown_and_repeated_teams_are_dropped(self):
        from teams import get_active_nfl_teams
        packs = get_active_nfl_teams({
            'nfl_team': 'bears',
            'nfl_teams': ['chiefs', 'sharks', 'chiefs', 'bears']})
        assert [p.slug for p in packs] == ['bears', 'chiefs']

    def test_a_list_that_is_not_a_list_is_ignored(self):
        from teams import get_active_ncaab_teams
        packs = get_active_ncaab_teams({'ncaab_teams': 'kentucky'})
        assert [p.slug for p in packs] == ['illini']


# --- One display per team -------------------------------------------------

class TestDisplaysTakeATeam:
    def test_basketball_display_uses_the_team_it_is_given(self):
        import ncaab_display as nd
        from teams import NCAAB_TEAMS
        d = nd.CollegeBasketballDisplay(MagicMock(), NCAAB_TEAMS['kentucky'])
        assert d.team.slug == 'kentucky'
        assert d.PRIMARY == NCAAB_TEAMS['kentucky'].primary_color

    def test_football_display_uses_the_team_it_is_given(self):
        import bears_display as bd
        from teams import NFL_TEAMS
        d = bd.BearsDisplay(MagicMock(), NFL_TEAMS['chiefs'])
        assert d.nfl_team.slug == 'chiefs'
        assert '/teams/kc/schedule' in d.schedule_url


# --- Which live game holds the screen -------------------------------------

class _FakeDisplay:
    """Stands in for a football or basketball display"""

    def __init__(self, name, live=False, in_season=True):
        self.name = name
        self.live = live
        self.in_season = in_season
        self.shown = []

    def live_game(self):
        return {'id': self.name} if self.live else None

    def has_game_within(self):
        return self.in_season

    def _get_todays_game(self):
        return {'id': self.name} if self.live else None

    def _show(self, **kwargs):
        self.shown.append(kwargs)

    display_bears_info = _show
    display_game_info = _show


def _handler(nfl=(), ncaab=(), config=None, mlb_active=False):
    import off_season_handler as osh
    h = osh.OffSeasonHandler.__new__(osh.OffSeasonHandler)
    h.config = config or {}
    if nfl:
        h.bears_display, h.more_bears_displays = nfl[0], list(nfl[1:])
    if ncaab:
        h.ncaab_display, h.more_ncaab_displays = ncaab[0], list(ncaab[1:])
    h.mlb_game_active = lambda on_error=True: mlb_active
    return h


class TestLiveBasketballPriority:
    def test_the_main_team_wins_when_both_are_playing(self):
        main, other = _FakeDisplay('ill', live=True), _FakeDisplay('uk', live=True)
        assert _handler(ncaab=(main, other)).live_ncaab_display() is main

    def test_the_other_team_is_shown_when_only_it_is_playing(self):
        main, other = _FakeDisplay('ill'), _FakeDisplay('uk', live=True)
        h = _handler(ncaab=(main, other))
        assert h.live_ncaab_display() is other
        assert h.ncaab_fills_idle_screen() is True

    def test_nobody_playing_is_none(self):
        h = _handler(ncaab=(_FakeDisplay('ill'), _FakeDisplay('uk')))
        assert h.live_ncaab_display() is None
        assert h.ncaab_fills_idle_screen() is False

    def test_show_live_puts_the_main_teams_game_on_until_final(self):
        main, other = _FakeDisplay('ill', live=True), _FakeDisplay('uk', live=True)
        _handler(ncaab=(main, other)).show_live_ncaab()
        assert len(main.shown) == 1 and other.shown == []
        assert main.shown[0]['loop_until_final'] is True

    def test_the_other_teams_game_gives_way_when_the_main_team_tips_off(self):
        main, other = _FakeDisplay('ill'), _FakeDisplay('uk', live=True)
        _handler(ncaab=(main, other)).show_live_ncaab()
        yield_to = other.shown[0]['yield_to']
        assert yield_to() is False
        main.live = True
        assert yield_to() is True

    def test_the_callers_own_reason_to_give_way_still_counts(self):
        main, other = _FakeDisplay('ill'), _FakeDisplay('uk', live=True)
        _handler(ncaab=(main, other)).show_live_ncaab(yield_to=lambda: True)
        assert other.shown[0]['yield_to']() is True

    def test_a_timed_turn_does_not_loop_until_final(self):
        main = _FakeDisplay('ill', live=True)
        _handler(ncaab=(main,)).show_live_ncaab(duration=90)
        assert main.shown == [{'duration': 90}]

    def test_season_is_on_while_any_team_is_in_season(self):
        h = _handler(ncaab=(_FakeDisplay('ill', in_season=False),
                            _FakeDisplay('uk', in_season=True)))
        assert h._is_basketball_season() is True


class TestLiveFootballPriority:
    def test_the_main_team_wins_when_both_are_playing(self):
        main, other = _FakeDisplay('chi', live=True), _FakeDisplay('kc', live=True)
        assert _handler(nfl=(main, other)).live_nfl_display() is main

    def test_the_other_team_fills_an_idle_screen(self):
        main, other = _FakeDisplay('chi'), _FakeDisplay('kc', live=True)
        h = _handler(nfl=(main, other))
        assert h.live_nfl_display() is other
        assert h.nfl_fills_idle_screen() is True

    def test_the_other_team_can_take_over_from_baseball(self):
        main, other = _FakeDisplay('chi'), _FakeDisplay('kc', live=True)
        h = _handler(nfl=(main, other), config={'nfl_preempt_mlb': True})
        assert h._nfl_takeover_pending() is True

    def test_show_live_gives_way_to_the_main_team(self):
        main, other = _FakeDisplay('chi'), _FakeDisplay('kc', live=True)
        _handler(nfl=(main, other)).show_live_nfl()
        assert main.shown == []
        assert other.shown[0]['loop_until_final'] is True
        main.live = True
        assert other.shown[0]['yield_to']() is True

    def test_one_team_with_nothing_to_give_way_to_passes_no_callback(self):
        main = _FakeDisplay('chi', live=True)
        _handler(nfl=(main,)).show_live_nfl()
        assert main.shown == [{'loop_until_final': True}]

    def test_season_is_on_while_any_team_is_in_season(self):
        h = _handler(nfl=(_FakeDisplay('chi', in_season=False),
                          _FakeDisplay('kc', in_season=True)))
        assert h._is_football_season() is True


# --- Rotation: every chosen team gets its screens -------------------------

class TestRotationShowsEveryTeam:
    SCREENS = ('display_game_info', 'display_rankings', 'display_standings',
               'display_news', 'display_facts')

    def _rotation_handler(self, config):
        import off_season_handler as osh
        h = osh.OffSeasonHandler.__new__(osh.OffSeasonHandler)
        off = {key: False for key in osh.OffSeasonHandler._load_config(h)
               if key.startswith('enable_')}
        h.config = {**off, **config}
        h.rotation_schedule = MagicMock()
        h._mlb_in_progress = lambda: False
        h.holiday_display = MagicMock()
        return h

    def test_each_basketball_team_gets_every_basketball_screen(self):
        h = self._rotation_handler({
            'enable_ncaab': True, 'enable_ncaab_rankings': True,
            'enable_ncaab_standings': True, 'enable_ncaab_news': True,
            'enable_ncaab_facts': True})
        main, other = MagicMock(), MagicMock()
        h.bears_display = MagicMock()
        h.ncaab_display, h.more_ncaab_displays = main, [other]
        h._display_rotation_cycle()
        for display in (main, other):
            for screen in self.SCREENS:
                assert getattr(display, screen).call_count == 1, screen

    def test_a_team_out_of_season_is_skipped(self):
        h = self._rotation_handler({'enable_ncaab': True})
        main, other = MagicMock(), MagicMock()
        other.has_game_within.return_value = False
        h.bears_display = MagicMock()
        h.ncaab_display, h.more_ncaab_displays = main, [other]
        h._display_rotation_cycle()
        assert main.display_game_info.call_count == 1
        assert other.display_game_info.call_count == 0

    def test_each_football_team_gets_a_game_screen(self):
        h = self._rotation_handler({'enable_bears': True})
        main, other = MagicMock(), MagicMock()
        h.ncaab_display = MagicMock()
        h.bears_display, h.more_bears_displays = main, [other]
        h._display_rotation_cycle()
        assert main.display_bears_info.call_count == 1
        assert other.display_bears_info.call_count == 1

    def test_each_football_team_gets_its_own_news(self):
        from teams import NFL_TEAMS
        h = self._rotation_handler({'enable_bears_news': True})
        main, other = MagicMock(), MagicMock()
        main.nfl_team, other.nfl_team = NFL_TEAMS['bears'], NFL_TEAMS['chiefs']
        main.has_game_within.return_value = False
        other.has_game_within.return_value = False
        h.ncaab_display = MagicMock()
        h.bears_display, h.more_bears_displays = main, [other]
        h.nfl_team = NFL_TEAMS['bears']
        h.NFL_PRIMARY = NFL_TEAMS['bears'].primary_color
        h.bears_news, h.last_bears_news_update = ['BEARS NEWS - A'], 1.0
        h._nfl_news_by_team = {}
        seen = []
        h.display_bears_news = lambda duration: seen.append(
            (h.nfl_team.slug, h.NFL_PRIMARY, h.bears_news))
        h._display_rotation_cycle()
        assert seen == [
            ('bears', NFL_TEAMS['bears'].primary_color, ['BEARS NEWS - A']),
            ('chiefs', NFL_TEAMS['chiefs'].primary_color, None)]


# --- main.py --------------------------------------------------------------

class TestRunLoopUsesTheLiveTeam:
    def _board(self, tmp_path, handler):
        import main as m
        path = tmp_path / 'config.json'
        path.write_text(json.dumps({'nfl_preempt_mlb': True}))
        board = m.CubsScoreboard.__new__(m.CubsScoreboard)
        board.off_season_handler = handler
        return board, str(path)

    def test_football_first_counts_the_second_teams_game(self, tmp_path):
        handler = _handler(nfl=(_FakeDisplay('chi'),
                                _FakeDisplay('kc', live=True)))
        board, path = self._board(tmp_path, handler)
        assert board._nfl_preempts(config_path=path) is True


# --- Admin ----------------------------------------------------------------

@pytest.fixture
def client(tmp_path, monkeypatch):
    import wifi_config_server as wcs
    monkeypatch.setattr(wcs, 'CONFIG_PATH', str(tmp_path / 'config.json'))
    wcs.app.config['TESTING'] = True
    return wcs.app.test_client()


class TestAdminTeamPickers:
    def test_page_offers_a_checkbox_per_team(self, client):
        html = client.get('/admin').get_data(as_text=True)
        for name, slug in (('ncaab_teams', 'illini'),
                           ('ncaab_teams', 'kentucky'),
                           ('nfl_teams', 'bears'), ('nfl_teams', 'chiefs')):
            assert f'type="checkbox" name="{name}" value="{slug}"' in html

    def test_saved_list_puts_the_main_team_first(self, client):
        import wifi_config_server as wcs
        body = client.post('/save_config', json={
            'ncaab_team': 'kentucky',
            'ncaab_teams': ['illini', 'kentucky']}).get_json()
        assert body['success'] is True
        cfg = wcs.load_config()
        assert cfg['ncaab_team'] == 'kentucky'
        assert cfg['ncaab_teams'] == ['kentucky', 'illini']

    def test_unknown_teams_are_not_saved(self, client):
        import wifi_config_server as wcs
        client.post('/save_config', json={'nfl_teams': ['chiefs', 'sharks']})
        assert wcs.load_config()['nfl_teams'] == ['bears', 'chiefs']

    def test_an_older_single_team_config_loads_as_a_list_of_one(
            self, client, tmp_path):
        import wifi_config_server as wcs
        (tmp_path / 'config.json').write_text(
            json.dumps({'nfl_team': 'chiefs'}))
        assert wcs.load_config()['nfl_teams'] == ['chiefs']

    def test_adding_a_team_needs_a_reboot(self, client):
        body = client.post('/save_config', json={
            'ncaab_teams': ['illini', 'kentucky']}).get_json()
        assert body['reboot_keys'] == ['ncaab_teams']

    def test_resaving_the_same_teams_needs_no_reboot(self, client):
        client.post('/save_config', json={'nfl_teams': ['bears', 'chiefs']})
        body = client.post('/save_config', json={
            'nfl_teams': ['bears', 'chiefs']}).get_json()
        assert body['reboot_required'] is False

    def test_first_save_on_an_older_config_needs_no_reboot(
            self, client, tmp_path):
        (tmp_path / 'config.json').write_text(
            json.dumps({'nfl_team': 'chiefs'}))
        body = client.post('/save_config', json={
            'nfl_team': 'chiefs', 'nfl_teams': ['chiefs']}).get_json()
        assert body['reboot_required'] is False


class TestAdminGroupsBasketballByConference:
    def test_every_pack_is_offered_under_its_conference(self, client):
        import re
        from teams import NCAAB_TEAMS
        html = client.get('/admin').get_data(as_text=True)
        groups = re.findall(
            r'<details class="team-group" data-conference="([^"]+)">(.*?)</details>',
            html, re.S)
        assert [name for name, _ in groups] == [
            'BIG TEN', 'SEC', 'ACC', 'BIG 12', 'BIG EAST']
        for name, body in groups:
            offered = set(re.findall(
                r'type="checkbox" name="ncaab_teams" value="([^"]+)"', body))
            expected = {slug for slug, pack in NCAAB_TEAMS.items()
                        if pack.conference_name == name}
            assert offered == expected, name


class TestAdminGroupsFootballByDivision:
    def test_every_pack_is_offered_under_its_division(self, client):
        import re
        from teams import NFL_DIVISIONS, NFL_TEAMS
        html = client.get('/admin').get_data(as_text=True)
        groups = re.findall(
            r'<details class="team-group" data-division="([^"]+)">(.*?)</details>',
            html, re.S)
        assert [name for name, _ in groups] == list(NFL_DIVISIONS)
        for name, body in groups:
            offered = set(re.findall(
                r'type="checkbox" name="nfl_teams" value="([^"]+)"', body))
            assert offered == {slug for slug, pack in NFL_TEAMS.items()
                               if pack.division == name}, name
