"""Fetch airline icons from Soaring Symbols for the flight detail card.

Soaring Symbols (soaringsymbols.org) draws each airline's icon as SVG and
serves it as PNG. Each icon is fetched at 224 px (8x), laid on black (the
panel's background) and downsampled once to 28x28, the size the card shows,
then written to logos/airlines/<icao>.png. Native 28 px is sharper than the
older 20 px files, which the loader has to upscale.

ICONS picks the variant per airline: 'icon' is the brand colors, and
'icon-dark' (drawn for dark backgrounds) is used where the colored mark is
navy and would vanish on a black panel.

Not here, so not overwritten: airlines the collection has no icon for, only
a wordmark (JetBlue, Alaska, Spirit) or nothing (UPS, FedEx, the regionals),
and British Airways, whose curated tail reads better than the speedmarque.
Those stay as curated PNGs (see tools/gen_airline_logos.py).

Usage (from the repo root): python3 dev/fetch_airline_logos.py [ICAO ...]
"""

from __future__ import annotations

import io
import os
import sys

import requests
from PIL import Image

OUT_DIR = './logos/airlines'
SIZE = 28
FETCH_SIZE = SIZE * 8
URL = 'https://soaringsymbols.org/api/airlines/{icao}/{variant}.png?size={size}'

# ICAO prefix -> Soaring Symbols variant
ICONS: dict[str, str] = {
    # US
    'UAL': 'icon', 'AAL': 'icon', 'DAL': 'icon', 'SWA': 'icon',
    'FFT': 'icon', 'MXY': 'icon', 'AAY': 'icon',
    # Canada, Mexico, Latin America
    'ACA': 'icon', 'WJA': 'icon', 'AMX': 'icon-dark', 'VOI': 'icon',
    'VIV': 'icon', 'AVA': 'icon',
    # Europe
    'AFR': 'icon', 'DLH': 'icon-dark', 'KLM': 'icon', 'IBE': 'icon',
    'VIR': 'icon', 'EIN': 'icon', 'ICE': 'icon-dark', 'SWR': 'icon',
    'AUA': 'icon', 'LOT': 'icon-dark', 'TAP': 'icon', 'FIN': 'icon-dark',
    'THY': 'icon', 'CLX': 'icon',
    # Middle East, Africa, Asia
    'UAE': 'icon', 'QTR': 'icon-dark', 'ETH': 'icon', 'AIC': 'icon',
    'CPA': 'icon-dark', 'JAL': 'icon', 'KAL': 'icon-dark', 'SIA': 'icon',
    'CCA': 'icon', 'EVA': 'icon',
}


def fetch_one(icao: str, variant: str) -> None:
    response = requests.get(
        URL.format(icao=icao, variant=variant, size=FETCH_SIZE),
        headers={'User-Agent': 'led-marquee-logo-fetch'}, timeout=30)
    response.raise_for_status()
    mark = Image.open(io.BytesIO(response.content)).convert('RGBA')
    board = Image.new('RGBA', mark.size, (0, 0, 0, 255))
    board.alpha_composite(mark)
    board.convert('RGB').resize((SIZE, SIZE), Image.LANCZOS).save(
        os.path.join(OUT_DIR, f'{icao.lower()}.png'))


def main() -> None:
    wanted = [c.upper() for c in sys.argv[1:]] or sorted(ICONS)
    os.makedirs(OUT_DIR, exist_ok=True)
    for icao in wanted:
        try:
            fetch_one(icao, ICONS[icao])
            print(f'  {icao}: {ICONS[icao]}')
        except Exception as e:
            print(f'  {icao}: FAILED ({e})')


if __name__ == '__main__':
    main()
