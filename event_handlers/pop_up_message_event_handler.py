from typing import Optional
import tcod
from tcod import libtcodpy
import color
import ui_theme
from event_handlers.base_event_handler import BaseEventHandler


class PopupMessage(BaseEventHandler):
    """Display a popup text window."""

    def __init__(self, parent_handler: BaseEventHandler, text: str):
        self.parent = parent_handler
        self.text = text

    def on_render(self, console: tcod.console.Console) -> None:
        """Render the parent and dim the result, then print the message on top."""
        self.parent.on_render(console)
        console.rgb["fg"] //= 8
        console.rgb["bg"] //= 8

        lines = self.text.splitlines() or [self.text]
        max_line = max((len(line) for line in lines), default=0)
        width = min(console.width - 4, max_line + 6)
        height = min(console.height - 4, len(lines) + 4)
        x = console.width // 2 - width // 2
        y = console.height // 2 - height // 2

        ui_theme.draw_panel(
            console,
            x=x,
            y=y,
            width=width,
            height=height,
            title="Notice",
            border_color=color.ui_border_bright,
            title_color=color.ui_accent_bright,
            bg=color.ui_panel,
            shadow=True,
        )
        for i, line in enumerate(lines[: height - 2]):
            console.print(
                console.width // 2,
                y + 1 + i,
                line[: width - 2],
                fg=color.ui_text,
                alignment=libtcodpy.CENTER,
            )

    def ev_keydown(self, event: tcod.event.KeyDown) -> Optional[BaseEventHandler]:
        """Any key returns to the parent handler."""
        return self.parent
