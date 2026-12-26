"""Fetch all 32 NHL team logos from ESPN's CDN for the LED matrix.

Downloads https://a.espncdn.com/i/teamlogos/nhl/500/{slug}.png for every
team, resizes to 20x20 (LANCZOS, RGBA preserved), and writes
logos/nhl/{ABBREV}.png. Rerunnable; this script is the source of truth
for regenerating the committed logo files.

Usage (from the repo root): python3 dev/fetch_nhl_logos.py
"""

from __future__ import annotations

import io
import os

import requests
from PIL import Image

# ESPN CDN slug for each team; the output filename is the abbreviation
# ESPN's scoreboard uses for competitors.
CDN_SLUGS = [
    'ana', 'bos', 'buf', 'car', 'cbj', 'cgy', 'chi', 'col',
    'dal', 'det', 'edm', 'fla', 'la', 'min', 'mtl', 'nj',
    'nsh', 'nyi', 'nyr', 'ott', 'phi', 'pit', 'sea', 'sj',
    'stl', 'tb', 'tor', 'utah', 'van', 'vgk', 'wpg', 'wsh',
]

# ESPN's team list calls Utah 'UTAH' but its scoreboard and standings
# say 'UTA', so the crest is written under both names
EXTRA_NAMES = {'utah': ['UTA']}

OUT_DIR = './logos/nhl'
SIZE = (20, 20)


def main() -> None:
    os.makedirs(OUT_DIR, exist_ok=True)
    for slug in CDN_SLUGS:
        url = f'https://a.espncdn.com/i/teamlogos/nhl/500/{slug}.png'
        response = requests.get(url, timeout=15)
        response.raise_for_status()
        img = Image.open(io.BytesIO(response.content)).convert('RGBA')
        img = img.resize(SIZE, Image.LANCZOS)
        for name in [slug.upper(), *EXTRA_NAMES.get(slug, [])]:
            img.save(f'{OUT_DIR}/{name}.png')
            print(f'{OUT_DIR}/{name}.png written')
    print(f'Done: {len(CDN_SLUGS)} logos in {OUT_DIR}')


if __name__ == '__main__':
    main()
