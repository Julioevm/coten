from __future__ import annotations

import os
import time

from typing import Optional

import tcod.event
from tcod import libtcodpy

import color
import ui_theme
from event_handlers.event_handler import EventHandler
from event_handlers.main_game_event_handler import MainGameEventHandler
import exceptions
from graveyard import create_graveyard_entry


SKULL_ART = (
    "      ▄▄▄▄▄▄▄▄▄▄      ",
    "    ▄█▀          ▀█▄    ",
    "   █▀   ▄▄    ▄▄   ▀█   ",
    "   █   ████  ████   █   ",
    "   █   ████  ████   █   ",
    "   █▄   ▀▀    ▀▀   ▄█   ",
    "    ▀█▄    ▄▄    ▄█▀    ",
    "      ▀█▄  ██  ▄█▀      ",
    "        ▀██████▀        ",
    "         ██  ██         ",
)

VICTORY_EMBLEM = (
    "        \\   |   /        ",
    "      .--\\  |  /--.      ",
    "     /   .--☼--.   \\     ",
    "    |---(  ☼☼☼  )---|    ",
    "     \\   '--☼--'   /     ",
    "      '--/  |  \\--'      ",
    "        /   |   \\        ",
)


class GameOverEventHandler(EventHandler):
    """Event handler for the game over screen."""

    def on_render(self, console: tcod.console.Console) -> None:
        now = time.monotonic()
        ui_theme.draw_vignette(
            console,
            edge_color=(56, 6, 12),
            center_color=(7, 3, 6),
            power=1.5,
        )
        ui_theme.draw_ambient_motes(
            console,
            now,
            console.width,
            console.height,
            count=26,
            palette=(color.ui_crimson, color.ui_crimson_bright, color.ui_muted),
            drift_speed=0.8,
        )

        # ASCII skull.
        art_y = 5
        for i, line in enumerate(SKULL_ART):
            fg = ui_theme.wave_color(
                (150, 34, 46),
                (238, 92, 102),
                now,
                speed=1.8,
                phase=i * 0.35,
            )
            console.print(
                console.width // 2,
                art_y + i,
                line,
                fg=fg,
                alignment=libtcodpy.CENTER,
            )

        title_y = 17
        ui_theme.print_gradient_text(
            console,
            console.width // 2,
            title_y,
            "YOU DIED",
            (212, 30, 44),
            (255, 126, 136),
            alignment=libtcodpy.CENTER,
            time_now=now,
            wave_speed=2.8,
            wave_amount=0.18,
        )
        ui_theme.draw_rule(
            console,
            title_y + 2,
            x=console.width // 2 - 25,
            width=50,
            title="Requiescat in pace",
            fg=color.ui_border,
            title_fg=color.ui_crimson_bright,
        )

        # Stats panel.
        panel_width = 48
        panel_height = 7
        panel_x = console.width // 2 - panel_width // 2
        panel_y = title_y + 4
        ui_theme.draw_panel(
            console,
            panel_x,
            panel_y,
            panel_width,
            panel_height,
            title="Fallen Hero",
            border_color=color.ui_border,
            title_color=color.ui_crimson_bright,
            bg=(12, 5, 10),
        )
        stats = [
            ("Turns survived", str(self.engine.current_turn)),
            ("Level reached", str(self.engine.player.level.current_level)),
            ("Total experience", str(self.engine.player.level.total_xp)),
            ("Floor reached", str(self.engine.game_world.current_floor)),
        ]
        for i, (label, value) in enumerate(stats):
            row_y = panel_y + 1 + i
            console.print(panel_x + 3, row_y, label, fg=color.ui_muted)
            console.print(
                panel_x + panel_width - 3,
                row_y,
                value,
                fg=color.ui_text,
                alignment=libtcodpy.RIGHT,
            )

        prompt_y = panel_y + panel_height + 2
        ui_theme.print_key_hint(
            console,
            console.width // 2,
            prompt_y,
            "Enter",
            "restart",
            alignment=libtcodpy.CENTER,
            key_color=color.ui_accent_bright,
            text_color=color.ui_text,
            bracket_color=color.ui_border_bright,
        )
        ui_theme.print_key_hint(
            console,
            console.width // 2,
            prompt_y + 1,
            "Esc",
            "exit",
            alignment=libtcodpy.CENTER,
            key_color=color.ui_crimson_bright,
            text_color=color.ui_muted,
            bracket_color=color.ui_border,
        )

    def on_quit(self) -> None:
        """Handle exiting out of a finished game."""
        create_graveyard_entry(self.engine.player, self.engine)
        if os.path.exists("savegame.sav"):
            os.remove("savegame.sav")  # Deletes the active save file.
        raise exceptions.QuitWithoutSaving()  # Avoid saving a finished game.

    def on_restart(self) -> MainGameEventHandler:
        """Handle restarting the game."""
        from setup_game import new_game  # pylint: disable=import-outside-toplevel

        create_graveyard_entry(self.engine.player, self.engine)
        if os.path.exists("savegame.sav"):
            os.remove("savegame.sav")  # Deletes the active save file.

        return MainGameEventHandler(new_game())

    def ev_quit(self, event: tcod.event.Quit) -> None:
        self.on_quit()

    def ev_keydown(self, event: tcod.event.KeyDown) -> Optional[MainGameEventHandler]:
        if event.sym == tcod.event.KeySym.ESCAPE:
            self.on_quit()
        elif (
            event.sym == tcod.event.KeySym.KP_ENTER
            or event.sym == tcod.event.KeySym.RETURN
        ):
            return self.on_restart()


class VictoryEventHandler(EventHandler):
    """Event handler for the victory screen."""

    def on_render(self, console: tcod.console.Console) -> None:
        now = time.monotonic()
        ui_theme.draw_vignette(
            console,
            edge_color=(62, 42, 10),
            center_color=(8, 6, 4),
            power=1.5,
        )
        ui_theme.draw_ambient_motes(
            console,
            now,
            console.width,
            console.height,
            count=30,
            palette=(color.ui_gold, color.ui_accent_bright, color.ui_text),
            drift_speed=0.7,
        )

        art_y = 6
        for i, line in enumerate(VICTORY_EMBLEM):
            fg = ui_theme.wave_color(
                color.ui_accent,
                color.ui_accent_bright,
                now,
                speed=2.0,
                phase=i * 0.4,
            )
            console.print(
                console.width // 2,
                art_y + i,
                line,
                fg=fg,
                alignment=libtcodpy.CENTER,
            )

        title_y = 17
        ui_theme.print_gradient_text(
            console,
            console.width // 2,
            title_y,
            "VICTORY",
            (226, 164, 54),
            (255, 248, 210),
            alignment=libtcodpy.CENTER,
            time_now=now,
            wave_speed=2.4,
            wave_amount=0.16,
        )
        console.print(
            console.width // 2,
            title_y + 2,
            "The evil in the castle is vanquished!",
            fg=color.ui_accent_bright,
            alignment=libtcodpy.CENTER,
        )
        ui_theme.draw_rule(
            console,
            title_y + 4,
            x=console.width // 2 - 25,
            width=50,
            title="Dawn breaks over the castle",
            fg=color.ui_border,
            title_fg=color.ui_accent_bright,
        )

        panel_width = 50
        panel_height = 7
        panel_x = console.width // 2 - panel_width // 2
        panel_y = title_y + 6
        ui_theme.draw_panel(
            console,
            panel_x,
            panel_y,
            panel_width,
            panel_height,
            title="Chronicle of the Hunt",
            border_color=color.ui_border,
            title_color=color.ui_accent_bright,
            bg=(14, 11, 5),
        )
        stats = [
            ("Turns taken", str(self.engine.current_turn)),
            ("Level reached", str(self.engine.player.level.current_level)),
            ("Total experience", str(self.engine.player.level.total_xp)),
            ("Floor conquered", str(self.engine.game_world.current_floor)),
        ]
        for i, (label, value) in enumerate(stats):
            row_y = panel_y + 1 + i
            console.print(panel_x + 3, row_y, label, fg=color.ui_muted)
            console.print(
                panel_x + panel_width - 3,
                row_y,
                value,
                fg=color.ui_text,
                alignment=libtcodpy.RIGHT,
            )

        prompt_y = panel_y + panel_height + 2
        ui_theme.print_key_hint(
            console,
            console.width // 2,
            prompt_y,
            "Enter",
            "start a new game",
            alignment=libtcodpy.CENTER,
            key_color=color.ui_accent_bright,
            text_color=color.ui_text,
            bracket_color=color.ui_border_bright,
        )
        ui_theme.print_key_hint(
            console,
            console.width // 2,
            prompt_y + 1,
            "Esc",
            "exit",
            alignment=libtcodpy.CENTER,
            key_color=color.ui_accent_bright,
            text_color=color.ui_muted,
            bracket_color=color.ui_border,
        )

    def on_quit(self) -> None:
        """Handle exiting out of a finished game."""
        if os.path.exists("savegame.sav"):
            os.remove("savegame.sav")  # Deletes the active save file.
        raise exceptions.QuitWithoutSaving()  # Avoid saving a finished game.

    def on_restart(self) -> MainGameEventHandler:
        """Handle restarting the game."""
        from setup_game import new_game  # pylint: disable=import-outside-toplevel

        if os.path.exists("savegame.sav"):
            os.remove("savegame.sav")  # Deletes the active save file.

        return MainGameEventHandler(new_game())

    def ev_quit(self, event: tcod.event.Quit) -> None:
        self.on_quit()

    def ev_keydown(self, event: tcod.event.KeyDown) -> Optional[MainGameEventHandler]:
        if event.sym == tcod.event.KeySym.ESCAPE:
            self.on_quit()
        elif (
            event.sym == tcod.event.KeySym.KP_ENTER
            or event.sym == tcod.event.KeySym.RETURN
        ):
            return self.on_restart()
