import time
from typing import Callable, Optional, Tuple

import tcod
from actions import Action
from engine import Engine
from event_handlers import keys
from event_handlers.ask_user_event_handler import AskUserEventHandler
from event_handlers.base_event_handler import ActionOrHandler
from event_handlers.main_game_event_handler import MainGameEventHandler
import color
import ui_theme


class SelectIndexHandler(AskUserEventHandler):
    """Handles asking the user for an index on the map."""

    def __init__(self, engine: Engine, auto_target_enemies: bool = False):
        """Sets the cursor to the player when this handler is constructed."""
        super().__init__(engine)
        player = self.engine.player

        # get the closest enemy to the player
        actor = engine.game_map.get_closest_actor(player.x, player.y)
        if auto_target_enemies and actor:
            engine.mouse_location = actor.x, actor.y
        else:
            engine.mouse_location = player.x, player.y

    def on_render(self, console: tcod.console.Console) -> None:
        """Highlight the tile under the cursor with a pulsing accent."""
        super().on_render(console)
        x, y = self.engine.mouse_location
        if 0 <= x < self.engine.game_map.width and 0 <= y < self.engine.game_map.height:
            now = time.monotonic()
            highlight = ui_theme.wave_color(
                (255, 240, 190), (255, 190, 90), now, speed=6.0
            )
            console.rgb["bg"][x, y] = highlight
            console.rgb["fg"][x, y] = color.black

    def ev_keydown(self, event: tcod.event.KeyDown) -> Optional[ActionOrHandler]:
        """Check for key movement or confirmation keys."""
        key = event.sym
        if key in keys.MOVE_KEYS:
            modifier = 1  # Holding modifier keys will speed up key movement.
            if event.mod & (tcod.event.KMOD_LSHIFT | tcod.event.KMOD_RSHIFT):
                modifier *= 5
            if event.mod & (tcod.event.KMOD_LCTRL | tcod.event.KMOD_RCTRL):
                modifier *= 10
            if event.mod & (tcod.event.KMOD_LALT | tcod.event.KMOD_RALT):
                modifier *= 20

            x, y = self.engine.mouse_location
            dx, dy = keys.MOVE_KEYS[key]
            x += dx * modifier
            y += dy * modifier
            # Clamp the cursor index to the map size.
            x = max(0, min(x, self.engine.game_map.width - 1))
            y = max(0, min(y, self.engine.game_map.height - 1))
            self.engine.mouse_location = x, y
            return None

        if key in keys.CONFIRM_KEYS:
            return self.on_index_selected(*self.engine.mouse_location)

        return super().ev_keydown(event)

    def ev_mousebuttondown(
        self, event: tcod.event.MouseButtonDown
    ) -> Optional[ActionOrHandler]:
        """Left click confirms a selection."""
        if self.engine.game_map.in_bounds(*event.tile):
            if event.button == 1:
                return self.on_index_selected(*event.tile)
        return super().ev_mousebuttondown(event)

    def on_index_selected(self, x: int, y: int) -> Optional[ActionOrHandler]:
        """Called when an index is selected."""
        raise NotImplementedError()


class LookHandler(SelectIndexHandler):
    """Lets the player look around using the keyboard."""

    def on_index_selected(self, x: int, y: int) -> MainGameEventHandler:
        """Return to main handler."""
        return MainGameEventHandler(self.engine)


class SingleRangedAttackHandler(SelectIndexHandler):
    """Handles targeting a single enemy. Only the enemy selected will be affected."""

    def __init__(
        self, engine: Engine, callback: Callable[[Tuple[int, int]], Optional[Action]]
    ):
        super().__init__(engine, auto_target_enemies=True)

        self.callback = callback

    def on_index_selected(self, x: int, y: int) -> Optional[Action]:
        return self.callback((x, y))


class AreaRangedAttackHandler(SelectIndexHandler):
    """Handles targeting an area within a given radius. Any entity within the area will be affected."""

    def __init__(
        self,
        engine: Engine,
        radius: int,
        callback: Callable[[Tuple[int, int]], Optional[Action]],
    ):
        super().__init__(engine)

        self.radius = radius
        self.callback = callback

    def on_render(self, console: tcod.console.Console) -> None:
        """Highlight the tile under the cursor and the tiles within the radius."""
        super().on_render(console)

        x, y = self.engine.mouse_location
        now = time.monotonic()
        map_width = self.engine.game_map.width
        map_height = self.engine.game_map.height

        # Get the range of tiles to highlight
        start_x = x - self.radius
        start_y = y - self.radius
        end_x = x + self.radius + 1
        end_y = y + self.radius + 1

        tint = ui_theme.wave_color(
            (196, 34, 54), (255, 120, 80), now, speed=5.0
        )
        # Highlight the individual tiles within the radius with a blended tint.
        for tile_x in range(start_x, end_x):
            for tile_y in range(start_y, end_y):
                if not (0 <= tile_x < map_width and 0 <= tile_y < map_height):
                    continue
                if (tile_x - x) ** 2 + (tile_y - y) ** 2 <= self.radius**2:
                    ui_theme.blend_cell_bg(console, tile_x, tile_y, tint, 0.42)

        # Mark the center tile with a pulsing glyph.
        if 0 <= x < map_width and 0 <= y < map_height:
            center_mark_color = ui_theme.wave_color(
                color.ui_accent_bright, (255, 255, 255), now, speed=7.0
            )
            console.print(x, y, "+", fg=center_mark_color, bg=tint)

    def on_index_selected(self, x: int, y: int) -> Optional[Action]:
        return self.callback((x, y))
