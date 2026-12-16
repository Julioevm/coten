"""Handle the loading and initialization of game sessions."""
from __future__ import annotations

import copy
import lzma
import os
import pickle
import sys
import time
import traceback
from typing import Optional

import tcod
from tcod import libtcodpy

import color
import ui_theme
import visual_effects
from engine import Engine
import actor_factories
from event_handlers.base_event_handler import BaseEventHandler
from event_handlers.main_game_event_handler import MainGameEventHandler
from event_handlers.pop_up_message_event_handler import PopupMessage
import item_factories
from game_world import GameWorld
from global_vars import VERSION

import global_vars
from turn_manager import TurnManager


# Load the background image and remove the alpha channel.
# This tries to open the file bundled in the executable or the current directory
try:
    background_image = tcod.image.load(
        os.path.join(os.path.dirname(__file__), "assets/menu_background.png"),
    )[:, :, :3]

except NameError:
    background_image = tcod.image.load(
        os.path.join(os.path.dirname(sys.argv[0]), "assets/menu_background.png")
    )[:, :, :3]


def new_game() -> Engine:
    """Return a brand new game session as an Engine instance."""
    visual_effects.reset()
    map_width = 80
    map_height = 43

    player = copy.deepcopy(actor_factories.player)

    engine = Engine(player=player, debug_mode=global_vars.DEBUG_MODE)

    engine.game_world = GameWorld(
        engine=engine,
        map_width=map_width,
        map_height=map_height,
    )

    engine.turn_manager = TurnManager()
    engine.turn_manager.add_actor(player)

    if global_vars.DEBUG_MODE:
        engine.game_world.load_prefab_map("debug_room")
        engine.message_log.add_message(
            "DEBUG MODE ENABLED",
            color.yellow,
        )
    else:
        engine.game_world.generate_floor()

    engine.update_fov()

    engine.message_log.add_message(
        "As you step into the darkness, a malevolent laughter echoes from the castle!",
        color.welcome_text,
    )

    engine.message_log.add_message(
        "Press F1 for help",
        color.white,
    )

    dagger = copy.deepcopy(item_factories.dagger)
    dagger.parent = player.inventory

    player.inventory.items.append(dagger)
    player.equipment.toggle_equip(dagger, add_message=False)

    return engine


def load_game(filename: str) -> Engine:
    """Load an Engine instance from a file."""
    with open(filename, "rb") as f:
        engine = pickle.loads(lzma.decompress(f.read()))
    assert isinstance(engine, Engine)
    visual_effects.reset()
    return engine


class MainMenu(BaseEventHandler):
    """Handle the main menu rendering and input."""

    def on_render(self, console: tcod.console.Console) -> None:
        """Render the animated main menu over the pixel-art background."""
        now = time.monotonic()
        console.draw_semigraphics(background_image, 0, 0)

        # Drifting embers and pulsing candles over the artwork.
        ui_theme.draw_ambient_motes(
            console,
            now,
            console.width,
            console.height,
            count=34,
            palette=(color.ui_crimson, color.ui_gold, color.ui_border_bright),
            drift_speed=0.65,
        )

        title = "Castle of the Eternal Night"
        title_y = console.height // 2 - 10
        ui_theme.print_gradient_text(
            console,
            console.width // 2,
            title_y,
            title,
            (214, 34, 48),
            (255, 222, 132),
            alignment=libtcodpy.CENTER,
            time_now=now,
            wave_speed=2.4,
            wave_amount=0.18,
        )
        ui_theme.print_shadowed(
            console,
            console.width // 2,
            title_y + 2,
            "A GOTHIC ASCII ROGUELIKE",
            fg=color.ui_muted,
            alignment=libtcodpy.CENTER,
        )
        ui_theme.draw_rule(
            console,
            title_y + 4,
            x=console.width // 2 - 20,
            width=40,
            fg=color.ui_border_bright,
            bg=(7, 5, 14),
            bg_blend=libtcodpy.BKGND_ALPHA(150),
        )

        menu_width = 40
        menu_height = 7
        menu_x = console.width // 2 - menu_width // 2
        menu_y = console.height // 2 - 1
        ui_theme.draw_panel(
            console,
            menu_x,
            menu_y,
            menu_width,
            menu_height,
            border_color=color.ui_border_bright,
            bg=(8, 6, 16),
            bg_alpha=165,
            shadow=True,
        )

        options = [
            ("N", "Play a new game"),
            ("C", "Continue last game"),
            ("Q", "Quit"),
        ]
        for i, (key, label) in enumerate(options):
            key_color = ui_theme.wave_color(
                color.ui_accent, color.ui_accent_bright, now, speed=3.0, phase=i * 1.2
            )
            ui_theme.print_key_hint(
                console,
                console.width // 2,
                menu_y + 2 + i,
                key,
                label,
                alignment=libtcodpy.CENTER,
                key_color=key_color,
                text_color=color.ui_text,
                bracket_color=color.ui_border_bright,
            )

        ui_theme.print_shadowed(
            console,
            console.width // 2,
            console.height - 2,
            "By Julio Valls",
            fg=ui_theme.wave_color(
                color.ui_crimson_bright, color.ui_accent_bright, now, speed=1.2
            ),
            alignment=libtcodpy.CENTER,
        )
        # Version text
        console.print(
            console.width - 2,
            console.height - 2,
            VERSION,
            fg=color.ui_muted,
            bg=color.ui_bg,
            alignment=libtcodpy.RIGHT,
            bg_blend=libtcodpy.BKGND_ALPHA(150),
        )

    def ev_keydown(self, event: tcod.event.KeyDown) -> Optional[BaseEventHandler]:
        if event.sym in (tcod.event.KeySym.q, tcod.event.KeySym.ESCAPE):
            raise SystemExit()
        elif event.sym == tcod.event.KeySym.c:
            try:
                return MainGameEventHandler(load_game("savegame.sav"))
            except FileNotFoundError:
                return PopupMessage(self, "No saved game to load.")
            except Exception as exc:
                traceback.print_exc()  # Print to stderr.
                return PopupMessage(self, f"Failed to load save:\n{exc}")
        elif event.sym == tcod.event.KeySym.n:
            return MainGameEventHandler(new_game())

        return None
