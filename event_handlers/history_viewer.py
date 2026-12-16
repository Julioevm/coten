from __future__ import annotations
from typing import Optional
import tcod
from tcod import libtcodpy
import color
import ui_theme
from engine import Engine
from event_handlers import keys
from event_handlers.event_handler import EventHandler
from event_handlers.main_game_event_handler import MainGameEventHandler


class HistoryViewer(EventHandler):
    """Print the history on a larger window which can be navigated."""

    def __init__(self, engine: Engine):
        super().__init__(engine)
        self.log_length = len(engine.message_log.messages)
        self.cursor = self.log_length - 1

    def on_render(self, console: tcod.console.Console) -> None:
        super().on_render(console)  # Draw the main state as the background.
        console.rgb["fg"] //= 3
        console.rgb["bg"] //= 2

        log_console = tcod.console.Console(
            console.width - 6, console.height - 6, order="F"
        )

        ui_theme.draw_panel(
            log_console,
            0,
            0,
            log_console.width,
            log_console.height,
            title="Message History",
            border_color=color.ui_border_bright,
            title_color=color.ui_accent_bright,
            bg=color.ui_panel,
            shadow=False,
        )

        # Render the message log using the cursor parameter.
        self.engine.message_log.render_messages(
            log_console,
            2,
            2,
            log_console.width - 4,
            log_console.height - 4,
            self.engine.message_log.messages[: self.cursor + 1],
        )
        log_console.print(
            log_console.width // 2,
            log_console.height - 2,
            "Arrows to scroll  ·  any other key to return",
            fg=color.ui_muted,
            alignment=libtcodpy.CENTER,
        )
        log_console.blit(console, 3, 3)

    def ev_keydown(self, event: tcod.event.KeyDown) -> Optional[MainGameEventHandler]:
        # Fancy conditional movement to make it feel right.
        if event.sym in keys.CURSOR_Y_KEYS:
            adjust = keys.CURSOR_Y_KEYS[event.sym]
            if adjust < 0 and self.cursor == 0:
                # Only move from the top to the bottom when you're on the edge.
                self.cursor = self.log_length - 1
            elif adjust > 0 and self.cursor == self.log_length - 1:
                # Same with bottom to top movement.
                self.cursor = 0
            else:
                # Otherwise move while staying clamped to the bounds of the history log.
                self.cursor = max(0, min(self.cursor + adjust, self.log_length - 1))
        elif event.sym == tcod.event.KeySym.HOME:
            self.cursor = 0  # Move directly to the top message.
        elif event.sym == tcod.event.KeySym.END:
            self.cursor = self.log_length - 1  # Move directly to the last message.
        else:  # Any other key moves back to the main game state.
            return MainGameEventHandler(self.engine)
        return None
