from __future__ import annotations

import lzma
import math
import pickle
from typing import TYPE_CHECKING, Callable

from tcod import libtcodpy
from tcod.console import Console
from tcod.map import compute_fov

import color
import exceptions
from global_vars import ACTION_DELAY
import render_functions
import time
import console
import ui_theme
import visual_effects
from message_log import MessageLog
from turn_manager import TurnManager

if TYPE_CHECKING:
    from entity import Actor
    from game_map import GameMap
    from game_world import GameWorld


class Engine:
    game_map: GameMap
    game_world: GameWorld
    turn_manager: TurnManager

    def __init__(self, player: Actor, debug_mode=False):
        self.debug_mode = debug_mode
        self.message_log = MessageLog()
        self.mouse_location = (0, 0)
        self.player = player
        self.current_turn = 0
        self.scheduled_effects = []
        self.victory = False

    def tick(self) -> None:
        """Increase the turn counter"""
        self.current_turn += 1

    def handle_entity_turns(self) -> None:
        """Iterate over the entities and handle their actions."""

        # Since the player gets the act first, when he consumes more energy than the the other actors
        # we should give a bonus to the other actors, to simulate having more time to act.
        # We could subtract the entity.speed from the energy used by the player to get the excess energy and add it to the entity.
        # E.g. player uses an action of 150 energy. The entity has speed of 100: 150 - 100 = 50 extra energy to add to it.
        # All actions cost 100 for now so theres no difference at the moment.

        while self.turn_manager.has_actors:
            entity = self.turn_manager.get_next_actor()
            assert entity
            can_act = True
            entity.fighter.regain_energy()

            while entity and entity.fighter.energy > 0 and can_act:
                can_act = False

                if entity is self.player and not self.player.ai:
                    return

                if entity.ai:
                    action = entity.ai.get_action()
                    if action and action.can_perform:
                        try:
                            if entity is self.player:
                                # If the player is under a special AI behavior add a small pause
                                # to see the player's action.
                                time.sleep(ACTION_DELAY)
                                # When the player AI action is handled we consider a turn complete.
                                self.process_scheduled_effects()

                                self.tick()

                                self.update_fov()
                                # Render the console
                                root_console = console.get_root_console()
                                if root_console:
                                    root_console.clear()
                                    self.render(console=root_console)
                                    context = console.get_context()
                                    if context:
                                        context.present(root_console)
                            can_act = True
                            action.exhaust_energy()
                            action.perform()
                        except exceptions.Impossible:
                            can_act = False

            if entity.status:
                try:
                    entity.status.process_active_effects()
                except exceptions.Impossible:
                    pass  # Ignore impossible status exceptions from AI.

    def update_fov(self) -> None:
        """Recompute the visible area based on the players point of view."""
        self.game_map.visible[:] = compute_fov(
            transparency=self.game_map.tiles["transparent"],
            pov=(self.player.x, self.player.y),
            radius=8,
            algorithm=libtcodpy.FOV_SYMMETRIC_SHADOWCAST,
        )
        # If a tile is "visible" it should be added to "explored".
        self.game_map.explored |= self.game_map.visible

    def render(self, console: Console) -> None:
        self.game_map.render(console)
        # Combat sparks, floating numbers and screen impact effects.
        visual_effects.render_world(console, self.game_map.width, self.game_map.height)
        visual_effects.apply_screen_fx(
            console, min(self.game_map.width, console.width), min(self.game_map.height, console.height)
        )

        map_height = self.game_map.height
        divider_y = map_height
        context_y = map_height + 1
        hud_top = map_height + 2

        # Decorative map/HUD divider with the current floor title.
        if divider_y < console.height:
            ui_theme.draw_rule(
                console,
                divider_y,
                title=f"{self.game_map.name}  ·  Floor {self.game_world.current_floor}",
                fg=color.ui_border,
                title_fg=color.ui_accent_bright,
                bg=color.hud_bg,
            )

        # Hover / status strip just above the HUD panels.
        if context_y < console.height:
            console.draw_rect(
                0, context_y, console.width, 1, ch=ord(" "), bg=color.hud_bg
            )
            render_functions.render_names_at_mouse_location(
                console=console, x=1, y=context_y, engine=self
            )
            active_statuses = getattr(self.player.status, "active_status_effects", [])
            if active_statuses:
                status_text = "  ".join(
                    f"{effect.name}[{effect.duration}]" for effect in active_statuses
                )
                console.print(
                    console.width - 1,
                    context_y,
                    f"Status: {status_text} ",
                    fg=color.ui_cyan,
                    alignment=libtcodpy.RIGHT,
                )

        if hud_top >= console.height:
            return
        hud_height = console.height - hud_top
        left_width = 23

        # Panel backgrounds.
        console.draw_rect(
            0, hud_top, left_width, hud_height, ch=ord(" "), bg=color.hud_bg
        )
        console.draw_rect(
            left_width + 1,
            hud_top,
            console.width - left_width - 1,
            hud_height,
            ch=ord(" "),
            bg=color.hud_bg,
        )
        # Vertical separator between the status panel and the message log.
        for row_y in range(hud_top, console.height):
            console.print(
                left_width, row_y, "│", fg=color.ui_border, bg=color.hud_bg
            )

        hp_fraction = self.player.fighter.hp / max(1, self.player.fighter.max_hp)
        hp_pulse = hp_fraction <= 0.3 and self.player.is_alive
        pulse_time = time.monotonic()
        heart_color = color.hp_bar_filled
        if hp_pulse:
            heart_color = ui_theme.brighten(
                color.hp_bar_filled, 1.0 + 0.25 * math.sin(pulse_time * 8.0)
            )
        console.print(0, hud_top, "♥", fg=heart_color, bg=color.hud_bg)

        # HP Bar
        render_functions.render_bar(
            console=console,
            current_value=self.player.fighter.hp,
            maximum_value=self.player.fighter.max_hp,
            total_width=20,
            bar_color=color.hp_bar_filled,
            empty_bar_color=color.hp_bar_empty,
            text_color=color.hp_bar_text,
            x=2,
            y=hud_top,
            label="HP",
            pulse=hp_pulse,
        )

        # XP bar
        console.print(
            0, hud_top + 1, "*", fg=color.exp_bar_filled, bg=color.hud_bg
        )
        render_functions.render_bar(
            console=console,
            current_value=self.player.level.current_xp,
            maximum_value=self.player.level.experience_to_next_level,
            total_width=20,
            x=2,
            y=hud_top + 1,
            bar_color=color.exp_bar_filled,
            empty_bar_color=color.exp_bar_empty,
            text_color=color.exp_bar_text,
            label="EXP",
        )

        if hud_top + 2 < console.height:
            render_functions.render_dungeon_level(
                console=console,
                name=self.game_map.name,
                dungeon_level=self.game_world.current_floor,
                location=(1, hud_top + 2),
            )
        if hud_top + 3 < console.height:
            render_functions.render_potions(
                console=console,
                location=(1, hud_top + 3),
                potions=len(self.player.inventory.healing_items),
            )
        if hud_top + 4 < console.height:
            render_functions.render_turn_counter(
                console=console,
                location=(1, hud_top + 4),
                turn=self.current_turn,
            )

        self.message_log.render(
            console=console,
            x=left_width + 2,
            y=hud_top,
            width=console.width - left_width - 3,
            height=hud_height,
        )

    def save_as(self, filename: str) -> None:
        """Save this Engine instance as a compressed file."""
        save_data = lzma.compress(pickle.dumps(self))
        with open(filename, "wb") as f:
            f.write(save_data)

    def schedule_effect(self, delay: int, effect: Callable) -> None:
        """Schedule an effect to be called after a certain number of turns."""
        scheduled_turn = self.current_turn + delay
        self.scheduled_effects.append((scheduled_turn, effect))

    def process_scheduled_effects(self) -> None:
        """Process and apply any effects that are scheduled for this turn."""

        for turn, effect in self.scheduled_effects:
            if turn == self.current_turn:
                effect()  # Call the scheduled effect

        # Remove effects that have been executed this turn
        self.scheduled_effects = [
            (turn, effect)
            for turn, effect in self.scheduled_effects
            if turn > self.current_turn
        ]
