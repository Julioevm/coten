import tcod
import color
import render_functions
import ui_theme
from event_handlers.ask_user_event_handler import AskUserEventHandler


class CharacterScreenEventHandler(AskUserEventHandler):
    TITLE = "Character Information"

    def on_render(self, console: tcod.console.Console) -> None:
        super().on_render(console)
        player = self.engine.player
        if player.x <= 30:
            x = 40
        else:
            x = 0

        y = 0
        width = 38
        height = 13

        ui_theme.draw_panel(
            console,
            x=x,
            y=y,
            width=width,
            height=height,
            title=self.TITLE,
            border_color=color.ui_border_bright,
            title_color=color.ui_accent_bright,
            bg=color.ui_panel,
        )

        # HP and experience bars.
        render_functions.render_bar(
            console=console,
            current_value=player.fighter.hp,
            maximum_value=player.fighter.max_hp,
            total_width=width - 4,
            bar_color=color.hp_bar_filled,
            empty_bar_color=color.hp_bar_empty,
            text_color=color.hp_bar_text,
            x=x + 2,
            y=y + 1,
            label="HP",
            pulse=player.fighter.hp / max(1, player.fighter.max_hp) <= 0.3,
        )
        render_functions.render_bar(
            console=console,
            current_value=player.level.current_xp,
            maximum_value=player.level.experience_to_next_level,
            total_width=width - 4,
            bar_color=color.exp_bar_filled,
            empty_bar_color=color.exp_bar_empty,
            text_color=color.exp_bar_text,
            x=x + 2,
            y=y + 2,
            label="EXP",
        )

        console.print(
            x + 2,
            y + 4,
            f"Level: {player.level.current_level}",
            fg=color.ui_accent_bright,
        )
        console.print(
            x + 2,
            y + 5,
            f"XP: {player.level.current_xp} / next level {player.level.experience_to_next_level}",
            fg=color.ui_text,
        )

        power_string = (
            f"Power: {player.fighter.base_power} + ({player.equipment.power_bonus})"
        )
        if player.fighter.power_boost > 0:
            power_string += f" + {player.fighter.power_boost}"
        console.print(
            x=x + 2,
            y=y + 6,
            string=power_string,
            fg=color.power_boost
            if player.fighter.power_boost > 0
            else color.ui_text,
        )

        console.print(
            x=x + 2,
            y=y + 7,
            string=f"Ranged: ({player.equipment.ranged_bonus})",
            fg=color.ui_text,
        )

        # the defense value displayed is only the 10% of the actual value, rounded
        defense_string = f"Defense: {round(player.fighter.base_defense * 0.1)} + ({round(player.equipment.defense_bonus * 0.1)})"
        if player.fighter.defense_boost > 0:
            defense_string += f" + {round(player.fighter.defense_boost * 0.1)}"

        console.print(
            x=x + 2,
            y=y + 8,
            string=defense_string,
            fg=color.defense_boost
            if player.fighter.defense_boost > 1
            else color.ui_text,
        )

        console.print(
            x=x + 2, y=y + 9, string=f"Turns: {self.engine.current_turn}", fg=color.ui_muted
        )

        active_statuses = getattr(player.status, "active_status_effects", [])
        if active_statuses:
            status_text = ", ".join(
                f"{effect.name}({effect.duration})" for effect in active_statuses
            )
            if len(status_text) > width - 12:
                status_text = status_text[: width - 15] + "..."
            console.print(x + 2, y + 10, f"Status: {status_text}", fg=color.ui_cyan)
        else:
            console.print(x + 2, y + 10, "Status: steady", fg=color.ui_muted)
