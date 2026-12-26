#!/usr/bin/env python3
"""Render the league-wide NFL scoreboard pages to PNG for review.

Runs headless, like tools/render_ncaab_previews.py. Draws a made-up
Sunday (live, upcoming, final and overtime games) and the recorded ESPN
week in tests/data/nfl_scoreboard.json, so no network is needed.

Usage (from repo root): python3 tools/render_nfl_scores_previews.py
Output: nfl_previews/league_scores/, including contact_sheet.png.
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

from PIL import Image  # noqa: E402

OUT_DIR = os.path.join(REPO_ROOT, 'nfl_previews', 'league_scores')
SCALE = 6


def _game(away, home, state, status, away_score=None, home_score=None):
    return {'away': away, 'home': home, 'state': state, 'status': status,
            'away_score': away_score, 'home_score': home_score}


SUNDAY = [
    _game('KC', 'BUF', 'in', ('Q3 15:00',), 24, 17),
    _game('CHI', 'GB', 'in', ('OT 7:03',), 31, 31),
    _game('DAL', 'PHI', 'in', ('HALF',), 7, 10),
    _game('SF', 'SEA', 'in', ('END Q1',), 3, 0),
    _game('DEN', 'LV', 'pre', ('SUN', '3:25')),
    _game('LAR', 'ARI', 'pre', ('MON', '7:15')),
    _game('BAL', 'PIT', 'post', ('FINAL',), 27, 20),
    _game('NYJ', 'NE', 'post', ('F/OT',), 13, 16),
    _game('MIA', 'CLE', 'post', ('PPD',)),
]


def main() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    import nfl_scores_display as nsd
    from scoreboard_manager import ScoreboardManager

    manager = ScoreboardManager()
    display = nsd.NFLScoresDisplay(manager)
    with open(os.path.join(
            REPO_ROOT, 'tests', 'data', 'nfl_scoreboard.json')) as f:
        payload = json.load(f)
    sets = {
        'sunday': ('NFL WEEK 16', SUNDAY),
        'recorded': (nsd.week_label(payload), nsd.parse_scoreboard(payload)),
    }

    shots = []
    for name, (title, games) in sets.items():
        pages = nsd.page_count(len(games))
        for page in range(pages):
            display._draw_page(title, games, page, pages)
            frame = manager.get_frame_copy()
            frame.save(os.path.join(OUT_DIR, f'{name}_page{page + 1}.png'))
            shots.append(frame.resize(
                (96 * SCALE, 48 * SCALE), Image.NEAREST))

    columns, pad = 4, 10
    width, height = 96 * SCALE, 48 * SCALE
    rows = -(-len(shots) // columns)
    sheet = Image.new('RGB', (columns * (width + pad) + pad,
                              rows * (height + pad) + pad), (30, 30, 30))
    for index, shot in enumerate(shots):
        sheet.paste(shot, (pad + (index % columns) * (width + pad),
                           pad + (index // columns) * (height + pad)))
    sheet.save(os.path.join(OUT_DIR, 'contact_sheet.png'))
    print(f'Done. {len(shots)} pages in {OUT_DIR}')


if __name__ == '__main__':
    main()
