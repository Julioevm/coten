"""Rendering utility functions."""
from __future__ import annotations

import math
import time
from typing import TYPE_CHECKING, Tuple

import color
import ui_theme

if TYPE_CHECKING:
    from tcod.console import Console
    from engine import Engine
    from game_map import GameMap


def get_names_at_location(x: int, y: int, game_map: GameMap) -> str:
    if not game_map.in_bounds(x, y) or not game_map.visible[x, y]:
        return ""

    names = ", ".join(
        entity.name for entity in game_map.entities if entity.x == x and entity.y == y
    )

    return names.capitalize()


def render_bar(
    console: Console,
    current_value: int,
    maximum_value: int,
    total_width: int,
    bar_color,
    empty_bar_color,
    text_color,
    x: int,
    y: int,
    label: str = "",
    *,
    pulse: bool = False,
) -> None:
    """Render a glowing ASCII progress bar with a centred numeric label."""
    if total_width <= 0:
        return
    safe_max = max(1, maximum_value)
    fraction = max(0.0, min(1.0, current_value / safe_max))
    bar_width = int(fraction * total_width)

    pulse_factor = 1.0
    if pulse:
        pulse_factor = 1.0 + 0.16 * math.sin(time.monotonic() * 8.0)

    for i in range(total_width):
        cell_x = x + i
        if 0 <= cell_x < console.width and 0 <= y < console.height:
            if i < bar_width:
                t = i / max(1, total_width - 1)
                fill = ui_theme.lerp_color(
                    ui_theme.darken(bar_color, 0.68), bar_color, t
                )
                if pulse:
                    fill = ui_theme.brighten(fill, pulse_factor)
                if i == bar_width - 1:
                    fill = ui_theme.brighten(fill, 1.16)
                console.rgb[cell_x, y] = (
                    ord("█"),
                    fill,
                    ui_theme.darken(bar_color, 0.24),
                )
            else:
                console.rgb[cell_x, y] = (
                    ord("░"),
                    ui_theme.darken(bar_color, 0.42),
                    empty_bar_color,
                )

    text = (
        f"{label}: {current_value}/{maximum_value}"
        if label
        else f"{current_value}/{maximum_value}"
    )
    offset = max(0, (total_width - len(text)) // 2)
    console.print(x=x + offset, y=y, string=text, fg=text_color)


def render_dungeon_level(
    console: Console, name: str, dungeon_level: int, location: Tuple[int, int]
) -> None:
    """Render the current area and floor with a small accent marker."""
    x, y = location
    console.print(x=x, y=y, string="»", fg=color.ui_border_bright)
    console.print(
        x=x + 2,
        y=y,
        string=f"{name}: Floor {dungeon_level}",
        fg=color.ui_accent_bright,
    )


def render_potions(console: Console, location: Tuple[int, int], potions: int) -> None:
    x, y = location
    console.print(x=x, y=y, string="!", fg=color.potion_icon)
    console.print(
        x=x + 2, y=y, string=f"Potions: {potions}", fg=color.hud_text
    )


def render_turn_counter(
    console: Console, location: Tuple[int, int], turn: int
) -> None:
    x, y = location
    console.print(x=x, y=y, string="Turn:", fg=color.ui_muted)
    console.print(x=x + 6, y=y, string=str(turn), fg=color.ui_text)


def render_names_at_mouse_location(
    console: Console, x: int, y: int, engine: Engine
) -> None:
    mouse_x, mouse_y = engine.mouse_location

    names_at_mouse_location = get_names_at_location(
        x=mouse_x, y=mouse_y, game_map=engine.game_map
    )
    if names_at_mouse_location:
        console.print(
            x=x,
            y=y,
            string=f"» {names_at_mouse_location}",
            fg=color.ui_accent_bright,
        )
