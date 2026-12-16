from typing import Optional
import tcod
import color
import ui_theme
from event_handlers.ask_user_event_handler import AskUserEventHandler
from event_handlers.base_event_handler import ActionOrHandler


class LevelUpEventHandler(AskUserEventHandler):
    TITLE = "Level Up"

    def on_render(self, console: tcod.console.Console) -> None:
        super().on_render(console)

        if self.engine.player.x <= 30:
            x = 40
        else:
            x = 0

        width = 46
        height = 10
        ui_theme.draw_panel(
            console,
            x=x,
            y=0,
            width=width,
            height=height,
            title=self.TITLE,
            border_color=color.ui_border_bright,
            title_color=color.ui_accent_bright,
            bg=color.ui_panel,
        )

        console.print(
            x=x + 2, y=1, string="Congratulations! You level up!", fg=color.ui_accent_bright
        )
        console.print(
            x=x + 2, y=2, string="Select an attribute to increase.", fg=color.ui_text
        )

        options = [
            (
                "a",
                f"Constitution (+20 HP, from {self.engine.player.fighter.max_hp})",
            ),
            (
                "b",
                f"Strength (+1 attack, from {self.engine.player.fighter.power})",
            ),
            (
                "c",
                f"Agility (+1 defense, from {self.engine.player.fighter.defense})",
            ),
        ]
        for i, (key, label) in enumerate(options):
            ui_theme.print_key_hint(
                console,
                x + 2,
                4 + i,
                key,
                label,
                key_color=color.ui_accent_bright,
                text_color=color.ui_text,
                bracket_color=color.ui_border_bright,
            )

    def ev_keydown(self, event: tcod.event.KeyDown) -> Optional[ActionOrHandler]:
        player = self.engine.player
        key = event.sym
        index = key - tcod.event.KeySym.a

        if 0 <= index <= 2:
            if index == 0:
                player.level.increase_max_hp()
            elif index == 1:
                player.level.increase_power()
            else:
                player.level.increase_defense()
        else:
            self.engine.message_log.add_message("Invalid entry.", color.invalid)

            return None

        return super().ev_keydown(event)

    def ev_mousebuttondown(
        self, event: tcod.event.MouseButtonDown
    ) -> Optional[ActionOrHandler]:
        """
        Don't allow the player to click to exit the menu, like normal.
        """
        return None
