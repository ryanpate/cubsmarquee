#!/usr/bin/env python3
"""Render the league-wide NFL scoreboard scroll as GIFs for review.

Runs headless, like tools/render_ncaab_previews.py. Draws a made-up
Sunday (live, upcoming, final and overtime games) and the recorded ESPN
week in tests/data/nfl_scoreboard.json, so no network is needed.

Usage (from repo root): python3 tools/render_nfl_scores_previews.py
Output: nfl_previews/league_scores/<set>.gif and <set>_stills.png.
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
    _game('KC', 'BUF', 'in', 'Q3 15:00', 24, 17),
    _game('CHI', 'GB', 'in', 'OT 7:03', 31, 31),
    _game('DAL', 'PHI', 'in', 'HALF', 7, 10),
    _game('SF', 'SEA', 'in', 'END Q1', 3, 0),
    _game('DEN', 'LV', 'pre', 'SUN 3:25'),
    _game('LAR', 'ARI', 'pre', 'MON 7:15'),
    _game('BAL', 'PIT', 'post', 'FINAL', 27, 20),
    _game('NYJ', 'NE', 'post', 'F/OT', 13, 16),
    _game('MIA', 'CLE', 'post', 'PPD'),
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

    for name, (title, games) in sets.items():
        total = sum(nsd.row_height(game) for game in games)
        frames = []
        for top in range(nsd.PANEL_HEIGHT - 1,
                         nsd.HEADER_HEIGHT - total - 1, -1):
            display._draw_frame(title, games, top)
            frames.append(manager.get_frame_copy().resize(
                (96 * SCALE, 48 * SCALE), Image.NEAREST))
        frames[0].save(
            os.path.join(OUT_DIR, f'{name}.gif'), save_all=True,
            append_images=frames[1:],
            duration=int(nsd.SCROLL_SECONDS * 1000), loop=0)
        # A still every 30 px of travel, enough to see each kind of row
        stills = frames[nsd.WINDOW_HEIGHT::30][:8]
        pad, width, height = 10, 96 * SCALE, 48 * SCALE
        sheet = Image.new('RGB', (4 * (width + pad) + pad,
                                  2 * (height + pad) + pad), (30, 30, 30))
        for index, still in enumerate(stills):
            sheet.paste(still, (pad + (index % 4) * (width + pad),
                                pad + (index // 4) * (height + pad)))
        sheet.save(os.path.join(OUT_DIR, f'{name}_stills.png'))
        seconds = len(frames) * nsd.SCROLL_SECONDS
        print(f'  {name}: {len(games)} games, {seconds:.0f} s')
    print(f'Done. Previews in {OUT_DIR}')


if __name__ == '__main__':
    main()
