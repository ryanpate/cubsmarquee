"""Team packs: per-team identity, colors, assets, and content sources.

The active team is selected by the "team" key in /home/pi/config.json
(written by the admin panel). Missing or unknown values fall back to the
Cubs so existing boards behave exactly as before.
"""

from __future__ import annotations

from dataclasses import dataclass

from scoreboard_config import RGBColor, load_user_config

DEFAULT_TEAM_SLUG = 'cubs'

# Content that only makes sense for a Chicago board; defaults to off for
# other teams unless the user explicitly re-enables it in the admin panel.
# NFL content is first-class for any board (see NFL_TEAMS below), so only
# the Wrigley clock remains here.
NON_DEFAULT_OFF_KEYS: tuple[str, ...] = ('enable_clock',)


@dataclass(frozen=True)
class TeamPack:
    """Everything the display needs to brand itself for one MLB team"""
    slug: str
    mlb_team_id: int
    name: str
    short_name: str
    abbrev: str
    matchup_name: str          # "X VS OPPONENT" pre-game text
    primary_color: RGBColor
    secondary_color: RGBColor
    logo_path: str
    marquee_path: str
    celebration_path: str      # animated GIF shown after a win
    run_scored_path: str       # 21x24 batter sprite for the run animation
    spring_training_path: str  # countdown header, centered on primary_color
    facts_basename: str        # resolved via data_path_candidates()
    history_basename: str      # resolved via data_path_candidates()
    news_rss_url: str
    news_keywords: tuple[str, ...]  # RSS headline filter for team-related news
    # Baseline for the marquee-screen scroll text; 48 = bottom edge. Art
    # with a built-in message board (Cubs 96x48 sign) pulls it up into
    # the board.
    marquee_scroll_baseline: int = 48


TEAMS: dict[str, TeamPack] = {
    'cubs': TeamPack(
        slug='cubs',
        mlb_team_id=112,
        name='Chicago Cubs',
        short_name='Cubs',
        abbrev='CHC',
        matchup_name='CHICAGO CUBS',
        primary_color=(0, 51, 102),
        secondary_color=(204, 52, 51),
        logo_path='./logos/cubs.png',
        marquee_path='./marquee.png',
        celebration_path='./W.gif',
        run_scored_path='./logos/run_scored.png',
        spring_training_path='./spring_training.png',
        facts_basename='cubs_facts.json',
        history_basename='cubs_history.json',
        news_rss_url='https://www.mlb.com/cubs/feeds/news/rss.xml',
        news_keywords=(
            # Team names and variations
            'CUBS', 'CHICAGO CUBS', 'CHI CUBS', 'CUBBIES',
            'NORTH SIDERS',

            # Current players (2025-2026 season)
            'CODY BELLINGER', 'BELLINGER',
            'DANSBY SWANSON', 'SWANSON',
            'IAN HAPP', 'HAPP',
            'NICO HOERNER', 'HOERNER',
            'SEIYA SUZUKI', 'SUZUKI',
            'JUSTIN STEELE', 'STEELE',
            'SHOTA IMANAGA', 'IMANAGA',
            'MICHAEL BUSCH', 'BUSCH',
            'PETE CROW-ARMSTRONG', 'PCA',
            'MIGUEL AMAYA', 'AMAYA',
            'ISAAC PAREDES', 'PAREDES',
            'PATRICK WISDOM', 'WISDOM',
            'JAMESON TAILLON', 'TAILLON',
            'KYLE HENDRICKS', 'HENDRICKS',
            'JAVIER ASSAD', 'ASSAD',
            'HAYDEN WESNESKI', 'WESNESKI',
            'PORTER HODGE', 'HODGE',

            # Retired Cubs legends (who retired as Cubs only)
            'ERNIE BANKS', 'BANKS', 'MR. CUB',
            'RYNE SANDBERG', 'SANDBERG', 'RYNO',
            'BILLY WILLIAMS', 'WILLIAMS',
            'RON SANTO', 'SANTO',
            'KERRY WOOD', 'WOOD',
            'MORDECAI BROWN', 'THREE FINGER BROWN',
            'HACK WILSON', 'WILSON',
            'GABBY HARTNETT', 'HARTNETT',
            'PHIL CAVARRETTA', 'CAVARRETTA',

            # Current coaches and front office
            'CRAIG COUNSELL', 'COUNSELL',
            'JED HOYER', 'HOYER',

            # Stadium and facilities
            'WRIGLEY FIELD', 'WRIGLEY',
            'FRIENDLY CONFINES',
            'CLARK AND ADDISON',
            'WAVELAND',
            'SHEFFIELD',

            # Division
            'NL CENTRAL', 'NATIONAL LEAGUE',
        ),
        # Full-frame 96x48 sign art with built-in message board rows
        # 31-45; scroll text sits one row up from the board's lower edge
        marquee_scroll_baseline=43,
    ),
    'cardinals': TeamPack(
        slug='cardinals',
        mlb_team_id=138,
        name='St. Louis Cardinals',
        short_name='Cardinals',
        abbrev='STL',
        matchup_name='ST LOUIS CARDINALS',
        primary_color=(196, 30, 58),
        secondary_color=(12, 35, 64),
        logo_path='./logos/STL.png',
        marquee_path='./cardinals_marquee.png',
        celebration_path='./cards_win.gif',
        run_scored_path='./logos/cardinals_run.png',
        # Full-frame 96x48 on navy: the red logo vanishes on primary_color
        spring_training_path='./spring_training_cardinals.png',
        facts_basename='cardinals_facts.json',
        history_basename='cardinals_history.json',
        news_rss_url='https://www.mlb.com/cardinals/feeds/news/rss.xml',
        news_keywords=(
            # Team names and variations
            'CARDINALS', 'ST LOUIS CARDINALS', 'STL CARDINALS', 'CARDS',
            'REDBIRDS',

            # Current players (2025-2026 season)
            'NOLAN ARENADO', 'ARENADO',
            'WILLSON CONTRERAS', 'CONTRERAS',
            'MASYN WINN', 'WINN',
            'BRENDAN DONOVAN', 'DONOVAN',
            'LARS NOOTBAAR', 'NOOTBAAR',
            'JORDAN WALKER',
            'IVAN HERRERA', 'HERRERA',
            'NOLAN GORMAN', 'GORMAN',
            'ALEC BURLESON', 'BURLESON',
            'MATTHEW LIBERATORE', 'LIBERATORE',
            'ANDRE PALLANTE', 'PALLANTE',

            # Retired Cardinals legends
            'STAN MUSIAL', 'MUSIAL',
            'BOB GIBSON', 'GIBSON',
            'LOU BROCK', 'BROCK',
            'OZZIE SMITH',
            'YADIER MOLINA', 'MOLINA',
            'ADAM WAINWRIGHT', 'WAINWRIGHT',
            'ALBERT PUJOLS', 'PUJOLS',
            'RED SCHOENDIENST', 'SCHOENDIENST',
            'WHITEY HERZOG', 'HERZOG',
            'TONY LA RUSSA', 'LA RUSSA',

            # Current manager and front office
            'OLI MARMOL', 'MARMOL',
            'CHAIM BLOOM', 'BLOOM',

            # Stadium and facilities
            'BUSCH STADIUM', 'BUSCH',
            'THE ARCH',

            # Division
            'NL CENTRAL', 'NATIONAL LEAGUE',
        ),
        # One row up off the bottom edge; the Cardinals art has no message
        # board to sit the text in, so the default 48 left it flush.
        marquee_scroll_baseline=47,
    ),
}


# Default custom_message text per team, keyed by slug. Shared by
# apply_team_defaults() and the admin panel's page JS (injected via
# render_template_string) so the two can never drift apart.
DEFAULT_CUSTOM_MESSAGES: dict[str, str] = {
    slug: f'GO {team.short_name.upper()} GO! SEE YOU NEXT SEASON!'
    for slug, team in TEAMS.items()
}


DEFAULT_NFL_TEAM_SLUG = 'bears'


@dataclass(frozen=True)
class NFLTeamPack:
    """Everything the NFL screens need to brand themselves for one team"""
    slug: str
    espn_slug: str             # ESPN API path segment ('chi', 'kc')
    abbrev: str                # ESPN competitor abbreviation ('CHI', 'KC')
    name: str
    short_name: str
    header_name: str           # sweater-header text, e.g. 'CHICAGO BEARS'
    primary_color: RGBColor    # sweater background
    accent_color: RGBColor     # sweater stripes, highlights
    logo_path: str             # 20x20 RGBA PNG in logos/nfl/
    celebration_path: str      # animated win GIF (dev/generate_nfl_win_gifs.py)
    news_rss_url: str
    news_keywords: tuple[str, ...]  # RSS headline filter for team news


NFL_TEAMS: dict[str, NFLTeamPack] = {
    'bears': NFLTeamPack(
        slug='bears',
        espn_slug='chi',
        abbrev='CHI',
        name='Chicago Bears',
        short_name='Bears',
        header_name='CHICAGO BEARS',
        primary_color=(11, 22, 42),
        accent_color=(200, 56, 3),
        logo_path='./logos/nfl/CHI.png',
        celebration_path='./bears_win.gif',
        news_rss_url='https://www.chicagobears.com/rss/news',
        news_keywords=(
            'BEARS', 'CHICAGO BEARS', 'CHI BEARS', 'DA BEARS',
            'CALEB WILLIAMS', 'DJ MOORE', 'D.J. MOORE',
            'KEENAN ALLEN', 'ROME ODUNZE', 'COLE KMET',
            'MONTEZ SWEAT', 'TREMAINE EDMUNDS', 'JAYLON JOHNSON',
            "D'ANDRE SWIFT", 'KYLER GORDON', 'JAQUAN BRISKER',
            'BEN JOHNSON', 'RYAN POLES',
            'SOLDIER FIELD', 'HALAS HALL',
        ),
    ),
    'chiefs': NFLTeamPack(
        slug='chiefs',
        espn_slug='kc',
        abbrev='KC',
        name='Kansas City Chiefs',
        short_name='Chiefs',
        header_name='KANSAS CITY CHIEFS',
        primary_color=(227, 24, 55),
        accent_color=(255, 184, 28),
        logo_path='./logos/nfl/KC.png',
        celebration_path='./chiefs_win.gif',
        news_rss_url='https://www.chiefs.com/rss/news',
        news_keywords=(
            # Team names and variations
            'CHIEFS', 'KANSAS CITY CHIEFS', 'KC CHIEFS', 'CHIEFS KINGDOM',

            # Current players (verified on KC roster; ambiguous bare
            # surnames like KELCE/RICE/WORTHY/JONES are full-name only)
            'PATRICK MAHOMES', 'MAHOMES',
            'TRAVIS KELCE',
            'CHRIS JONES',
            'ISIAH PACHECO', 'PACHECO',
            'RASHEE RICE',
            'XAVIER WORTHY',
            'TRENT MCDUFFIE', 'MCDUFFIE',
            'NICK BOLTON',
            'CREED HUMPHREY',
            'GEORGE KARLAFTIS', 'KARLAFTIS',
            'HARRISON BUTKER', 'BUTKER',

            # Coaches and front office
            'ANDY REID',
            'STEVE SPAGNUOLO', 'SPAGNUOLO',
            'BRETT VEACH',

            # Retired Chiefs legends
            'LEN DAWSON',
            'DERRICK THOMAS',
            'JAMAAL CHARLES',
            'PRIEST HOLMES',
            'WILLIE LANIER',
            'BOBBY BELL',

            # Stadium
            'ARROWHEAD', 'GEHA FIELD',
        ),
    ),
    'cowboys': NFLTeamPack(
        slug='cowboys',
        espn_slug='dal',
        abbrev='DAL',
        name='Dallas Cowboys',
        short_name='Cowboys',
        header_name='DALLAS COWBOYS',
        primary_color=(4, 30, 66),
        accent_color=(134, 147, 151),
        logo_path='./logos/nfl/DAL.png',
        celebration_path='./cowboys_win.gif',
        news_rss_url='https://www.dallascowboys.com/rss/news',
        news_keywords=(
            # Team names and variations
            'COWBOYS', 'DALLAS COWBOYS', 'DAL COWBOYS', "AMERICA'S TEAM",

            # Current players (ambiguous bare surnames like LAMB, DIGGS,
            # BLAND and SMITH are full-name only)
            'DAK PRESCOTT', 'PRESCOTT',
            'CEEDEE LAMB',
            'GEORGE PICKENS', 'PICKENS',
            'TREVON DIGGS',
            'DARON BLAND',
            'TYLER SMITH',
            'OSA ODIGHIZUWA', 'ODIGHIZUWA',
            'JAKE FERGUSON', 'FERGUSON',
            'TYLER GUYTON', 'GUYTON',
            'MARSHAWN KNEELAND', 'KNEELAND',

            # Coaches and front office
            'BRIAN SCHOTTENHEIMER', 'SCHOTTENHEIMER',
            'JERRY JONES', 'STEPHEN JONES',

            # Retired Cowboys legends
            'ROGER STAUBACH', 'STAUBACH',
            'TROY AIKMAN', 'AIKMAN',
            'EMMITT SMITH',
            'MICHAEL IRVIN', 'IRVIN',
            'TONY DORSETT', 'DORSETT',
            'BOB LILLY',
            'TOM LANDRY',
            'JASON WITTEN', 'WITTEN',
            'DEMARCUS WARE',

            # Stadium
            'AT&T STADIUM', 'THE STAR', 'TEXAS STADIUM',
        ),
    ),
}


DEFAULT_NCAAB_TEAM_SLUG = 'illini'


@dataclass(frozen=True)
class NCAABTeamPack:
    """Everything the college basketball screens need for one program"""
    slug: str
    espn_team_id: str          # ESPN team id; also the logo filename
    abbrev: str                # ESPN competitor abbreviation ('ILL')
    name: str
    short_name: str
    header_name: str           # header text; <= 13 chars keeps the big font
    primary_color: RGBColor    # screen background
    accent_color: RGBColor     # header stripes, highlights
    conference_id: str         # ESPN group id for the standings screen
    conference_name: str       # standings header, e.g. 'BIG TEN'
    logo_path: str             # 20x20 RGBA PNG in logos/ncaab/
    facts_basename: str        # resolved via data_path_candidates()
    news_keywords: tuple[str, ...]  # filter for the league-wide fallback feed
    win_chant: tuple[str, ...]  # flashed in turn after a win


NCAAB_TEAMS: dict[str, NCAABTeamPack] = {
    'illini': NCAABTeamPack(
        slug='illini',
        espn_team_id='356',
        abbrev='ILL',
        name='Illinois Fighting Illini',
        short_name='Illini',
        header_name='ILLINI HOOPS',
        primary_color=(19, 41, 75),
        accent_color=(255, 95, 5),
        conference_id='7',
        conference_name='BIG TEN',
        logo_path='./logos/ncaab/356.png',
        facts_basename='illini_facts.json',
        news_keywords=(
            'ILLINI', 'ILLINOIS', 'UNDERWOOD', 'STATE FARM CENTER',
            'CHAMPAIGN', 'ORANGE KRUSH',
        ),
        win_chant=('I-L-L', 'I-N-I'),
    ),
    'kentucky': NCAABTeamPack(
        slug='kentucky',
        espn_team_id='96',
        abbrev='UK',
        name='Kentucky Wildcats',
        short_name='Wildcats',
        header_name='KENTUCKY',
        primary_color=(0, 51, 160),
        # Kentucky's second color is white, which is also the body text;
        # a pale blue keeps the highlighted rows and stripes distinct.
        accent_color=(150, 200, 255),
        conference_id='23',
        conference_name='SEC',
        logo_path='./logos/ncaab/96.png',
        facts_basename='kentucky_facts.json',
        # No bare 'WILDCATS': Arizona, Villanova and Kansas State share it
        news_keywords=(
            'KENTUCKY', 'MARK POPE', 'RUPP ARENA', 'BIG BLUE NATION',
        ),
        win_chant=('C-A-T-S', 'CATS!'),
    ),
    'indiana': NCAABTeamPack(
        slug='indiana',
        espn_team_id='84',
        abbrev='IU',
        name='Indiana Hoosiers',
        short_name='Hoosiers',
        header_name='INDIANA HOOPS',
        primary_color=(151, 3, 16),
        # Cream, pushed warmer than the official shade so highlighted
        # rows read apart from the white body text.
        accent_color=(255, 226, 150),
        conference_id='7',
        conference_name='BIG TEN',
        logo_path='./logos/ncaab/84.png',
        facts_basename='indiana_facts.json',
        news_keywords=(
            'INDIANA', 'HOOSIERS', 'ASSEMBLY HALL', 'BLOOMINGTON',
        ),
        win_chant=('HOO-HOO-HOO', 'HOOSIERS!'),
    ),
    # The rest of the Big Ten, alphabetically. Ids, abbreviations and
    # coaches (in news_keywords) are from ESPN as of 2026-11-30.
    'iowa': NCAABTeamPack(
        slug='iowa',
        espn_team_id='2294',
        abbrev='IOWA',
        name='Iowa Hawkeyes',
        short_name='Hawkeyes',
        header_name='IOWA HOOPS',
        primary_color=(18, 18, 18),
        accent_color=(255, 205, 0),
        conference_id='7',
        conference_name='BIG TEN',
        logo_path='./logos/ncaab/2294.png',
        facts_basename='iowa_facts.json',
        # No bare 'IOWA': it would match every Iowa State headline
        news_keywords=('HAWKEYES', 'IOWA CITY', 'CARVER-HAWKEYE', 'MCCOLLUM'),
        win_chant=('GO HAWKS!', 'FIGHT!'),
    ),
    'maryland': NCAABTeamPack(
        slug='maryland',
        espn_team_id='120',
        abbrev='MD',
        name='Maryland Terrapins',
        short_name='Terps',
        header_name='MARYLAND',
        primary_color=(105, 8, 20),
        accent_color=(255, 213, 32),
        conference_id='7',
        conference_name='BIG TEN',
        logo_path='./logos/ncaab/120.png',
        facts_basename='maryland_facts.json',
        news_keywords=('MARYLAND', 'TERRAPINS', 'TERPS', 'XFINITY CENTER', 'BUZZ WILLIAMS'),
        win_chant=('FEAR THE', 'TURTLE!'),
    ),
    'michigan': NCAABTeamPack(
        slug='michigan',
        espn_team_id='130',
        abbrev='MICH',
        name='Michigan Wolverines',
        short_name='Michigan',
        header_name='MICHIGAN',
        primary_color=(0, 39, 76),
        accent_color=(255, 203, 5),
        conference_id='7',
        conference_name='BIG TEN',
        logo_path='./logos/ncaab/130.png',
        facts_basename='michigan_facts.json',
        # No bare 'MICHIGAN': it would match every Michigan State headline
        news_keywords=('WOLVERINES', 'ANN ARBOR', 'CRISLER', 'BOYNTON'),
        win_chant=('GO BLUE!', 'HAIL!'),
    ),
    'michigan_state': NCAABTeamPack(
        slug='michigan_state',
        espn_team_id='127',
        abbrev='MSU',
        name='Michigan State Spartans',
        short_name='Spartans',
        header_name='MICHIGAN ST',
        primary_color=(24, 69, 59),
        accent_color=(160, 230, 185),
        conference_id='7',
        conference_name='BIG TEN',
        logo_path='./logos/ncaab/127.png',
        facts_basename='michigan_state_facts.json',
        # Green and white; white is the body text, so the accent is a pale green
        news_keywords=('MICHIGAN STATE', 'IZZO', 'BRESLIN', 'EAST LANSING'),
        win_chant=('GO GREEN!', 'GO WHITE!'),
    ),
    'minnesota': NCAABTeamPack(
        slug='minnesota',
        espn_team_id='135',
        abbrev='MINN',
        name='Minnesota Golden Gophers',
        short_name='Gophers',
        header_name='MINNESOTA',
        primary_color=(66, 0, 14),
        accent_color=(255, 204, 51),
        conference_id='7',
        conference_name='BIG TEN',
        logo_path='./logos/ncaab/135.png',
        facts_basename='minnesota_facts.json',
        news_keywords=('MINNESOTA', 'GOPHERS', 'WILLIAMS ARENA', 'MEDVED'),
        win_chant=('SKI-U-MAH!', 'GO GOPHERS'),
    ),
    'nebraska': NCAABTeamPack(
        slug='nebraska',
        espn_team_id='158',
        abbrev='NEB',
        name='Nebraska Cornhuskers',
        short_name='Huskers',
        header_name='NEBRASKA',
        primary_color=(150, 12, 28),
        accent_color=(255, 236, 180),
        conference_id='7',
        conference_name='BIG TEN',
        logo_path='./logos/ncaab/158.png',
        facts_basename='nebraska_facts.json',
        news_keywords=('NEBRASKA', 'HUSKERS', 'HOIBERG', 'PINNACLE BANK'),
        win_chant=('GO BIG RED!', 'GBR!'),
    ),
    'northwestern': NCAABTeamPack(
        slug='northwestern',
        espn_team_id='77',
        abbrev='NU',
        name='Northwestern Wildcats',
        short_name='Wildcats',
        header_name='NORTHWESTERN',
        primary_color=(45, 20, 85),
        accent_color=(205, 180, 255),
        conference_id='7',
        conference_name='BIG TEN',
        logo_path='./logos/ncaab/77.png',
        facts_basename='northwestern_facts.json',
        # Purple and white; a pale lavender stands apart from the white body text
        news_keywords=('NORTHWESTERN', 'CHRIS COLLINS', 'WELSH-RYAN', 'EVANSTON'),
        win_chant=('GO U!', 'NU!'),
    ),
    'ohio_state': NCAABTeamPack(
        slug='ohio_state',
        espn_team_id='194',
        abbrev='OSU',
        name='Ohio State Buckeyes',
        short_name='Buckeyes',
        header_name='OHIO STATE',
        primary_color=(60, 64, 68),
        accent_color=(235, 40, 60),
        conference_id='7',
        conference_name='BIG TEN',
        logo_path='./logos/ncaab/194.png',
        facts_basename='ohio_state_facts.json',
        news_keywords=('OHIO STATE', 'BUCKEYES', 'DIEBLER', 'SCHOTTENSTEIN'),
        win_chant=('O-H!', 'I-O!'),
    ),
    'oregon': NCAABTeamPack(
        slug='oregon',
        espn_team_id='2483',
        abbrev='ORE',
        name='Oregon Ducks',
        short_name='Ducks',
        header_name='OREGON HOOPS',
        primary_color=(0, 84, 46),
        accent_color=(254, 225, 35),
        conference_id='7',
        conference_name='BIG TEN',
        logo_path='./logos/ncaab/2483.png',
        facts_basename='oregon_facts.json',
        # No bare 'OREGON': it would match every Oregon State headline
        news_keywords=('OREGON DUCKS', 'DUCKS', 'MATTHEW KNIGHT', 'EUGENE', 'STUBBLEFIELD'),
        win_chant=('GO DUCKS!', 'SCO DUCKS!'),
    ),
    'penn_state': NCAABTeamPack(
        slug='penn_state',
        espn_team_id='213',
        abbrev='PSU',
        name='Penn State Nittany Lions',
        short_name='Penn St',
        header_name='PENN STATE',
        primary_color=(4, 30, 66),
        accent_color=(160, 200, 255),
        conference_id='7',
        conference_name='BIG TEN',
        logo_path='./logos/ncaab/213.png',
        facts_basename='penn_state_facts.json',
        news_keywords=('PENN STATE', 'NITTANY', 'BRYCE JORDAN', 'RHOADES'),
        win_chant=('WE ARE', 'PENN STATE!'),
    ),
    'purdue': NCAABTeamPack(
        slug='purdue',
        espn_team_id='2509',
        abbrev='PUR',
        name='Purdue Boilermakers',
        short_name='Boilers',
        header_name='PURDUE HOOPS',
        primary_color=(18, 18, 18),
        accent_color=(218, 190, 125),
        conference_id='7',
        conference_name='BIG TEN',
        logo_path='./logos/ncaab/2509.png',
        facts_basename='purdue_facts.json',
        news_keywords=('PURDUE', 'BOILERMAKERS', 'PAINTER', 'MACKEY'),
        win_chant=('BOILER UP!', 'HAMMER DOWN'),
    ),
    'rutgers': NCAABTeamPack(
        slug='rutgers',
        espn_team_id='164',
        abbrev='RUTG',
        name='Rutgers Scarlet Knights',
        short_name='Rutgers',
        header_name='RUTGERS',
        primary_color=(18, 18, 18),
        accent_color=(235, 30, 50),
        conference_id='7',
        conference_name='BIG TEN',
        logo_path='./logos/ncaab/164.png',
        facts_basename='rutgers_facts.json',
        news_keywords=('RUTGERS', 'SCARLET KNIGHTS', 'PIKIELL', 'JERSEY MIKE'),
        win_chant=('R-U!', 'RAH RAH!'),
    ),
    'ucla': NCAABTeamPack(
        slug='ucla',
        espn_team_id='26',
        abbrev='UCLA',
        name='UCLA Bruins',
        short_name='Bruins',
        header_name='UCLA HOOPS',
        primary_color=(12, 50, 95),
        accent_color=(255, 209, 0),
        conference_id='7',
        conference_name='BIG TEN',
        logo_path='./logos/ncaab/26.png',
        facts_basename='ucla_facts.json',
        news_keywords=('UCLA', 'CRONIN', 'PAULEY', 'WESTWOOD'),
        win_chant=('U-C-L-A!', 'FIGHT!'),
    ),
    'usc': NCAABTeamPack(
        slug='usc',
        espn_team_id='30',
        abbrev='USC',
        name='USC Trojans',
        short_name='Trojans',
        header_name='USC HOOPS',
        primary_color=(153, 27, 30),
        accent_color=(255, 204, 0),
        conference_id='7',
        conference_name='BIG TEN',
        logo_path='./logos/ncaab/30.png',
        facts_basename='usc_facts.json',
        # 'USC ' with the space: bare 'USC' is inside 'MUSCLE'
        news_keywords=('USC ', 'TROJANS', 'MUSSELMAN', 'GALEN CENTER'),
        win_chant=('FIGHT ON!', 'GO TROJANS'),
    ),
    'washington': NCAABTeamPack(
        slug='washington',
        espn_team_id='264',
        abbrev='WASH',
        name='Washington Huskies',
        short_name='Huskies',
        header_name='WASHINGTON',
        primary_color=(30, 0, 70),
        accent_color=(240, 215, 150),
        conference_id='7',
        conference_name='BIG TEN',
        logo_path='./logos/ncaab/264.png',
        facts_basename='washington_facts.json',
        # No bare 'WASHINGTON' (Washington State) or 'HUSKIES' (UConn)
        news_keywords=('WASHINGTON HUSKIES', 'SPRINKLE', 'HEC ED', 'ALASKA AIRLINES ARENA'),
        win_chant=('GO DAWGS!', 'BOW DOWN!'),
    ),
    'wisconsin': NCAABTeamPack(
        slug='wisconsin',
        espn_team_id='275',
        abbrev='WIS',
        name='Wisconsin Badgers',
        short_name='Badgers',
        header_name='WISCONSIN',
        primary_color=(160, 0, 0),
        accent_color=(255, 230, 170),
        conference_id='7',
        conference_name='BIG TEN',
        logo_path='./logos/ncaab/275.png',
        facts_basename='wisconsin_facts.json',
        news_keywords=('WISCONSIN', 'BADGERS', 'GREG GARD', 'KOHL CENTER'),
        win_chant=('ON WISCONSIN', 'GO BADGERS!'),
    ),
    # SEC. Ids, abbreviations and coaches (in news_keywords) are
    # from ESPN as of 2026-11-30.
    'alabama': NCAABTeamPack(
        slug='alabama',
        espn_team_id='333',
        abbrev='ALA',
        name='Alabama Crimson Tide',
        short_name='Bama',
        header_name='ALABAMA',
        primary_color=(105, 12, 30),
        accent_color=(255, 232, 185),
        conference_id='23',
        conference_name='SEC',
        logo_path='./logos/ncaab/333.png',
        facts_basename='alabama_facts.json',
        news_keywords=(
            'ALABAMA',
            'CRIMSON TIDE',
            'NATE OATS',
            'COLEMAN COLISEUM',
        ),
        win_chant=('ROLL TIDE!', 'ROLL!'),
    ),
    'arkansas': NCAABTeamPack(
        slug='arkansas',
        espn_team_id='8',
        abbrev='ARK',
        name='Arkansas Razorbacks',
        short_name='Hogs',
        header_name='ARKANSAS',
        primary_color=(70, 8, 20),
        accent_color=(255, 232, 185),
        conference_id='23',
        conference_name='SEC',
        logo_path='./logos/ncaab/8.png',
        facts_basename='arkansas_facts.json',
        news_keywords=(
            'ARKANSAS',
            'RAZORBACKS',
            'CALIPARI',
            'BUD WALTON',
        ),
        win_chant=('WOO PIG', 'SOOIE!'),
    ),
    'auburn': NCAABTeamPack(
        slug='auburn',
        espn_team_id='2',
        abbrev='AUB',
        name='Auburn Tigers',
        short_name='Tigers',
        header_name='AUBURN',
        primary_color=(12, 35, 64),
        accent_color=(242, 101, 34),
        conference_id='23',
        conference_name='SEC',
        logo_path='./logos/ncaab/2.png',
        facts_basename='auburn_facts.json',
        news_keywords=(
            'AUBURN',
            'STEVEN PEARL',
            'NEVILLE ARENA',
        ),
        win_chant=('WAR EAGLE!', 'GO TIGERS!'),
    ),
    'florida': NCAABTeamPack(
        slug='florida',
        espn_team_id='57',
        abbrev='FLA',
        name='Florida Gators',
        short_name='Gators',
        header_name='FLORIDA',
        primary_color=(0, 30, 110),
        accent_color=(250, 90, 30),
        conference_id='23',
        conference_name='SEC',
        logo_path='./logos/ncaab/57.png',
        facts_basename='florida_facts.json',
        # No bare 'FLORIDA': it would match every Florida State headline
        news_keywords=(
            'GATORS',
            'GAINESVILLE',
            "O'CONNELL CENTER",
            'TODD GOLDEN',
        ),
        win_chant=('GO GATORS!', 'CHOMP!'),
    ),
    'georgia': NCAABTeamPack(
        slug='georgia',
        espn_team_id='61',
        abbrev='UGA',
        name='Georgia Bulldogs',
        short_name='Dawgs',
        header_name='GEORGIA',
        primary_color=(18, 18, 18),
        accent_color=(225, 25, 50),
        conference_id='23',
        conference_name='SEC',
        logo_path='./logos/ncaab/61.png',
        facts_basename='georgia_facts.json',
        # No bare 'GEORGIA': it would match Georgia Tech and Georgia State
        news_keywords=(
            'GEORGIA BULLDOGS',
            'UGA ',
            'MIKE WHITE',
            'STEGEMAN',
        ),
        win_chant=('GO DAWGS!', 'SIC EM!'),
    ),
    'lsu': NCAABTeamPack(
        slug='lsu',
        espn_team_id='99',
        abbrev='LSU',
        name='LSU Tigers',
        short_name='Tigers',
        header_name='LSU HOOPS',
        primary_color=(55, 20, 100),
        accent_color=(253, 208, 35),
        conference_id='23',
        conference_name='SEC',
        logo_path='./logos/ncaab/99.png',
        facts_basename='lsu_facts.json',
        news_keywords=(
            'LSU',
            'WILL WADE',
            'MARAVICH',
            'BATON ROUGE',
        ),
        win_chant=('GEAUX', 'TIGERS!'),
    ),
    'mississippi_state': NCAABTeamPack(
        slug='mississippi_state',
        espn_team_id='344',
        abbrev='MSST',
        name='Mississippi State Bulldogs',
        short_name='Miss St',
        header_name='MISS STATE',
        primary_color=(62, 64, 68),
        accent_color=(255, 232, 185),
        conference_id='23',
        conference_name='SEC',
        logo_path='./logos/ncaab/344.png',
        facts_basename='mississippi_state_facts.json',
        news_keywords=(
            'MISSISSIPPI STATE',
            'CHRIS JANS',
            'HUMPHREY COLISEUM',
            'STARKVILLE',
        ),
        win_chant=('HAIL STATE!', 'GO DAWGS!'),
    ),
    'missouri': NCAABTeamPack(
        slug='missouri',
        espn_team_id='142',
        abbrev='MIZ',
        name='Missouri Tigers',
        short_name='Mizzou',
        header_name='MIZZOU',
        primary_color=(18, 18, 18),
        accent_color=(241, 184, 45),
        conference_id='23',
        conference_name='SEC',
        logo_path='./logos/ncaab/142.png',
        facts_basename='missouri_facts.json',
        # No bare 'MISSOURI': it would match Missouri State
        news_keywords=(
            'MIZZOU',
            'MISSOURI TIGERS',
            'DENNIS GATES',
        ),
        win_chant=('M-I-Z!', 'Z-O-U!'),
    ),
    'oklahoma': NCAABTeamPack(
        slug='oklahoma',
        espn_team_id='201',
        abbrev='OU',
        name='Oklahoma Sooners',
        short_name='Sooners',
        header_name='OKLAHOMA',
        primary_color=(70, 8, 10),
        accent_color=(255, 232, 185),
        conference_id='23',
        conference_name='SEC',
        logo_path='./logos/ncaab/201.png',
        facts_basename='oklahoma_facts.json',
        # No bare 'OKLAHOMA': it would match every Oklahoma State headline
        news_keywords=(
            'SOONERS',
            'PORTER MOSER',
            'LLOYD NOBLE',
            'NORMAN',
        ),
        win_chant=('BOOMER!', 'SOONER!'),
    ),
    'ole_miss': NCAABTeamPack(
        slug='ole_miss',
        espn_team_id='145',
        abbrev='MISS',
        name='Ole Miss Rebels',
        short_name='Rebels',
        header_name='OLE MISS',
        primary_color=(19, 41, 75),
        accent_color=(230, 45, 60),
        conference_id='23',
        conference_name='SEC',
        logo_path='./logos/ncaab/145.png',
        facts_basename='ole_miss_facts.json',
        news_keywords=(
            'OLE MISS',
            'CHRIS BEARD',
            'SJB PAVILION',
        ),
        win_chant=('HOTTY TODDY', 'GO REBELS!'),
    ),
    'south_carolina': NCAABTeamPack(
        slug='south_carolina',
        espn_team_id='2579',
        abbrev='SC',
        name='South Carolina Gamecocks',
        short_name='Carolina',
        header_name='S. CAROLINA',
        primary_color=(18, 18, 18),
        accent_color=(205, 25, 50),
        conference_id='23',
        conference_name='SEC',
        logo_path='./logos/ncaab/2579.png',
        facts_basename='south_carolina_facts.json',
        news_keywords=(
            'SOUTH CAROLINA',
            'GAMECOCKS',
            'LAMONT PARIS',
            'COLONIAL LIFE',
        ),
        win_chant=('GO COCKS!', 'GAMECOCKS!'),
    ),
    'tennessee': NCAABTeamPack(
        slug='tennessee',
        espn_team_id='2633',
        abbrev='TENN',
        name='Tennessee Volunteers',
        short_name='Vols',
        header_name='TENNESSEE',
        primary_color=(45, 45, 48),
        accent_color=(255, 130, 0),
        conference_id='23',
        conference_name='SEC',
        logo_path='./logos/ncaab/2633.png',
        facts_basename='tennessee_facts.json',
        # Orange and white on smokey gray: white text is unreadable on orange
        news_keywords=(
            'VOLUNTEERS',
            'VOLS',
            'RICK BARNES',
            'THOMPSON-BOLING',
            'KNOXVILLE',
        ),
        win_chant=('GO VOLS!', 'ROCKY TOP!'),
    ),
    'texas_am': NCAABTeamPack(
        slug='texas_am',
        espn_team_id='245',
        abbrev='TA&M',
        name='Texas A&M Aggies',
        short_name='Aggies',
        header_name='TEXAS A&M',
        primary_color=(80, 0, 0),
        accent_color=(255, 232, 185),
        conference_id='23',
        conference_name='SEC',
        logo_path='./logos/ncaab/245.png',
        facts_basename='texas_am_facts.json',
        news_keywords=(
            'TEXAS A&M',
            'BUCKY MCMILLAN',
            'REED ARENA',
            'COLLEGE STATION',
        ),
        win_chant=('GIG EM!', 'WHOOP!'),
    ),
    'texas': NCAABTeamPack(
        slug='texas',
        espn_team_id='251',
        abbrev='TEX',
        name='Texas Longhorns',
        short_name='Horns',
        header_name='TEXAS HOOPS',
        primary_color=(150, 70, 20),
        accent_color=(255, 232, 185),
        conference_id='23',
        conference_name='SEC',
        logo_path='./logos/ncaab/251.png',
        facts_basename='texas_facts.json',
        # No bare 'TEXAS': half the Big 12 and SEC would match
        news_keywords=(
            'LONGHORNS',
            'SEAN MILLER',
            'MOODY CENTER',
            'AUSTIN',
        ),
        win_chant=('HOOK EM!', 'HORNS!'),
    ),
    'vanderbilt': NCAABTeamPack(
        slug='vanderbilt',
        espn_team_id='238',
        abbrev='VAN',
        name='Vanderbilt Commodores',
        short_name='Vandy',
        header_name='VANDERBILT',
        primary_color=(18, 18, 18),
        accent_color=(220, 185, 120),
        conference_id='23',
        conference_name='SEC',
        logo_path='./logos/ncaab/238.png',
        facts_basename='vanderbilt_facts.json',
        news_keywords=(
            'VANDERBILT',
            'COMMODORES',
            'BYINGTON',
            'MEMORIAL GYM',
        ),
        win_chant=('ANCHOR', 'DOWN!'),
    ),
    # ACC. Ids, abbreviations and coaches (in news_keywords) are
    # from ESPN as of 2026-11-30.
    'boston_college': NCAABTeamPack(
        slug='boston_college',
        espn_team_id='103',
        abbrev='BC',
        name='Boston College Eagles',
        short_name='Eagles',
        header_name='BOSTON COLL',
        primary_color=(110, 20, 38),
        accent_color=(225, 200, 140),
        conference_id='2',
        conference_name='ACC',
        logo_path='./logos/ncaab/103.png',
        facts_basename='boston_college_facts.json',
        news_keywords=(
            'BOSTON COLLEGE',
            'LUKE MURRAY',
            'CONTE FORUM',
            'CHESTNUT HILL',
        ),
        win_chant=('GO EAGLES!', 'FOR BOSTON!'),
    ),
    'california': NCAABTeamPack(
        slug='california',
        espn_team_id='25',
        abbrev='CAL',
        name='California Golden Bears',
        short_name='Bears',
        header_name='CAL HOOPS',
        primary_color=(4, 30, 66),
        accent_color=(255, 199, 44),
        conference_id='2',
        conference_name='ACC',
        logo_path='./logos/ncaab/25.png',
        facts_basename='california_facts.json',
        news_keywords=(
            'GOLDEN BEARS',
            'CAL BEARS',
            'MADSEN',
            'HAAS PAVILION',
            'BERKELEY',
        ),
        win_chant=('GO BEARS!', 'ROLL ON!'),
    ),
    'clemson': NCAABTeamPack(
        slug='clemson',
        espn_team_id='228',
        abbrev='CLEM',
        name='Clemson Tigers',
        short_name='Tigers',
        header_name='CLEMSON',
        primary_color=(60, 30, 100),
        accent_color=(245, 110, 20),
        conference_id='2',
        conference_name='ACC',
        logo_path='./logos/ncaab/228.png',
        facts_basename='clemson_facts.json',
        news_keywords=(
            'CLEMSON',
            'BROWNELL',
            'LITTLEJOHN',
        ),
        win_chant=('GO TIGERS!', 'ALL IN!'),
    ),
    'duke': NCAABTeamPack(
        slug='duke',
        espn_team_id='150',
        abbrev='DUKE',
        name='Duke Blue Devils',
        short_name='Duke',
        header_name='DUKE HOOPS',
        primary_color=(0, 40, 115),
        accent_color=(150, 200, 255),
        conference_id='2',
        conference_name='ACC',
        logo_path='./logos/ncaab/150.png',
        facts_basename='duke_facts.json',
        news_keywords=(
            'DUKE',
            'SCHEYER',
            'CAMERON INDOOR',
            'BLUE DEVILS',
        ),
        win_chant=('GO DUKE!', 'LETS GO DUKE'),
    ),
    'florida_state': NCAABTeamPack(
        slug='florida_state',
        espn_team_id='52',
        abbrev='FSU',
        name='Florida State Seminoles',
        short_name='Noles',
        header_name='FLORIDA ST',
        primary_color=(95, 25, 40),
        accent_color=(225, 200, 140),
        conference_id='2',
        conference_name='ACC',
        logo_path='./logos/ncaab/52.png',
        facts_basename='florida_state_facts.json',
        news_keywords=(
            'FLORIDA STATE',
            'SEMINOLES',
            'LOUCKS',
            'TUCKER CENTER',
        ),
        win_chant=('GO NOLES!', 'F-S-U!'),
    ),
    'georgia_tech': NCAABTeamPack(
        slug='georgia_tech',
        espn_team_id='59',
        abbrev='GT',
        name='Georgia Tech Yellow Jackets',
        short_name='Jackets',
        header_name='GEORGIA TECH',
        primary_color=(0, 37, 76),
        accent_color=(220, 195, 120),
        conference_id='2',
        conference_name='ACC',
        logo_path='./logos/ncaab/59.png',
        facts_basename='georgia_tech_facts.json',
        news_keywords=(
            'GEORGIA TECH',
            'YELLOW JACKETS',
            'SCOTT CROSS',
            'MCCAMISH',
        ),
        win_chant=('GO JACKETS!', 'STING EM!'),
    ),
    'louisville': NCAABTeamPack(
        slug='louisville',
        espn_team_id='97',
        abbrev='LOU',
        name='Louisville Cardinals',
        short_name='Cards',
        header_name='LOUISVILLE',
        primary_color=(18, 18, 18),
        accent_color=(225, 25, 45),
        conference_id='2',
        conference_name='ACC',
        logo_path='./logos/ncaab/97.png',
        facts_basename='louisville_facts.json',
        news_keywords=(
            'LOUISVILLE',
            'PAT KELSEY',
            'YUM! CENTER',
            'YUM CENTER',
        ),
        win_chant=('GO CARDS!', 'LS UP!'),
    ),
    'miami': NCAABTeamPack(
        slug='miami',
        espn_team_id='2390',
        abbrev='MIA',
        name='Miami Hurricanes',
        short_name='Canes',
        header_name='MIAMI HOOPS',
        primary_color=(0, 80, 48),
        accent_color=(244, 115, 33),
        conference_id='2',
        conference_name='ACC',
        logo_path='./logos/ncaab/2390.png',
        facts_basename='miami_facts.json',
        # No bare 'MIAMI': it would match Miami (Ohio)
        news_keywords=(
            'MIAMI HURRICANES',
            'HURRICANES',
            'JAI LUCAS',
            'WATSCO',
            'CORAL GABLES',
        ),
        win_chant=('GO CANES!', 'THE U!'),
    ),
    'nc_state': NCAABTeamPack(
        slug='nc_state',
        espn_team_id='152',
        abbrev='NCSU',
        name='NC State Wolfpack',
        short_name='Wolfpack',
        header_name='NC STATE',
        primary_color=(18, 18, 18),
        accent_color=(225, 20, 30),
        conference_id='2',
        conference_name='ACC',
        logo_path='./logos/ncaab/152.png',
        facts_basename='nc_state_facts.json',
        news_keywords=(
            'NC STATE',
            'N.C. STATE',
            'WOLFPACK',
            'GAINEY',
            'LENOVO CENTER',
        ),
        win_chant=('GO PACK!', 'WOLF! PACK!'),
    ),
    'north_carolina': NCAABTeamPack(
        slug='north_carolina',
        espn_team_id='153',
        abbrev='UNC',
        name='North Carolina Tar Heels',
        short_name='Heels',
        header_name='UNC HOOPS',
        primary_color=(19, 41, 75),
        accent_color=(123, 175, 212),
        conference_id='2',
        conference_name='ACC',
        logo_path='./logos/ncaab/153.png',
        facts_basename='north_carolina_facts.json',
        # Carolina blue is the highlight on navy: white text is unreadable on Carolina blue
        news_keywords=(
            'TAR HEELS',
            'UNC ',
            'DEAN DOME',
            'MICHAEL MALONE',
            'CHAPEL HILL',
        ),
        win_chant=('GO HEELS!', 'TAR! HEELS!'),
    ),
    'notre_dame': NCAABTeamPack(
        slug='notre_dame',
        espn_team_id='87',
        abbrev='ND',
        name='Notre Dame Fighting Irish',
        short_name='Irish',
        header_name='NOTRE DAME',
        primary_color=(12, 35, 64),
        accent_color=(215, 170, 40),
        conference_id='2',
        conference_name='ACC',
        logo_path='./logos/ncaab/87.png',
        facts_basename='notre_dame_facts.json',
        news_keywords=(
            'NOTRE DAME',
            'FIGHTING IRISH',
            'SHREWSBERRY',
            'PURCELL',
        ),
        win_chant=('GO IRISH!', 'HERE COME', 'THE IRISH!'),
    ),
    'pittsburgh': NCAABTeamPack(
        slug='pittsburgh',
        espn_team_id='221',
        abbrev='PITT',
        name='Pittsburgh Panthers',
        short_name='Panthers',
        header_name='PITT HOOPS',
        primary_color=(0, 45, 125),
        accent_color=(255, 184, 28),
        conference_id='2',
        conference_name='ACC',
        logo_path='./logos/ncaab/221.png',
        facts_basename='pittsburgh_facts.json',
        news_keywords=(
            'PITT ',
            'PITTSBURGH PANTHERS',
            'JEFF CAPEL',
            'PETERSEN EVENTS',
            'OAKLAND ZOO',
        ),
        win_chant=('HAIL TO PITT', 'H2P!'),
    ),
    'smu': NCAABTeamPack(
        slug='smu',
        espn_team_id='2567',
        abbrev='SMU',
        name='SMU Mustangs',
        short_name='Mustangs',
        header_name='SMU HOOPS',
        primary_color=(10, 35, 110),
        accent_color=(255, 70, 70),
        conference_id='2',
        conference_name='ACC',
        logo_path='./logos/ncaab/2567.png',
        facts_basename='smu_facts.json',
        news_keywords=(
            'SMU',
            'MUSTANGS',
            'ENFIELD',
            'MOODY COLISEUM',
        ),
        win_chant=('PONY UP!', 'GO MUSTANGS'),
    ),
    'stanford': NCAABTeamPack(
        slug='stanford',
        espn_team_id='24',
        abbrev='STAN',
        name='Stanford Cardinal',
        short_name='Cardinal',
        header_name='STANFORD',
        primary_color=(120, 18, 18),
        accent_color=(255, 232, 185),
        conference_id='2',
        conference_name='ACC',
        logo_path='./logos/ncaab/24.png',
        facts_basename='stanford_facts.json',
        news_keywords=(
            'STANFORD',
            'KYLE SMITH',
            'MAPLES PAVILION',
        ),
        win_chant=('GO CARD!', 'FEAR THE', 'TREE!'),
    ),
    'syracuse': NCAABTeamPack(
        slug='syracuse',
        espn_team_id='183',
        abbrev='SYR',
        name='Syracuse Orange',
        short_name='Orange',
        header_name='SYRACUSE',
        primary_color=(0, 14, 84),
        accent_color=(247, 105, 0),
        conference_id='2',
        conference_name='ACC',
        logo_path='./logos/ncaab/183.png',
        facts_basename='syracuse_facts.json',
        news_keywords=(
            'SYRACUSE',
            'MCNAMARA',
            'JMA WIRELESS',
            'CARRIER DOME',
        ),
        win_chant=('GO ORANGE!', 'CUSE!'),
    ),
    'virginia': NCAABTeamPack(
        slug='virginia',
        espn_team_id='258',
        abbrev='UVA',
        name='Virginia Cavaliers',
        short_name='Hoos',
        header_name='VIRGINIA',
        primary_color=(35, 45, 75),
        accent_color=(250, 100, 40),
        conference_id='2',
        conference_name='ACC',
        logo_path='./logos/ncaab/258.png',
        facts_basename='virginia_facts.json',
        # No bare 'VIRGINIA': it would match Virginia Tech and VCU
        news_keywords=(
            'VIRGINIA CAVALIERS',
            'CAVALIERS',
            'UVA ',
            'RYAN ODOM',
            'JOHN PAUL JONES ARENA',
            'WAHOOS',
        ),
        win_chant=('WAHOOWA!', 'GO HOOS!'),
    ),
    'virginia_tech': NCAABTeamPack(
        slug='virginia_tech',
        espn_team_id='259',
        abbrev='VT',
        name='Virginia Tech Hokies',
        short_name='Hokies',
        header_name='VIRGINIA TECH',
        primary_color=(100, 20, 45),
        accent_color=(240, 120, 45),
        conference_id='2',
        conference_name='ACC',
        logo_path='./logos/ncaab/259.png',
        facts_basename='virginia_tech_facts.json',
        news_keywords=(
            'VIRGINIA TECH',
            'HOKIES',
            'MIKE YOUNG',
            'CASSELL',
        ),
        win_chant=('GO HOKIES!', 'LETS GO!'),
    ),
    'wake_forest': NCAABTeamPack(
        slug='wake_forest',
        espn_team_id='154',
        abbrev='WAKE',
        name='Wake Forest Demon Deacons',
        short_name='Deacs',
        header_name='WAKE FOREST',
        primary_color=(18, 18, 18),
        accent_color=(215, 190, 125),
        conference_id='2',
        conference_name='ACC',
        logo_path='./logos/ncaab/154.png',
        facts_basename='wake_forest_facts.json',
        news_keywords=(
            'WAKE FOREST',
            'DEMON DEACONS',
            'STEVE FORBES',
            'JOEL COLISEUM',
        ),
        win_chant=('GO DEACS!', 'GO WAKE!'),
    ),
    # BIG 12. Ids, abbreviations and coaches (in news_keywords) are
    # from ESPN as of 2026-11-30.
    'arizona_state': NCAABTeamPack(
        slug='arizona_state',
        espn_team_id='9',
        abbrev='ASU',
        name='Arizona State Sun Devils',
        short_name='Devils',
        header_name='ARIZONA ST',
        primary_color=(110, 22, 50),
        accent_color=(255, 198, 39),
        conference_id='8',
        conference_name='BIG 12',
        logo_path='./logos/ncaab/9.png',
        facts_basename='arizona_state_facts.json',
        news_keywords=(
            'ARIZONA STATE',
            'SUN DEVILS',
            'RANDY BENNETT',
            'DESERT FINANCIAL',
        ),
        win_chant=('FORKS UP!', 'GO DEVILS!'),
    ),
    'arizona': NCAABTeamPack(
        slug='arizona',
        espn_team_id='12',
        abbrev='ARIZ',
        name='Arizona Wildcats',
        short_name='Wildcats',
        header_name='ARIZONA',
        primary_color=(0, 38, 85),
        accent_color=(235, 40, 70),
        conference_id='8',
        conference_name='BIG 12',
        logo_path='./logos/ncaab/12.png',
        facts_basename='arizona_facts.json',
        # No bare 'ARIZONA': it would match every Arizona State headline
        news_keywords=(
            'ARIZONA WILDCATS',
            'TOMMY LLOYD',
            'MCKALE',
            'TUCSON',
        ),
        win_chant=('BEAR DOWN!', 'GO CATS!'),
    ),
    'byu': NCAABTeamPack(
        slug='byu',
        espn_team_id='252',
        abbrev='BYU',
        name='BYU Cougars',
        short_name='Cougars',
        header_name='BYU HOOPS',
        primary_color=(0, 46, 93),
        accent_color=(150, 200, 255),
        conference_id='8',
        conference_name='BIG 12',
        logo_path='./logos/ncaab/252.png',
        facts_basename='byu_facts.json',
        news_keywords=(
            'BYU',
            'KEVIN YOUNG',
            'MARRIOTT CENTER',
            'PROVO',
        ),
        win_chant=('GO COUGARS!', 'RISE AND', 'SHOUT!'),
    ),
    'baylor': NCAABTeamPack(
        slug='baylor',
        espn_team_id='239',
        abbrev='BAY',
        name='Baylor Bears',
        short_name='Bears',
        header_name='BAYLOR',
        primary_color=(18, 65, 48),
        accent_color=(255, 184, 28),
        conference_id='8',
        conference_name='BIG 12',
        logo_path='./logos/ncaab/239.png',
        facts_basename='baylor_facts.json',
        news_keywords=(
            'BAYLOR',
            'SCOTT DREW',
            'FOSTER PAVILION',
            'WACO',
        ),
        win_chant=('SIC EM!', 'GO BEARS!'),
    ),
    'cincinnati': NCAABTeamPack(
        slug='cincinnati',
        espn_team_id='2132',
        abbrev='CIN',
        name='Cincinnati Bearcats',
        short_name='Bearcats',
        header_name='CINCINNATI',
        primary_color=(18, 18, 18),
        accent_color=(225, 20, 45),
        conference_id='8',
        conference_name='BIG 12',
        logo_path='./logos/ncaab/2132.png',
        facts_basename='cincinnati_facts.json',
        news_keywords=(
            'CINCINNATI',
            'BEARCATS',
            'CALHOUN',
            'FIFTH THIRD ARENA',
        ),
        win_chant=('GO CATS!', 'BEARCATS!'),
    ),
    'colorado': NCAABTeamPack(
        slug='colorado',
        espn_team_id='38',
        abbrev='COLO',
        name='Colorado Buffaloes',
        short_name='Buffs',
        header_name='COLORADO',
        primary_color=(18, 18, 18),
        accent_color=(207, 184, 124),
        conference_id='8',
        conference_name='BIG 12',
        logo_path='./logos/ncaab/38.png',
        facts_basename='colorado_facts.json',
        # No bare 'COLORADO': it would match Colorado State
        news_keywords=(
            'COLORADO BUFF',
            'BUFFALOES',
            'TAD BOYLE',
            'CU EVENTS CENTER',
            'BOULDER',
        ),
        win_chant=('SKO BUFFS!', 'GO BUFFS!'),
    ),
    'houston': NCAABTeamPack(
        slug='houston',
        espn_team_id='248',
        abbrev='HOU',
        name='Houston Cougars',
        short_name='Coogs',
        header_name='HOUSTON',
        primary_color=(150, 12, 32),
        accent_color=(255, 232, 185),
        conference_id='8',
        conference_name='BIG 12',
        logo_path='./logos/ncaab/248.png',
        facts_basename='houston_facts.json',
        # No bare 'HOUSTON': it would match Sam Houston and Houston Christian
        news_keywords=(
            'HOUSTON COUGARS',
            'KELVIN SAMPSON',
            'FERTITTA CENTER',
            'COOGS',
        ),
        win_chant=('GO COOGS!', 'WHOSE HOUSE', 'COOGS HOUSE'),
    ),
    'iowa_state': NCAABTeamPack(
        slug='iowa_state',
        espn_team_id='66',
        abbrev='ISU',
        name='Iowa State Cyclones',
        short_name='Cyclones',
        header_name='IOWA STATE',
        primary_color=(130, 20, 35),
        accent_color=(255, 199, 42),
        conference_id='8',
        conference_name='BIG 12',
        logo_path='./logos/ncaab/66.png',
        facts_basename='iowa_state_facts.json',
        news_keywords=(
            'IOWA STATE',
            'CYCLONES',
            'OTZELBERGER',
            'HILTON COLISEUM',
        ),
        win_chant=('CYCLONE!', 'POWER!'),
    ),
    'kansas': NCAABTeamPack(
        slug='kansas',
        espn_team_id='2305',
        abbrev='KU',
        name='Kansas Jayhawks',
        short_name='Jayhawks',
        header_name='KANSAS',
        primary_color=(0, 60, 150),
        accent_color=(255, 80, 90),
        conference_id='8',
        conference_name='BIG 12',
        logo_path='./logos/ncaab/2305.png',
        facts_basename='kansas_facts.json',
        # No bare 'KANSAS': it would match every Kansas State headline
        news_keywords=(
            'KANSAS JAYHAWKS',
            'JAYHAWKS',
            'BILL SELF',
            'ALLEN FIELDHOUSE',
            'LAWRENCE',
        ),
        win_chant=('ROCK CHALK', 'JAYHAWK!'),
    ),
    'kansas_state': NCAABTeamPack(
        slug='kansas_state',
        espn_team_id='2306',
        abbrev='KSU',
        name='Kansas State Wildcats',
        short_name='K-State',
        header_name='KANSAS STATE',
        primary_color=(18, 18, 18),
        accent_color=(180, 145, 255),
        conference_id='8',
        conference_name='BIG 12',
        logo_path='./logos/ncaab/2306.png',
        facts_basename='kansas_state_facts.json',
        news_keywords=(
            'KANSAS STATE',
            'K-STATE',
            'CASEY ALEXANDER',
            'BRAMLAGE',
        ),
        win_chant=('K-S-U!', 'WILDCATS!'),
    ),
    'oklahoma_state': NCAABTeamPack(
        slug='oklahoma_state',
        espn_team_id='197',
        abbrev='OKST',
        name='Oklahoma State Cowboys',
        short_name='Pokes',
        header_name='OKLAHOMA ST',
        primary_color=(18, 18, 18),
        accent_color=(255, 110, 20),
        conference_id='8',
        conference_name='BIG 12',
        logo_path='./logos/ncaab/197.png',
        facts_basename='oklahoma_state_facts.json',
        news_keywords=(
            'OKLAHOMA STATE',
            'STEVE LUTZ',
            'GALLAGHER-IBA',
            'STILLWATER',
        ),
        win_chant=('GO POKES!', 'ORANGE', 'POWER!'),
    ),
    'tcu': NCAABTeamPack(
        slug='tcu',
        espn_team_id='2628',
        abbrev='TCU',
        name='TCU Horned Frogs',
        short_name='Frogs',
        header_name='TCU HOOPS',
        primary_color=(30, 30, 34),
        accent_color=(195, 155, 255),
        conference_id='8',
        conference_name='BIG 12',
        logo_path='./logos/ncaab/2628.png',
        facts_basename='tcu_facts.json',
        news_keywords=(
            'TCU',
            'HORNED FROGS',
            'JAMIE DIXON',
            'SCHOLLMAIER',
        ),
        win_chant=('GO FROGS!', 'RIFF RAM!'),
    ),
    'texas_tech': NCAABTeamPack(
        slug='texas_tech',
        espn_team_id='2641',
        abbrev='TTU',
        name='Texas Tech Red Raiders',
        short_name='Raiders',
        header_name='TEXAS TECH',
        primary_color=(18, 18, 18),
        accent_color=(230, 35, 30),
        conference_id='8',
        conference_name='BIG 12',
        logo_path='./logos/ncaab/2641.png',
        facts_basename='texas_tech_facts.json',
        news_keywords=(
            'TEXAS TECH',
            'RED RAIDERS',
            'MCCASLAND',
            'UNITED SUPERMARKETS ARENA',
            'LUBBOCK',
        ),
        win_chant=('WRECK EM!', 'GUNS UP!'),
    ),
    'ucf': NCAABTeamPack(
        slug='ucf',
        espn_team_id='2116',
        abbrev='UCF',
        name='UCF Knights',
        short_name='Knights',
        header_name='UCF HOOPS',
        primary_color=(18, 18, 18),
        accent_color=(215, 180, 90),
        conference_id='8',
        conference_name='BIG 12',
        logo_path='./logos/ncaab/2116.png',
        facts_basename='ucf_facts.json',
        news_keywords=(
            'UCF',
            'DAWKINS',
            'ADDITION FINANCIAL',
        ),
        win_chant=('GO KNIGHTS!', 'CHARGE ON!'),
    ),
    'utah': NCAABTeamPack(
        slug='utah',
        espn_team_id='254',
        abbrev='UTAH',
        name='Utah Utes',
        short_name='Utes',
        header_name='UTAH HOOPS',
        primary_color=(150, 0, 0),
        accent_color=(255, 232, 185),
        conference_id='8',
        conference_name='BIG 12',
        logo_path='./logos/ncaab/254.png',
        facts_basename='utah_facts.json',
        # No bare 'UTAH': it would match Utah State, Utah Valley and Utah Tech
        news_keywords=(
            'UTAH UTES',
            'UTES',
            'ALEX JENSEN',
            'HUNTSMAN CENTER',
            'SALT LAKE',
        ),
        win_chant=('GO UTES!', 'UTAH MAN!'),
    ),
    'west_virginia': NCAABTeamPack(
        slug='west_virginia',
        espn_team_id='277',
        abbrev='WVU',
        name='West Virginia Mountaineers',
        short_name='WVU',
        header_name='WEST VIRGINIA',
        primary_color=(0, 40, 85),
        accent_color=(234, 170, 0),
        conference_id='8',
        conference_name='BIG 12',
        logo_path='./logos/ncaab/277.png',
        facts_basename='west_virginia_facts.json',
        news_keywords=(
            'WEST VIRGINIA',
            'MOUNTAINEERS',
            'ROSS HODGE',
            'WVU ',
        ),
        win_chant=("LET'S GO!", 'MOUNTAINEERS'),
    ),
    # BIG EAST. Ids, abbreviations and coaches (in news_keywords) are
    # from ESPN as of 2026-11-30.
    'butler': NCAABTeamPack(
        slug='butler',
        espn_team_id='2086',
        abbrev='BTLR',
        name='Butler Bulldogs',
        short_name='Bulldogs',
        header_name='BUTLER',
        primary_color=(15, 25, 90),
        accent_color=(110, 195, 240),
        conference_id='4',
        conference_name='BIG EAST',
        logo_path='./logos/ncaab/2086.png',
        facts_basename='butler_facts.json',
        news_keywords=(
            'BUTLER',
            'HINKLE',
            'NORED',
        ),
        win_chant=('GO DAWGS!', 'BUTLER WAY!'),
    ),
    'creighton': NCAABTeamPack(
        slug='creighton',
        espn_team_id='156',
        abbrev='CREI',
        name='Creighton Bluejays',
        short_name='Bluejays',
        header_name='CREIGHTON',
        primary_color=(0, 60, 130),
        accent_color=(140, 195, 240),
        conference_id='4',
        conference_name='BIG EAST',
        logo_path='./logos/ncaab/156.png',
        facts_basename='creighton_facts.json',
        news_keywords=(
            'CREIGHTON',
            'BLUEJAYS',
            'ALAN HUSS',
            'CHI HEALTH CENTER',
        ),
        win_chant=('GO JAYS!', 'ROLL JAYS!'),
    ),
    'depaul': NCAABTeamPack(
        slug='depaul',
        espn_team_id='305',
        abbrev='DEP',
        name='DePaul Blue Demons',
        short_name='DePaul',
        header_name='DEPAUL',
        primary_color=(20, 65, 140),
        accent_color=(255, 80, 90),
        conference_id='4',
        conference_name='BIG EAST',
        logo_path='./logos/ncaab/305.png',
        facts_basename='depaul_facts.json',
        news_keywords=(
            'DEPAUL',
            'BLUE DEMONS',
            'HOLTMANN',
            'WINTRUST ARENA',
        ),
        win_chant=('GO DEMONS!', 'DEPAUL!'),
    ),
    'georgetown': NCAABTeamPack(
        slug='georgetown',
        espn_team_id='46',
        abbrev='GTWN',
        name='Georgetown Hoyas',
        short_name='Hoyas',
        header_name='GEORGETOWN',
        primary_color=(75, 80, 88),
        accent_color=(170, 205, 240),
        conference_id='4',
        conference_name='BIG EAST',
        logo_path='./logos/ncaab/46.png',
        facts_basename='georgetown_facts.json',
        news_keywords=(
            'GEORGETOWN',
            'HOYAS',
            'ED COOLEY',
            'CAPITAL ONE ARENA',
        ),
        win_chant=('HOYA!', 'SAXA!'),
    ),
    'marquette': NCAABTeamPack(
        slug='marquette',
        espn_team_id='269',
        abbrev='MARQ',
        name='Marquette Golden Eagles',
        short_name='Eagles',
        header_name='MARQUETTE',
        primary_color=(0, 40, 95),
        accent_color=(255, 204, 0),
        conference_id='4',
        conference_name='BIG EAST',
        logo_path='./logos/ncaab/269.png',
        facts_basename='marquette_facts.json',
        news_keywords=(
            'MARQUETTE',
            'SHAKA SMART',
            'FISERV FORUM',
        ),
        win_chant=('WE ARE', 'MARQUETTE!'),
    ),
    'providence': NCAABTeamPack(
        slug='providence',
        espn_team_id='2507',
        abbrev='PROV',
        name='Providence Friars',
        short_name='Friars',
        header_name='PROVIDENCE',
        primary_color=(18, 18, 18),
        accent_color=(160, 190, 220),
        conference_id='4',
        conference_name='BIG EAST',
        logo_path='./logos/ncaab/2507.png',
        facts_basename='providence_facts.json',
        news_keywords=(
            'PROVIDENCE',
            'FRIARS',
            'HODGSON',
            'AMICA MUTUAL',
        ),
        win_chant=('GO FRIARS!', 'FRIARTOWN!'),
    ),
    'seton_hall': NCAABTeamPack(
        slug='seton_hall',
        espn_team_id='2550',
        abbrev='HALL',
        name='Seton Hall Pirates',
        short_name='Pirates',
        header_name='SETON HALL',
        primary_color=(0, 60, 135),
        accent_color=(150, 200, 245),
        conference_id='4',
        conference_name='BIG EAST',
        logo_path='./logos/ncaab/2550.png',
        facts_basename='seton_hall_facts.json',
        news_keywords=(
            'SETON HALL',
            'SHAHEEN HOLLOWAY',
            'PRUDENTIAL CENTER',
        ),
        win_chant=('GO PIRATES!', 'GO HALL!'),
    ),
    'st_johns': NCAABTeamPack(
        slug='st_johns',
        espn_team_id='2599',
        abbrev='SJU',
        name="St. John's Red Storm",
        short_name='Johnnies',
        header_name="ST. JOHN'S",
        primary_color=(18, 18, 18),
        accent_color=(230, 25, 40),
        conference_id='4',
        conference_name='BIG EAST',
        logo_path='./logos/ncaab/2599.png',
        facts_basename='st_johns_facts.json',
        # 'RICK PITINO' in full: his son Richard coaches Xavier
        news_keywords=(
            "ST. JOHN'S",
            'ST JOHNS',
            'RED STORM',
            'RICK PITINO',
            'CARNESECCA',
        ),
        win_chant=("LET'S GO", 'JOHNNIES!'),
    ),
    'uconn': NCAABTeamPack(
        slug='uconn',
        espn_team_id='41',
        abbrev='CONN',
        name='UConn Huskies',
        short_name='Huskies',
        header_name='UCONN HOOPS',
        primary_color=(12, 35, 64),
        accent_color=(170, 195, 225),
        conference_id='4',
        conference_name='BIG EAST',
        logo_path='./logos/ncaab/41.png',
        facts_basename='uconn_facts.json',
        news_keywords=(
            'UCONN',
            'CONNECTICUT',
            'DAN HURLEY',
            'GAMPEL',
            'XL CENTER',
        ),
        win_chant=('U-C-O-N-N!', 'UCONN!'),
    ),
    'villanova': NCAABTeamPack(
        slug='villanova',
        espn_team_id='222',
        abbrev='VILL',
        name='Villanova Wildcats',
        short_name='Nova',
        header_name='VILLANOVA',
        primary_color=(0, 32, 91),
        accent_color=(90, 200, 245),
        conference_id='4',
        conference_name='BIG EAST',
        logo_path='./logos/ncaab/222.png',
        facts_basename='villanova_facts.json',
        news_keywords=(
            'VILLANOVA',
            'KEVIN WILLARD',
            'FINNERAN PAVILION',
        ),
        win_chant=('GO NOVA!', 'LETS GO NOVA'),
    ),
    'xavier': NCAABTeamPack(
        slug='xavier',
        espn_team_id='2752',
        abbrev='XAV',
        name='Xavier Musketeers',
        short_name='Muskies',
        header_name='XAVIER',
        primary_color=(15, 35, 75),
        accent_color=(170, 190, 215),
        conference_id='4',
        conference_name='BIG EAST',
        logo_path='./logos/ncaab/2752.png',
        facts_basename='xavier_facts.json',
        news_keywords=(
            'XAVIER',
            'MUSKETEERS',
            'RICHARD PITINO',
            'CINTAS CENTER',
        ),
        win_chant=("LET'S GO X!", 'GO MUSKIES!'),
    ),
}


def _active_packs(config: dict | None, packs: dict, main_key: str,
                  list_key: str, default_slug: str) -> list:
    """The chosen packs for one sport, main team first.

    main_key names the main team: the only one on a single-team board,
    and the one whose game holds the screen when two play at once.
    list_key optionally adds more teams, kept in their listed order.
    Unknown and repeated slugs are dropped.
    """
    if config is None:
        config = load_user_config()
    main = config.get(main_key, default_slug)
    if main not in packs:
        main = default_slug
    listed = config.get(list_key)
    if not isinstance(listed, list):
        listed = []
    slugs = [main]
    for slug in listed:
        if slug in packs and slug not in slugs:
            slugs.append(slug)
    return [packs[slug] for slug in slugs]


def get_active_ncaab_teams(config: dict | None = None) -> list[NCAABTeamPack]:
    """Every chosen college basketball pack, main team first"""
    return _active_packs(config, NCAAB_TEAMS, 'ncaab_team', 'ncaab_teams',
                         DEFAULT_NCAAB_TEAM_SLUG)


def get_active_nfl_teams(config: dict | None = None) -> list[NFLTeamPack]:
    """Every chosen NFL pack, main team first"""
    return _active_packs(config, NFL_TEAMS, 'nfl_team', 'nfl_teams',
                         DEFAULT_NFL_TEAM_SLUG)


def get_active_ncaab_team(config: dict | None = None) -> NCAABTeamPack:
    """Resolve the main college basketball pack from config"""
    return get_active_ncaab_teams(config)[0]


def get_active_nfl_team(config: dict | None = None) -> NFLTeamPack:
    """Resolve the main NFL pack from config (or the user config file)"""
    return get_active_nfl_teams(config)[0]


def get_active_team(config: dict | None = None) -> TeamPack:
    """Resolve the active team pack from config (or the user config file)"""
    if config is None:
        config = load_user_config()
    slug = config.get('team', DEFAULT_TEAM_SLUG)
    return TEAMS.get(slug, TEAMS[DEFAULT_TEAM_SLUG])


def apply_team_defaults(defaults: dict, user_config: dict) -> dict:
    """Return a copy of defaults adjusted for the active team.

    Chicago-specific content defaults to off for non-Cubs teams, but an
    explicit user setting always wins. The default custom message is
    likewise re-worded for the active team.
    """
    adjusted = dict(defaults)
    slug = user_config.get('team', DEFAULT_TEAM_SLUG)
    if slug != DEFAULT_TEAM_SLUG:
        for key in NON_DEFAULT_OFF_KEYS:
            if key not in user_config:
                adjusted[key] = False
        if 'custom_message' not in user_config and slug in DEFAULT_CUSTOM_MESSAGES:
            adjusted['custom_message'] = DEFAULT_CUSTOM_MESSAGES[slug]
    return adjusted


def contrast_background(pack: TeamPack) -> RGBColor:
    """Card background for pack-branded screens: the primary color,
    except red-dominant primaries (Cardinals) fall back to the secondary
    so red logos and red text don't sink into a same-red background."""
    r, g, b = pack.primary_color
    if r > max(g, b) + 60:
        return pack.secondary_color
    return pack.primary_color


def data_path_candidates(basename: str) -> list[str]:
    """Lookup locations for team data files, repo dir first then Pi home"""
    return [f'./{basename}', f'/home/pi/{basename}']
