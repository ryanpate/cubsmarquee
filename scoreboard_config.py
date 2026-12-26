"""Configuration and constants for the Cubs LED Scoreboard"""

from __future__ import annotations
import json
import os
from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from scoreboard_manager import ScoreboardManager

# Type aliases for clarity
RGBColor = tuple[int, int, int]
Position = tuple[int, int]


class DisplayConfig:
    """LED Matrix display configuration"""
    MATRIX_ROWS: int = 48
    MATRIX_COLS: int = 96
    CHAIN_LENGTH: int = 1
    PARALLEL: int = 1
    HARDWARE_MAPPING: str = 'regular'
    BRIGHTNESS_DEFAULT: int = 100
    BRIGHTNESS_MIN: int = 10
    BRIGHTNESS_MAX: int = 100

    # Waveshare V2 panels pick a row by clocking a single bit through an
    # SM5368 shift register (A=clock, B=enable, C=data) instead of putting a
    # binary row number on A/B/C, and they wire the LEDs BGR. Applied only
    # when config.json says panel_version=v2; V1 builds keep the defaults.
    # Requires the Waveshare rgbmatrix build (install_panel_v2.sh) -- the
    # upstream library rejects a row_address_type above 4.
    PANEL_V2_ROW_ADDRESS_TYPE: int = 5
    PANEL_V2_RGB_SEQUENCE: str = 'BGR'
    PANEL_V2_GPIO_SLOWDOWN: int = 4


class TeamConfig:
    """Team-specific configuration"""
    # MLB League IDs
    NL_LEAGUE_ID: int = 104
    AL_LEAGUE_ID: int = 103


class Colors:
    """RGB color definitions"""
    WHITE: RGBColor = (255, 255, 255)
    BLACK: RGBColor = (0, 0, 0)
    YELLOW: RGBColor = (255, 223, 0)
    BRIGHT_YELLOW: RGBColor = (255, 233, 0)
    RED: RGBColor = (255, 0, 0)
    BLUE: RGBColor = (0, 0, 255)
    CUBS_BLUE: RGBColor = (0, 51, 102)
    GREEN: RGBColor = (70, 128, 83)
    DELAY_YELLOW: RGBColor = (255, 210, 0)
    POSTPONE_RED: RGBColor = (255, 100, 100)

    # Bears colors
    BEARS_NAVY: RGBColor = (11, 22, 42)
    BEARS_ORANGE: RGBColor = (200, 56, 3)

    # PGA colors
    PGA_BLUE: RGBColor = (0, 51, 153)
    PGA_NAVY: RGBColor = (13, 30, 63)
    PGA_GOLD: RGBColor = (255, 215, 0)
    PGA_GREEN: RGBColor = (34, 139, 34)

    # Flight tracking colors (sky theme)
    FLIGHT_BLUE: RGBColor = (30, 100, 180)
    FLIGHT_DARK_BLUE: RGBColor = (15, 40, 80)
    FLIGHT_ALTITUDE_HIGH: RGBColor = (255, 215, 0)  # Gold for high altitude (>30k ft)
    FLIGHT_ALTITUDE_MED: RGBColor = (255, 140, 0)   # Orange for medium (15k-30k ft)
    FLIGHT_ALTITUDE_LOW: RGBColor = (50, 205, 50)   # Green for low (<15k ft)
    FLIGHT_CYAN: RGBColor = (120, 220, 255)  # FlightWall-style value text
    FLIGHT_DIM: RGBColor = (90, 90, 90)      # FlightWall-style dim counter


class Positions:
    """Display positions for various elements"""
    # Base positions for diamond display
    SECOND_BASE: Position = (46, 8)
    FIRST_BASE: Position = (53, 15)  # second_base + (7, 7)
    THIRD_BASE: Position = (39, 15)  # second_base - (7, 7)
    BASE_OFFSET: int = 7  # Offset between bases

    # Image positions during live game
    CUBS_IMAGE: Position = (1, 0)
    OPP_IMAGE: Position = (1, 17)
    BATTING_HOME: Position = (30, 6)
    BATTING_AWAY: Position = (30, 22)

    # Game over positions
    CUBS_IMAGE_GAMEOVER: Position = (1, 1)
    OPP_IMAGE_GAMEOVER: Position = (68, 1)

    # Score box boundaries
    SCORE_BOX_LEFT: int = 17
    SCORE_BOX_RIGHT: int = 32
    SCORE_BOX_TOP: int = 1
    SCORE_BOX_BOTTOM: int = 32
    SCORE_DIVIDER_Y: int = 16

    # Right panel (game info area)
    RIGHT_PANEL_START: int = 32
    RIGHT_PANEL_END: int = 96
    BASE_LINE_Y: int = 23
    VERTICAL_DIVIDER_X: int = 70

    # Pitcher/batter info area
    PITCHER_AREA_TOP: int = 32
    PITCHER_AREA_BOTTOM: int = 40
    BATTER_AREA_TOP: int = 40
    BATTER_AREA_BOTTOM: int = 48

    # Batting indicator box dimensions
    BATTING_BOX_WIDTH: int = 4
    BATTING_BOX_HEIGHT: int = 2
    BATTING_HOME_BOX_Y: tuple[int, int] = (7, 9)
    BATTING_AWAY_BOX_Y: tuple[int, int] = (23, 25)
    BATTING_BOX_X: tuple[int, int] = (30, 34)

    # Sweater header stripe positions (Bears/PGA)
    HEADER_TOP_STRIPE: tuple[int, int] = (4, 7)
    HEADER_BOTTOM_STRIPE: tuple[int, int] = (22, 25)
    HEADER_TEXT_Y: int = 19


class Fonts:
    """Font file paths"""
    LARGE_BOLD: str = "./fonts/10x20.bdf"
    MEDIUM_BOLD: str = "./fonts/9x18B.bdf"
    STANDARD_BOLD: str = "./fonts/7x13B.bdf"
    LINEUP: str = "./fonts/7x14B.bdf"
    SMALL_BOLD: str = "./fonts/6x13B.bdf"
    SMALL: str = "./fonts/6x9.bdf"
    TINY_BOLD: str = "./fonts/5x8.bdf"
    TINY: str = "./fonts/5x7.bdf"
    MICRO: str = "./fonts/4x6.bdf"
    ULTRA_MICRO: str = "./fonts/tom-thumb.bdf"

    # Anti-aliased TTF text (flight screens). First hit wins; the bundled
    # repo font makes rendering identical on the Pi and dev machines.
    AA_TTF_CANDIDATES: tuple[str, ...] = (
        "./fonts/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    )
    AA_TEXT_SIZE: int = 9

    # Monospaced TTFs backing the fixed-advance AA rendering that
    # replaces the bitmap fonts in draw_text (see AA_MONO_FONTS)
    AA_MONO_BOLD_CANDIDATES: tuple[str, ...] = (
        "./fonts/DejaVuSansMono-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
    )
    AA_MONO_REGULAR_CANDIDATES: tuple[str, ...] = (
        "./fonts/DejaVuSansMono.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
    )

    # Character widths for text positioning calculations
    CHAR_WIDTH_LARGE: int = 10
    CHAR_WIDTH_MEDIUM: int = 9
    CHAR_WIDTH_STANDARD: int = 7
    CHAR_WIDTH_SMALL: int = 6
    CHAR_WIDTH_TINY: int = 5
    CHAR_WIDTH_MICRO: int = 4
    CHAR_WIDTH_ULTRA_MICRO: int = 4  # tom-thumb: 3px glyph + 1px advance


# User config file, written by the admin panel
CONFIG_FILE_PATH = '/home/pi/config.json'

# Live preview frame: written by the scoreboard, served by the admin panel.
# Prefer tmpfs (/dev/shm) so the frequent writes never touch the SD card.
PREVIEW_FILE_PATH = (
    '/dev/shm/scoreboard_preview.png' if os.path.isdir('/dev/shm')
    else '/var/tmp/scoreboard_preview.png'
)

_user_config_cache: dict = {}
_user_config_stamp: tuple[str, float] | None = None


def load_user_config() -> dict:
    """Load the user config JSON, re-parsing only when the file changes.

    Cheap enough to call every animation frame: a stat() per call instead
    of an open+parse, which matters for SD-card wear on a 24/7 display.
    """
    global _user_config_cache, _user_config_stamp

    try:
        mtime = os.path.getmtime(CONFIG_FILE_PATH)
    except OSError:
        return {}

    if _user_config_stamp != (CONFIG_FILE_PATH, mtime):
        try:
            with open(CONFIG_FILE_PATH, 'r') as f:
                _user_config_cache = json.load(f)
            _user_config_stamp = (CONFIG_FILE_PATH, mtime)
        except Exception as e:
            print(f"Error loading config {CONFIG_FILE_PATH}: {e}")
            # Keep serving the last good config

    return dict(_user_config_cache)


def get_scroll_delay(speed_setting: int) -> float:
    """Convert scroll speed setting (1-10) to actual delay in seconds.

    Args:
        speed_setting: Value from 1 (slowest) to 10 (fastest), default 5

    Returns:
        Delay in seconds between scroll updates
    """
    # Clamp value to valid range
    speed = max(1, min(10, speed_setting))
    # Map: 1 = 0.05s (50ms, slowest), 10 = 0.01s (10ms, fastest)
    # Linear interpolation for predictable behavior
    return 0.05 - (speed - 1) * 0.00444


def get_scroll_params(speed_setting: int) -> tuple[float, int]:
    """Get both scroll delay and pixel increment based on speed setting.

    Due to ~50-60ms frame drawing overhead, we must vary BOTH delay AND
    pixel increment to achieve noticeable speed differences.

    Args:
        speed_setting: Value from 1 (slowest) to 10 (fastest), default 5

    Returns:
        Tuple of (delay_seconds, pixels_per_frame)
    """
    speed = max(1, min(10, speed_setting))

    # Speed settings with both delay and pixel increment adjustments
    # to overcome ~55ms fixed frame drawing overhead
    #
    # Effective speed = pixels_per_frame / (delay + ~0.055 overhead)
    #
    # Speed 1-2: Very slow, smooth (1 pixel, long delay)
    # Speed 3-4: Slow (1 pixel, medium delay)
    # Speed 5-6: Medium (1-2 pixels, short delay)
    # Speed 7-8: Fast (2 pixels, minimal delay)
    # Speed 9-10: Very fast (3 pixels, minimal delay)

    if speed <= 2:
        # Very slow: 1 pixel, 100-80ms delay
        delay = 0.100 - (speed - 1) * 0.020
        pixels = 1
    elif speed <= 4:
        # Slow: 1 pixel, 60-40ms delay
        delay = 0.060 - (speed - 3) * 0.020
        pixels = 1
    elif speed <= 6:
        # Medium: 1-2 pixels, 30-20ms delay
        delay = 0.030 - (speed - 5) * 0.010
        pixels = 1 if speed == 5 else 2
    elif speed <= 8:
        # Fast: 2 pixels, 15-10ms delay
        delay = 0.015 - (speed - 7) * 0.005
        pixels = 2
    else:
        # Very fast: 3 pixels, 8-5ms delay
        delay = 0.008 - (speed - 9) * 0.003
        pixels = 3

    return (delay, pixels)


def create_team_gradient_background(color: RGBColor):
    """96x48 vertical gradient in `color` (rows 0-33) over a black scroll
    area (rows 34-47), for the off-season facts / pregame "next game"
    screens.

    Brightens toward the bottom by the same ratio the original Cubs-only
    gradient applied to just its blue channel (102 -> 118.5 over 34 rows),
    scaled here across all three channels so it works for any team color.
    """
    from PIL import Image

    img = Image.new("RGB", (96, 48))
    pixels = img.load()
    for y in range(34):
        t = (102 + y * 0.5) / 102
        row_color = tuple(min(255, int(c * t)) for c in color)
        for x in range(96):
            pixels[x, y] = row_color
    for y in range(34, 48):
        for x in range(96):
            pixels[x, y] = (0, 0, 0)
    return img


class GameConfig:
    """Game-related configuration"""
    MAX_DAYS_TO_CHECK: int = 14
    GAME_CHECK_DELAY: int = 5  # seconds between game status checks
    NO_GAME_STANDINGS_DISPLAY_TIME: int = 15  # seconds
    PLAYOFF_RACE_DISPLAY_TIME: int = 15  # seconds, shown right after standings
    SCROLL_SPEED: float = 0.002  # seconds between scroll updates (default)
    SCROLL_PIXELS: int = 1  # pixels to move per frame
    GAME_OVER_WAIT_TIME: int = 360  # seconds for doubleheader wait
    GAME_OVER_INTERLUDE_TIME: int = 45  # seconds of FINAL screen between rotation segments
    ERROR_RETRY_DELAY: int = 10  # seconds

    # Animation timing
    ANIMATION_FRAME_DELAY: float = 0.3  # seconds between animation frames
    MODE_SWITCH_DURATION: int = 15  # seconds between display mode switches

    # API update intervals (in seconds)
    WEATHER_UPDATE_INTERVAL: int = 300  # 5 min, matching the radar cadence
    NEWS_UPDATE_INTERVAL: int = 1800  # 30 minutes
    SCHEDULE_UPDATE_INTERVAL: int = 3600  # 1 hour
    # ESPN caches the NFL scoreboard for up to 10 s, so polling faster
    # than this gains little
    LIVE_SCORE_UPDATE_INTERVAL: int = 15
    SEASON_CHECK_INTERVAL: int = 86400  # 24 hours

    # Off-season rotation durations (in minutes)
    WEATHER_DISPLAY_DURATION: int = 2
    BEARS_DISPLAY_DURATION: int = 3
    # The upcoming-game card never changes, so on a day without a game it
    # gets a minute of the slot rather than all of it (seconds)
    NFL_NEXT_GAME_CARD_SECONDS: int = 60
    BEARS_NEWS_DURATION: int = 2
    NCAAB_DISPLAY_DURATION: int = 2
    NCAAB_RANKINGS_DURATION: int = 1
    NCAAB_STANDINGS_DURATION: int = 1
    NHL_DISPLAY_DURATION: int = 2
    NHL_STANDINGS_DURATION: int = 1
    NCAAB_NEWS_DURATION: int = 2
    NCAAB_FACTS_DURATION: int = 2
    PGA_DISPLAY_DURATION: int = 3
    PGA_FACTS_DURATION: int = 2
    CUBS_NEWS_DURATION: int = 2
    MESSAGE_DISPLAY_DURATION: int = 4
    NEWSMAX_DISPLAY_DURATION: int = 2
    STOCKS_DISPLAY_DURATION: int = 2
    CLOCK_DISPLAY_DURATION: int = 1
    CUBS_HISTORY_DURATION: int = 2
    SKY_DISPLAY_DURATION: int = 2
    ISS_DISPLAY_DURATION: int = 1
    CELEBRATION_DURATION: int = 2
    HOLIDAY_FACTS_DURATION: int = 2  # longest one holiday pass may run
    HOLIDAY_FACTS_PER_PASS: int = 1  # facts per pass; one follows every screen
    HOLIDAY_CARD_SECONDS: int = 8  # title card before the facts band
    SPRING_TRAINING_DISPLAY_DURATION: int = 2
    FLIGHT_DISPLAY_DURATION: int = 2
    BIBLE_DISPLAY_DURATION: int = 3
    BIBLE_FACTS_DURATION: int = 2

    # Flight tracking settings
    FLIGHT_UPDATE_INTERVAL: int = 30  # seconds between API updates
    FLIGHT_BOUNDING_BOX_SIZE: float = 0.125  # degrees lat/long around center point (~7-8 mile radius)
    # Empty ADSB_RECEIVER_URL means "use adsb.lol public API". Set to a local readsb/PiAware URL
    # (e.g. http://piaware.local/skyaware/data/aircraft.json) to use a local receiver instead.
    ADSB_RECEIVER_URL: str = ''
    ADSB_LOL_BASE_URL: str = 'https://api.adsb.lol'
    ROUTE_CACHE_DB_PATH: str = '/var/tmp/flight_routes.db'
    ROUTE_CACHE_TTL_HOURS: int = 24
    FLIGHT_MAX_RANGE_NM: int = 50  # nautical miles max range for local receiver
    FLIGHT_REFRESH_INTERVAL: int = 30  # seconds between data refreshes during display

    # Display thresholds
    OFF_SEASON_DAYS_THRESHOLD: int = 30  # Days until next game to trigger off-season

    # Split-squad game settings (spring training)
    SPLIT_SQUAD_ROTATION_INTERVAL: int = 45  # seconds to display each game before switching


class DisplayHandler(ABC):
    """Abstract base class for all display handlers"""

    def __init__(self, scoreboard_manager: ScoreboardManager) -> None:
        """Initialize with reference to main scoreboard manager"""
        self.manager = scoreboard_manager

    @abstractmethod
    def display(self, duration: int) -> None:
        """
        Main display method that all handlers must implement.

        Args:
            duration: Time in seconds to display content
        """
        pass

    def _draw_header_stripes(
        self,
        stripe_color: RGBColor,
        background_color: RGBColor,
        header_text: str
    ) -> None:
        """
        Draw a sweater-style header with horizontal stripes.

        Args:
            stripe_color: RGB color for the stripes
            background_color: RGB color for the background
            header_text: Text to display between stripes
        """
        # Fill background
        for y in range(DisplayConfig.MATRIX_ROWS):
            for x in range(DisplayConfig.MATRIX_COLS):
                self.manager.draw_pixel(x, y, *background_color)

        # Top stripe
        for y in range(Positions.HEADER_TOP_STRIPE[0], Positions.HEADER_TOP_STRIPE[1]):
            for x in range(DisplayConfig.MATRIX_COLS):
                self.manager.draw_pixel(x, y, *stripe_color)

        # Bottom stripe
        for y in range(Positions.HEADER_BOTTOM_STRIPE[0], Positions.HEADER_BOTTOM_STRIPE[1]):
            for x in range(DisplayConfig.MATRIX_COLS):
                self.manager.draw_pixel(x, y, *stripe_color)

        # Header text centered
        text_width = len(header_text) * Fonts.CHAR_WIDTH_SMALL
        x_pos = max(0, (DisplayConfig.MATRIX_COLS - text_width) // 2)
        self.manager.draw_text('small_bold', x_pos, Positions.HEADER_TEXT_Y,
                               Colors.WHITE, header_text)

    def _center_text_x(self, text: str, char_width: int) -> int:
        """
        Calculate x position to center text on display.

        Args:
            text: The text to center
            char_width: Width of each character in pixels

        Returns:
            X position for centered text
        """
        text_width = len(text) * char_width
        return max(0, (DisplayConfig.MATRIX_COLS - text_width) // 2)
