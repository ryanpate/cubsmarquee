#!/usr/bin/env python3
"""Render every hockey screen to PNG for review.

Runs headless, like tools/render_ncaab_previews.py, from the recorded
ESPN payloads in tests/data, so no network is needed.

Usage (from repo root): python3 tools/render_nhl_previews.py [team-slug]
Output: nhl_previews/ - one PNG per screen, screens.png (all of them),
all_teams.png (every team's header and up-next card) and
league_scroll.gif.
"""
from __future__ import annotations

import json
import os
import sys
from unittest.mock import MagicMock

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO_ROOT)
os.chdir(REPO_ROOT)  # code uses relative ./fonts and ./logos paths

sys.modules['rgbmatrix'] = MagicMock()
sys.modules['rgbmatrix.graphics'] = MagicMock()

from PIL import Image, ImageDraw  # noqa: E402

OUT_DIR = os.path.join(REPO_ROOT, 'nhl_previews')
SCALE = 5


def _fixture(name: str) -> dict:
    with open(os.path.join(REPO_ROOT, 'tests', 'data', name)) as f:
        return json.load(f)


def _big(frame: Image.Image, scale: int = SCALE) -> Image.Image:
    return frame.resize((96 * scale, 48 * scale), Image.NEAREST)


def _sheet(shots: dict, columns: int, scale: int, name: str) -> None:
    pad, label_h = 10, 16
    width, height = 96 * scale, 48 * scale
    rows = -(-len(shots) // columns)
    sheet = Image.new('RGB', (columns * (width + pad) + pad,
                              rows * (height + label_h + pad) + pad),
                      (45, 45, 45))
    draw = ImageDraw.Draw(sheet)
    for index, (label, frame) in enumerate(shots.items()):
        x = pad + (index % columns) * (width + pad)
        y = pad + (index // columns) * (height + label_h + pad)
        draw.text((x, y + 2), label, fill=(235, 235, 235))
        sheet.paste(_big(frame, scale), (x, y + label_h))
    sheet.save(os.path.join(OUT_DIR, name))


def main() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    import nhl_display as nd
    import teams
    from scoreboard_manager import ScoreboardManager

    slug = sys.argv[1] if len(sys.argv) > 1 else teams.DEFAULT_NHL_TEAM_SLUG
    manager = ScoreboardManager()
    display = nd.HockeyDisplay(manager, teams.NHL_TEAMS[slug])
    display.schedule = _fixture('nhl_schedule.json')
    team_id = display.team.espn_team_id
    shots: dict[str, Image.Image] = {}

    def shot(label: str, draw) -> None:
        manager.fill_canvas(*nd.BACKGROUND)
        draw()
        shots[label] = manager.get_frame_copy()
        shots[label].save(os.path.join(
            OUT_DIR, label.lower().replace(' ', '_') + '.png'))

    def game(**changes) -> dict:
        base = {
            'state': 'in', 'status': '2ND 12:44', 'period': 2,
            'clock': '12:44', 'kickoff': '2026-12-27T20:00Z', 'home': True,
            'opp_abbr': 'PHI', 'team_score': 3, 'opp_score': 2,
            'team_lines': [2, 1], 'opp_lines': [1, 1],
            'team_shots': 24, 'opp_shots': 19, 'shootout': False,
        }
        return {**base, **changes}

    upcoming = nd.parse_game(
        nd.next_game(display.schedule['events'],
                     nd.pendulum.parse('2026-12-26T12:00', tz=nd.TIMEZONE)),
        team_id) if slug == teams.DEFAULT_NHL_TEAM_SLUG else game(
            state='pre', team_score=None, opp_score=None)
    shot('Up next', lambda: display._draw_up_next(upcoming, 'UP NEXT'))
    shot('Game day', lambda: display._draw_up_next(upcoming, 'TODAY'))
    shot('Live', lambda: display._draw_live(game()))
    shot('Live intermission', lambda: display._draw_live(
        game(status='END 2ND', team_score=10, opp_score=2)))
    shot('Live overtime', lambda: display._draw_live(
        game(status='OT 3:10', team_score=3, opp_score=3,
             team_shots=31, opp_shots=28)))
    shot('Final', lambda: display._draw_final(game(
        state='post', status='FINAL', team_score=4, opp_score=2,
        team_lines=[2, 1, 1], opp_lines=[1, 1, 0])))
    shot('Final overtime loss', lambda: display._draw_final(game(
        state='post', status='F/OT', team_score=3, opp_score=4,
        team_lines=[1, 2, 0, 0], opp_lines=[2, 0, 1, 1])))
    shot('Final shootout', lambda: display._draw_final(game(
        state='post', status='F/SO', team_score=2, opp_score=1,
        shootout=True, team_lines=[1, 0, 0, 0, 1],
        opp_lines=[0, 0, 1, 0, 0])))

    table = nd.parse_standings(_fixture('nhl_standings.json'), team_id)
    for page in range(2):
        shot(f'Standings {page + 1}',
             lambda: display._draw_standings_page(table, page))

    scroll = nd.NHLScoresDisplay(manager)
    for name in ('nhl_scoreboard.json', 'nhl_scoreboard_finals.json'):
        payload = _fixture(name)
        games = scroll._games(payload)
        total = sum(nd_row(g) for g in games)
        frames = []
        for top in range(47, 7 - total - 1, -1):
            scroll._draw_frame(scroll._title(payload), games, top)
            frames.append(manager.get_frame_copy())
        label = 'League scroll' + (' finals' if 'finals' in name else '')
        shots[label] = frames[60]
        if 'finals' not in name:
            big = [_big(f) for f in frames]
            big[0].save(os.path.join(OUT_DIR, 'league_scroll.gif'),
                        save_all=True, append_images=big[1:], duration=80,
                        loop=0)
    _sheet(shots, 4, SCALE, 'screens.png')

    # Every team's header bar over its own up-next card
    every: dict[str, Image.Image] = {}
    for pack in teams.NHL_TEAMS.values():
        other = nd.HockeyDisplay(manager, pack)
        manager.fill_canvas(*nd.BACKGROUND)
        other._draw_up_next(game(
            state='pre', home=False,
            opp_abbr='CHI' if pack.abbrev != 'CHI' else 'STL'), 'UP NEXT')
        every[pack.name] = manager.get_frame_copy()
    _sheet(every, 6, 3, 'all_teams.png')
    print(f'Done. Previews in {OUT_DIR}')


def nd_row(game: dict) -> int:
    from nfl_scores_display import row_height
    return row_height(game)


if __name__ == '__main__':
    main()
