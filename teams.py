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
