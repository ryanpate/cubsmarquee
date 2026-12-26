"""Main application file for Cubs LED Scoreboard"""

from __future__ import annotations

import json
import logging
import signal
import time
import sys
import pendulum
import traceback
from typing import Any, NoReturn

from scoreboard_manager import ScoreboardManager
from game_state_handler import GameStateHandler
from live_game_handler import LiveGameHandler
from off_season_handler import OffSeasonHandler
from allstar_display import AllStarDisplay
from scoreboard_config import GameConfig
from setup_display import SetupDisplay, needs_setup
from logger import setup_logging, get_logger
from config_validator import validate_config_on_startup


# Global flag for graceful shutdown
_shutdown_requested: bool = False

# Shortest time one pass of the NFL takeover branch may take. It exists
# purely to bound the retry rate when the takeover display returns early.
NFL_PREEMPT_MIN_SECONDS: int = 30

# Module logger
logger = get_logger("main")



def _signal_handler(signum: int, frame: Any) -> None:
    """Handle shutdown signals gracefully"""
    global _shutdown_requested
    signal_name = signal.Signals(signum).name
    logger.info(f"Received {signal_name} - initiating graceful shutdown...")
    _shutdown_requested = True


def is_shutdown_requested() -> bool:
    """Check if shutdown has been requested"""
    return _shutdown_requested


class CubsScoreboard:
    """Main Cubs Scoreboard Application"""

    def __init__(self) -> None:
        """Initialize the scoreboard application"""
        logger.info("Initializing Cubs LED Scoreboard...")

        try:
            self.manager: ScoreboardManager = ScoreboardManager()
            logger.info("Scoreboard manager initialized")

            self.state_handler: GameStateHandler = GameStateHandler(self.manager)
            logger.info("State handler initialized")

            self.live_handler: LiveGameHandler = LiveGameHandler(self.manager)
            logger.info("Live handler initialized")

            self.off_season_handler: OffSeasonHandler = OffSeasonHandler(self.manager)
            logger.info("Off-season handler initialized")

            self.allstar_display: AllStarDisplay = AllStarDisplay(self.manager)
            logger.info("All-Star display initialized")

            # Give live handler access to off-season content for post-game cycling
            self.live_handler.off_season_handler = self.off_season_handler
            # ...and the next-game screen a way to yield to a live NFL game
            self.state_handler.off_season_handler = self.off_season_handler

            self.current_game_index: int = 0

            # Split-squad game tracking
            self.split_squad_active: bool = False
            self.split_squad_games: list[int] = []  # Indices of simultaneous games
            self.split_squad_display_index: int = 0  # Which split-squad game we're showing
            self.split_squad_last_switch: float = 0.0  # Timestamp of last game switch

            logger.info("All components initialized successfully")

        except Exception as e:
            logger.error(f"ERROR during initialization: {e}")
            logger.debug(traceback.format_exc())
            raise

    def run(self) -> NoReturn:
        """Main application loop"""
        logger.info("Starting Cubs LED Scoreboard main loop...")

        # Clear display at startup
        try:
            self.manager.clear_canvas()
            self.manager.swap_canvas()
            logger.info("Display cleared and ready")
        except Exception as e:
            logger.warning(f"Could not clear display at startup: {e}")

        # Show setup display if unit is unconfigured (first boot, missing config, or no WiFi)
        if needs_setup():
            logger.info("Unit unconfigured - showing setup display")
            try:
                SetupDisplay(self.manager).run_until_configured()
            except Exception as e:
                logger.error(f"SetupDisplay failed: {e}")
            if is_shutdown_requested():
                return

        # Wait a moment for system to stabilize
        time.sleep(2)

        try:
            while not is_shutdown_requested():
                try:
                    # Check for shutdown between operations
                    if is_shutdown_requested():
                        break

                    # Check user-forced off-season modes first. 'no_games' means
                    # the user wants pure off-season cycling regardless of schedule.
                    # Otherwise fall back to the auto season detection.
                    display_mode = self._get_display_mode()
                    if display_mode == 'no_games':
                        logger.info(
                            "display_mode=no_games - forcing pure off-season display")
                        self.manager.set_status('Off-season content')
                        self.off_season_handler.display_off_season_content()
                        if is_shutdown_requested():
                            break
                        # display_off_season_content loops internally; if it returns
                        # we just fall through and will re-enter on the next iteration.
                        continue

                    # Football-first mode: a live NFL game takes the screen
                    # the way a live MLB game normally would.
                    if self._nfl_preempts():
                        logger.info(
                            "NFL game live and nfl_preempt_mlb set - "
                            "NFL takes over the display")
                        self.manager.set_status('NFL game')
                        started = time.time()
                        self.off_season_handler.show_live_nfl()
                        if is_shutdown_requested():
                            break
                        # display_bears_info has early returns that draw
                        # nothing - a failed schedule fetch is one - so this
                        # branch cannot assume the call blocks for the game.
                        # Without a floor, a dead schedule endpoint plus a
                        # scoreboard still reporting 'in' spins the loop at
                        # network speed with a frozen panel.
                        self._sleep_interruptibly(
                            NFL_PREEMPT_MIN_SECONDS - (time.time() - started))
                        continue

                    if self.is_off_season():
                        logger.info(
                            "Off-season detected - entering off-season display mode")
                        self.manager.set_status('Off-season content')
                        self.off_season_handler.display_off_season_content()
                        if is_shutdown_requested():
                            break
                        # It returns either because the season started or
                        # because an NFL takeover is pending; re-evaluate
                        # the guards above rather than assuming the former.
                        continue

                    self.process_game_cycle()

                except KeyboardInterrupt:
                    raise  # Re-raise to exit cleanly

                except Exception as e:
                    logger.error(f"Error in main loop iteration: {e}")
                    logger.debug(traceback.format_exc())
                    self.handle_error()

            # Graceful shutdown path
            logger.info("Shutdown requested - exiting main loop...")

        except KeyboardInterrupt:
            logger.info("Shutting down Cubs LED Scoreboard...")

        except Exception as e:
            logger.critical(f"Fatal error in main loop: {e}")
            logger.debug(traceback.format_exc())
            self.handle_error()

    def is_off_season(self) -> bool:
        """
        Determine if it's currently the off-season.
        Returns True if no games are found in the next 14 days.
        """
        try:
            game_data: list[dict[str, Any]] = self.manager.get_schedule()

            if not game_data:
                logger.info("No games scheduled in the next 14 days - off-season mode")
                return True

            # Check if the game is far in the future (more than 30 days)
            # This handles the gap between end of regular season and playoffs
            if game_data:
                game_date_str: str = game_data[0]['game_date']
                game_date = pendulum.parse(game_date_str)
                days_until_game: int = (game_date - pendulum.now()).days

                if days_until_game > GameConfig.OFF_SEASON_DAYS_THRESHOLD:
                    logger.info(
                        f"Next game is {days_until_game} days away - off-season mode")
                    return True

            return False

        except Exception as e:
            logger.error(f"Error checking off-season status: {e}")
            logger.debug(traceback.format_exc())
            # Default to regular season if there's an error
            return False

    def _sleep_interruptibly(self, seconds: float) -> None:
        """Sleep up to `seconds`, in 1s slices so SIGTERM is still prompt."""
        deadline = time.time() + seconds
        while not is_shutdown_requested():
            remaining = deadline - time.time()
            if remaining <= 0:
                return
            time.sleep(min(1.0, remaining))

    def _get_display_mode(self) -> str:
        """Read display_mode from /home/pi/config.json, defaulting to 'auto'."""
        try:
            with open('/home/pi/config.json') as f:
                return json.load(f).get('display_mode', 'auto')
        except Exception:
            return 'auto'

    def _nfl_preempts(self, config_path: str = '/home/pi/config.json') -> bool:
        """True when the user wants football first and an NFL game is live.

        Off by default, so existing boards keep MLB priority. Any failure
        returns False, which leaves normal MLB routing in charge.
        """
        try:
            with open(config_path, 'r') as f:
                if not json.load(f).get('nfl_preempt_mlb', False):
                    return False
        except Exception:
            return False

        try:
            return self.off_season_handler.live_nfl_display() is not None
        except Exception as e:
            logger.error(f"NFL preempt check failed: {e}")
            return False

    def process_game_cycle(self) -> None:
        """Process one complete game cycle"""
        try:
            # All-Star Game takes over the display while it's live (it is
            # not in the Cubs schedule, so normal routing never sees it).
            # Re-entered each main-loop iteration until Final.
            if self.allstar_display.asg_is_live():
                logger.info("All-Star Game live - taking over display")
                self.manager.set_status('All-Star Game')
                if self.allstar_display.display_live_game(120):
                    self.allstar_display.display_final(60)
                return

            # The Home Run Derby likewise holds the display while it's
            # underway, re-entered until a champion is crowned.
            if self.allstar_display.derby_is_live():
                logger.info("Home Run Derby live - taking over display")
                self.manager.set_status('Home Run Derby')
                if self.allstar_display.display_live_derby(120):
                    self.allstar_display.display_derby_final(60)
                return

            # No MLB game on right now but an NFL game is live: show the
            # football game until it ends or an MLB game reaches pre-game.
            # Checked here rather than in run() because the postponed,
            # cancelled and game-over branches re-enter this method directly.
            if self.off_season_handler.nfl_fills_idle_screen():
                logger.info("NFL game live and no MLB game on - showing NFL game")
                self.manager.set_status('NFL game')
                started = time.time()
                self.off_season_handler.show_live_nfl(
                    yield_to=self.off_season_handler.mlb_game_active)
                # Same floor as the nfl_preempt_mlb branch in run(): the
                # call can return at once without drawing anything
                self._sleep_interruptibly(
                    NFL_PREEMPT_MIN_SECONDS - (time.time() - started))
                return

            # Likewise a live college basketball game: the NCAA tournament
            # overlaps spring training and the first weeks of the season.
            if self.off_season_handler.ncaab_fills_idle_screen():
                logger.info("College basketball game live and no MLB game "
                            "on - showing basketball game")
                self.manager.set_status('College basketball game')
                started = time.time()
                self.off_season_handler.show_live_ncaab(
                    yield_to=self.off_season_handler.mlb_game_active)
                self._sleep_interruptibly(
                    NFL_PREEMPT_MIN_SECONDS - (time.time() - started))
                return

            # And a live hockey game: the NHL season opens in October and
            # its playoffs run from April into June.
            if self.off_season_handler.nhl_fills_idle_screen():
                logger.info("Hockey game live and no MLB game on - "
                            "showing hockey game")
                self.manager.set_status('Hockey game')
                started = time.time()
                self.off_season_handler.show_live_nhl(
                    yield_to=self.off_season_handler.mlb_game_active)
                self._sleep_interruptibly(
                    NFL_PREEMPT_MIN_SECONDS - (time.time() - started))
                return

            # Get current schedule
            game_data: list[dict[str, Any]] = self.manager.get_schedule()

            if not game_data:
                logger.info("No games found in schedule - entering off-season mode")
                # Enter off-season display
                self.off_season_handler.display_off_season_content()
                return

            # Check for split-squad games (spring training simultaneous games)
            is_split_squad, split_indices = self.detect_split_squad_games(game_data)

            if is_split_squad:
                # Update split-squad state
                if not self.split_squad_active or self.split_squad_games != split_indices:
                    # New split-squad situation detected
                    self.split_squad_active = True
                    self.split_squad_games = split_indices
                    self.split_squad_display_index = 0
                    self.split_squad_last_switch = time.time()
                    logger.info(
                        f"Split-squad mode activated: {len(split_indices)} games"
                    )

                # Get current game to display based on rotation
                self.current_game_index = self.get_split_squad_game_index(game_data)
            else:
                # No split-squad - use normal doubleheader logic
                if self.split_squad_active:
                    logger.info("Split-squad mode deactivated")
                    self.split_squad_active = False
                    self.split_squad_games = []

                self.current_game_index = self.determine_game_index(game_data)

            # Set split-squad indicator and switch time on manager for handlers
            self.manager.split_squad_indicator = self.get_split_squad_indicator()
            self.manager.split_squad_switch_time = (
                self.split_squad_last_switch + GameConfig.SPLIT_SQUAD_ROTATION_INTERVAL
            )

            # Load images for current game
            self.manager.load_game_images(game_data, self.current_game_index)

            # Get game info
            gameid: int = game_data[self.current_game_index]['game_id']
            status: str = game_data[self.current_game_index]['status']

            logger.info(f"Game Status: {status}")

            # Route to appropriate handler based on status
            self.route_by_status(game_data, gameid, status)

        except Exception as e:
            logger.error(f"Error in game cycle: {e}")
            logger.debug(traceback.format_exc())
            self.handle_error()

    def determine_game_index(self, game_data: list[dict[str, Any]]) -> int:
        """Determine which game to display (handles doubleheaders)"""
        if len(game_data) > 1:
            # Doubleheader - check if first game is over
            if game_data[0]['status'] in ['Final', 'Game Over']:
                return 1
        return 0

    def detect_split_squad_games(
        self, game_data: list[dict[str, Any]]
    ) -> tuple[bool, list[int]]:
        """
        Detect if there are simultaneous split-squad games (spring training).

        Returns:
            Tuple of (is_split_squad, list of game indices that are simultaneous)
        """
        if len(game_data) < 2:
            return False, []

        # Get games that are currently active (not finished, not far in future)
        now = pendulum.now('America/Chicago')
        simultaneous_indices: list[int] = []

        for i, game in enumerate(game_data):
            status = game.get('status', '')

            # Include games that are in progress, warming up, or scheduled to start soon
            if status in ['In Progress', 'Warmup', 'Pre-Game']:
                simultaneous_indices.append(i)
            elif status == 'Scheduled':
                # Check if game starts within 2 hours (could overlap with another game)
                game_time_str = game.get('game_datetime', '')
                if game_time_str:
                    try:
                        game_time = pendulum.parse(game_time_str)
                        hours_until = (game_time - now).total_hours()
                        if -0.5 <= hours_until <= 2:
                            simultaneous_indices.append(i)
                    except Exception:
                        pass
            elif status.startswith('Delayed'):
                simultaneous_indices.append(i)

        # Split-squad if we have 2+ simultaneous games
        if len(simultaneous_indices) >= 2:
            logger.info(
                f"Split-squad detected: {len(simultaneous_indices)} simultaneous games"
            )
            return True, simultaneous_indices

        return False, []

    def get_split_squad_game_index(self, game_data: list[dict[str, Any]]) -> int:
        """
        Get the current game index for split-squad rotation.
        Handles timing-based alternation between simultaneous games.
        """
        current_time = time.time()

        # Check if it's time to switch games
        time_since_switch = current_time - self.split_squad_last_switch
        if time_since_switch >= GameConfig.SPLIT_SQUAD_ROTATION_INTERVAL:
            # Move to next game in rotation
            self.split_squad_display_index = (
                (self.split_squad_display_index + 1) % len(self.split_squad_games)
            )
            self.split_squad_last_switch = current_time
            logger.info(
                f"Split-squad: Switching to game {self.split_squad_display_index + 1} "
                f"of {len(self.split_squad_games)}"
            )

        return self.split_squad_games[self.split_squad_display_index]

    def get_split_squad_indicator(self) -> str:
        """Get indicator text showing which split-squad game is displayed"""
        if not self.split_squad_active or len(self.split_squad_games) < 2:
            return ""
        return f"{self.split_squad_display_index + 1}/{len(self.split_squad_games)}"

    def should_switch_split_squad_game(self) -> bool:
        """
        Check if it's time to switch to the next split-squad game.
        Called by handlers to know when to exit their display loop.
        """
        if not self.split_squad_active:
            return False

        current_time = time.time()
        time_since_switch = current_time - self.split_squad_last_switch
        return time_since_switch >= GameConfig.SPLIT_SQUAD_ROTATION_INTERVAL

    def route_by_status(
        self, game_data: list[dict[str, Any]], gameid: int, status: str
    ) -> None:
        """Route to appropriate display based on game status"""
        self.manager.set_status(
            status, game_data[self.current_game_index].get('game_date', ''))
        # Hybrid off-season mode: for pre-game / delay states, show a single
        # brief pass of the pre-game display then rotate through off-season
        # content (weather, flights, facts). Live games (including replay
        # challenges/reviews) go to the normal live display, and finished
        # games go to the game-over screen, which alternates the result with
        # off-season content on its own.
        display_mode = self._get_display_mode()
        if (display_mode == 'offseason'
                and status not in ('In Progress', 'Warmup', 'Pre-Game',
                                   'Postponed', 'Final', 'Game Over')
                and not status.startswith('Delayed')
                and not status.startswith('Completed Early')
                and 'challenge' not in status.lower()
                and 'review' not in status.lower()):
            logger.info(f"display_mode=offseason, status={status} - hybrid cycling")
            self.state_handler.display_no_game(
                game_data, self.current_game_index, cycle_content=True)
            if not is_shutdown_requested():
                # Abort the rotation between segments if the All-Star
                # Game, Home Run Derby, an NFL game or a college
                # basketball game goes live, or this
                # game reaches pre-game, so that display kicks in promptly
                # instead of after the full ~30 minute rotation. A failed
                # MLB check keeps rotating so an outage can't cut every
                # rotation short.
                self.off_season_handler._display_rotation_cycle(
                    between_callback=lambda: (
                        self.allstar_display.asg_is_live()
                        or self.allstar_display.derby_is_live()
                        or self.off_season_handler.nfl_fills_idle_screen()
                        or self.off_season_handler.ncaab_fills_idle_screen()
                        or self.off_season_handler.nhl_fills_idle_screen()
                        or self.off_season_handler.mlb_game_active(
                            on_error=False)))
            return

        # Get lineup only for statuses whose displays actually scroll it
        # (In Progress / Postponed fetched it before but never used it)
        lineup: str | None = None
        if status in ['Warmup', 'Pre-Game'] or status.startswith('Delayed'):
            lineup = self.manager.get_lineup(gameid)

        # Route based on status
        if status == 'Scheduled':
            self.state_handler.display_no_game(
                game_data, self.current_game_index)
            # For spring training, cycle through off-season content between game displays
            game_type = game_data[self.current_game_index].get('game_type', 'R')
            if game_type in ('S', 'E'):
                logger.info("Spring training scheduled game - cycling through off-season content")
                self.off_season_handler._display_rotation_cycle()

        elif status in ['Warmup', 'Pre-Game']:
            self.state_handler.display_warmup(
                game_data, self.current_game_index, lineup, gameid
            )
            # After warmup, transition to game
            self.process_game_cycle()

        elif status.startswith('Delayed'):
            self.state_handler.display_delayed(
                game_data, self.current_game_index, lineup, gameid
            )
            # After delay, transition to game
            self.process_game_cycle()

        elif status.startswith('Postpon'):
            self.state_handler.display_postponed(
                game_data, self.current_game_index, lineup, gameid
            )
            # After postponement, check for rescheduling
            self.process_game_cycle()

        elif (status == 'In Progress'
              or 'challenge' in status.lower()
              or 'review' in status.lower()):
            # Replay challenges / umpire reviews are mid-game states
            self.live_handler.display_game_on(
                game_data, self.current_game_index, gameid
            )
            # After game ends, cycle continues
            self.process_game_cycle()

        elif status in ['Final', 'Game Over'] or status.startswith('Completed Early'):
            self.live_handler.display_game_over(
                game_data, self.current_game_index, gameid
            )
            # After game over display, start new cycle
            self.process_game_cycle()

        elif status.startswith('Suspend'):
            self.state_handler.display_suspended(
                game_data, self.current_game_index, lineup, gameid
            )
            # After suspension display, check for resumption
            self.process_game_cycle()

        elif status.startswith('Cancel'):
            self.state_handler.display_cancelled(
                game_data, self.current_game_index, lineup, gameid
            )
            # After cancellation display, start new cycle
            self.process_game_cycle()

        else:
            logger.warning(f"Unknown game status: {status}")
            time.sleep(GameConfig.ERROR_RETRY_DELAY)

    def handle_error(self) -> None:
        """Handle errors gracefully"""
        logger.info("Attempting to recover from error...")
        time.sleep(GameConfig.ERROR_RETRY_DELAY)

        # Clear canvas and restart
        try:
            self.manager.clear_canvas()
            self.manager.swap_canvas()
            time.sleep(1)
        except Exception as e:
            logger.warning(f"Could not clear canvas during error recovery: {e}")

        # Don't call run() here - just let the main loop continue


def main() -> None:
    """Main entry point"""
    # Initialize logging first
    setup_logging()

    logger.info("=" * 60)
    logger.info("Cubs LED Scoreboard Starting...")
    logger.info("=" * 60)

    # Validate configuration on startup
    logger.info("Validating configuration...")
    config_valid = validate_config_on_startup()
    if config_valid:
        logger.info("Configuration validation passed")
    else:
        logger.warning("Configuration has issues - some features may be disabled")

    # Register signal handlers for graceful shutdown
    signal.signal(signal.SIGTERM, _signal_handler)
    signal.signal(signal.SIGINT, _signal_handler)
    logger.info("Signal handlers registered (SIGTERM, SIGINT)")

    scoreboard: CubsScoreboard | None = None

    try:
        scoreboard = CubsScoreboard()
        scoreboard.run()
    except KeyboardInterrupt:
        logger.info("Keyboard interrupt received")
    except Exception as e:
        logger.critical(f"FATAL ERROR: {e}")
        logger.debug(traceback.format_exc())
        logger.info("Scoreboard will retry in 30 seconds...")
        time.sleep(30)
        # System service will restart the application
    finally:
        # Ensure display is cleared on exit
        if scoreboard is not None:
            try:
                logger.info("Clearing display before exit...")
                scoreboard.manager.clear_canvas()
                scoreboard.manager.swap_canvas()
                logger.info("Display cleared. Goodbye!")
            except Exception as e:
                logger.warning(f"Could not clear display on exit: {e}")
        sys.exit(0)


if __name__ == "__main__":
    main()
