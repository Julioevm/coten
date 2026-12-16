"""Shared presentation helpers for the ASCII interface.

Everything in here keeps the text-cell look of the game: panels are drawn
with CP437 box-drawing characters, titles use per-character colour
gradients, and decoration is made out of ordinary ASCII/CP437 glyphs.
"""
from __future__ import annotations

import math
from typing import Iterable, Optional, Sequence, Tuple

import numpy as np
import tcod
from tcod import libtcodpy

import color

Color = Tuple[int, int, int]


def clamp(value: float, low: int = 0, high: int = 255) -> int:
    return max(low, min(high, int(round(value))))


def lerp_color(a: Color, b: Color, t: float) -> Color:
    """Linearly interpolate between two colours."""
    t = max(0.0, min(1.0, t))
    return (
        clamp(a[0] + (b[0] - a[0]) * t),
        clamp(a[1] + (b[1] - a[1]) * t),
        clamp(a[2] + (b[2] - a[2]) * t),
    )


def darken(c: Color, factor: float) -> Color:
    return (clamp(c[0] * factor), clamp(c[1] * factor), clamp(c[2] * factor))


def brighten(c: Color, amount: float) -> Color:
    """Scale brightness up (or down if amount < 1)."""
    return (clamp(c[0] * amount), clamp(c[1] * amount), clamp(c[2] * amount))


def wave_color(a: Color, b: Color, time_now: float, speed: float = 2.4, phase: float = 0.0) -> Color:
    """Oscillate between two colours."""
    return lerp_color(a, b, 0.5 + 0.5 * math.sin(time_now * speed + phase))


def blend_cell_bg(
    console: tcod.console.Console, x: int, y: int, tint: Color, amount: float
) -> None:
    """Tint the background of a single cell, preserving its glyph/foreground."""
    if not (0 <= x < console.width and 0 <= y < console.height):
        return
    if x >= console.rgb.shape[0] or y >= console.rgb.shape[1]:
        return
    ch, fg, bg = console.rgb[x, y]
    amount = max(0.0, min(1.0, amount))
    new_bg = (
        clamp(bg[0] * (1 - amount) + tint[0] * amount),
        clamp(bg[1] * (1 - amount) + tint[1] * amount),
        clamp(bg[2] * (1 - amount) + tint[2] * amount),
    )
    console.rgb[x, y] = (ch, fg, new_bg)


def print_shadowed(
    console: tcod.console.Console,
    x: int,
    y: int,
    text: str,
    *,
    fg: Color,
    shadow: Color = (3, 3, 8),
    alignment: int = 0,
    offset: Tuple[int, int] = (1, 1),
) -> None:
    """Print text with a hard drop shadow."""
    console.print(
        x + offset[0], y + offset[1], text, fg=shadow, alignment=alignment
    )
    console.print(x, y, text, fg=fg, alignment=alignment)


def print_gradient_text(
    console: tcod.console.Console,
    x: int,
    y: int,
    text: str,
    start_color: Color,
    end_color: Color,
    *,
    alignment: int = 0,
    shadow: bool = True,
    shadow_color: Color = (4, 2, 8),
    time_now: Optional[float] = None,
    wave_speed: float = 2.6,
    wave_amount: float = 0.16,
) -> None:
    """Print text with a per-character horizontal gradient and optional pulse."""
    length = len(text)
    if alignment == libtcodpy.CENTER:
        start_x = x - length // 2
    elif alignment == libtcodpy.RIGHT:
        start_x = x - length
    else:
        start_x = x

    if shadow:
        dy = 1
        dx = 1
        for i, ch in enumerate(text):
            if ch != " ":
                console.print(start_x + i + dx, y + dy, ch, fg=shadow_color)

    denominator = max(1, length - 1)
    for i, ch in enumerate(text):
        if ch == " ":
            # Clear the glyph but keep the underlying background colour.
            console.print(start_x + i, y, " ")
            continue
        t = i / denominator
        base = lerp_color(start_color, end_color, t)
        if time_now is not None:
            pulse = 1.0 + wave_amount * math.sin(
                time_now * wave_speed + i * 0.55
            )
            fg = brighten(base, pulse)
        else:
            fg = base
        console.print(start_x + i, y, ch, fg=fg)


def draw_panel(
    console: tcod.console.Console,
    x: int,
    y: int,
    width: int,
    height: int,
    *,
    title: str = "",
    border_color: Color = color.ui_border,
    title_color: Color = color.ui_accent_bright,
    bg: Color = color.ui_panel,
    shadow: bool = True,
    double: bool = True,
    accent_corners: bool = True,
    bg_alpha: int = 255,
    shadow_alpha: int = 170,
) -> None:
    """Draw a framed ASCII panel with an optional drop shadow and title."""
    if width < 2 or height < 2:
        return

    # Clamp the panel to the console so off-screen calls are harmless.
    x0, y0 = x, y
    x1, y1 = x + width, y + height
    if x1 <= 0 or y1 <= 0 or x0 >= console.width or y0 >= console.height:
        return
    cx0, cy0 = max(0, x0), max(0, y0)
    cx1, cy1 = min(console.width, x1), min(console.height, y1)
    cw, chh = cx1 - cx0, cy1 - cy0
    if cw <= 0 or chh <= 0:
        return

    if shadow:
        sx, sy = cx0 + 1, cy0 + 1
        sw = max(0, min(console.width, cx1 + 1) - sx)
        sh = max(0, min(console.height, cy1 + 1) - sy)
        if sw > 0 and sh > 0:
            console.draw_rect(
                sx,
                sy,
                sw,
                sh,
                ch=ord(" "),
                bg=color.ui_shadow,
                bg_blend=libtcodpy.BKGND_ALPHA(shadow_alpha),
            )

    if bg_alpha >= 255:
        console.draw_rect(cx0, cy0, cw, chh, ch=ord(" "), fg=border_color, bg=bg)
    else:
        console.draw_rect(
            cx0,
            cy0,
            cw,
            chh,
            ch=ord(" "),
            fg=border_color,
            bg=bg,
            bg_blend=libtcodpy.BKGND_ALPHA(bg_alpha),
        )

    if double:
        tl, tr, bl, br, hz, vt = "╔", "╗", "╚", "╝", "═", "║"
    else:
        tl, tr, bl, br, hz, vt = "┌", "┐", "└", "┘", "─", "│"

    # Horizontal edges.
    if cw >= 2:
        console.print(cx0 + 1, cy0, hz * max(0, cw - 2), fg=border_color)
        if chh >= 2:
            console.print(cx0 + 1, cy1 - 1, hz * max(0, cw - 2), fg=border_color)
    # Vertical edges.
    for row in range(cy0 + 1, max(cy0 + 1, cy1 - 1)):
        console.print(cx0, row, vt, fg=border_color)
        if cw >= 2:
            console.print(cx1 - 1, row, vt, fg=border_color)

    # Corners.
    corners = [
        (cx0, cy0, tl),
        (cx1 - 1, cy0, tr),
        (cx0, cy1 - 1, bl),
        (cx1 - 1, cy1 - 1, br),
    ]
    for px, py, glyph in corners:
        if 0 <= px < console.width and 0 <= py < console.height:
            console.print(px, py, glyph, fg=title_color if accent_corners else border_color)

    if title and cw >= len(title) + 4:
        label = f"┤ {title} ├"
        console.print(
            cx0 + cw // 2, cy0, label, fg=title_color, alignment=libtcodpy.CENTER
        )
    elif title and cw >= 4:
        label = title[: max(1, cw - 4)]
        console.print(
            cx0 + cw // 2, cy0, f" {label} ", fg=title_color, alignment=libtcodpy.CENTER
        )


def draw_rule(
    console: tcod.console.Console,
    y: int,
    *,
    x: int = 0,
    width: Optional[int] = None,
    title: str = "",
    line_char: str = "═",
    fg: Color = color.ui_border,
    title_fg: Color = color.ui_accent_bright,
    bg: Optional[Color] = None,
    bg_blend: int = 1,
) -> None:
    """Draw a full-width decorative separator, optionally embedding a title."""
    if y < 0 or y >= console.height:
        return
    if width is None:
        width = console.width - x
    width = min(width, console.width - x)
    if width <= 0:
        return

    if bg is not None:
        console.draw_rect(
            x, y, width, 1, ch=ord(" "), bg=bg, bg_blend=bg_blend
        )
    console.print(x, y, line_char * width, fg=fg)

    if title:
        label = f"┤ {title} ├"
        if len(label) > width:
            label = label[:width]
        # Preserve the row background if one was supplied.
        if bg is not None:
            console.print(
                x + width // 2,
                y,
                label,
                fg=title_fg,
                bg=bg,
                bg_blend=bg_blend,
                alignment=libtcodpy.CENTER,
            )
        else:
            console.print(
                x + width // 2,
                y,
                label,
                fg=title_fg,
                alignment=libtcodpy.CENTER,
            )


def print_key_hint(
    console: tcod.console.Console,
    x: int,
    y: int,
    key: str,
    text: str,
    *,
    alignment: int = 0,
    key_color: Color = color.ui_accent_bright,
    text_color: Color = color.menu_text,
    bracket_color: Color = color.ui_border_bright,
) -> None:
    """Print a key binding like ``[N] Play`` with coloured keycap."""
    full = f"[{key}] {text}"
    if alignment == libtcodpy.CENTER:
        sx = x - len(full) // 2
    elif alignment == libtcodpy.RIGHT:
        sx = x - len(full)
    else:
        sx = x
    console.print(sx, y, "[", fg=bracket_color)
    console.print(sx + 1, y, key, fg=key_color)
    console.print(sx + 1 + len(key), y, f"] {text}", fg=text_color)


def draw_ambient_motes(
    console: tcod.console.Console,
    time_now: float,
    width: int,
    height: int,
    *,
    count: int = 28,
    palette: Sequence[Color] = (color.ui_crimson, color.ui_gold, color.ui_border_bright),
    drift_speed: float = 1.0,
) -> None:
    """Draw slow rising embers / dust motes without keeping any state."""
    if width <= 0 or height <= 0:
        return
    for i in range(count):
        base_x = (i * 37 + 11) % width
        speed = (2.2 + (i % 5) * 1.1) * drift_speed
        span = height + 6
        y_float = height + 1 - ((time_now * speed + i * 7.31) % span)
        x = base_x + int(round(2.0 * math.sin(time_now * 0.7 + i * 1.3)))
        y = int(y_float)
        if not (0 <= x < width and 0 <= y < height):
            continue
        # Flicker slightly as the mote rises.
        glow = 0.55 + 0.35 * math.sin(time_now * 2.1 + i * 0.9)
        base = palette[i % len(palette)]
        fg = darken(base, max(0.2, glow))
        glyph = "*" if i % 7 == 0 else ("." if i % 3 else "·")
        console.print(x, y, glyph, fg=fg)


def draw_vignette(
    console: tcod.console.Console,
    edge_color: Color,
    center_color: Color,
    *,
    power: float = 1.4,
) -> None:
    """Fill the console with a radial background gradient made of spaces."""
    w, h = console.width, console.height
    if w <= 0 or h <= 0:
        return
    xs = np.linspace(-1.0, 1.0, w)[:, None]
    ys = np.linspace(-1.0, 1.0, h)[None, :]
    dist = np.clip(np.sqrt(xs * xs + ys * ys) / 1.35, 0.0, 1.0) ** power
    edge = np.array(edge_color, dtype=np.float32)
    center = np.array(center_color, dtype=np.float32)
    bg = (center[None, None, :] * (1.0 - dist[..., None])) + (
        edge[None, None, :] * dist[..., None]
    )
    console.rgb["ch"] = ord(" ")
    console.rgb["fg"] = (0, 0, 0)
    console.rgb["bg"] = np.clip(bg, 0, 255).astype(np.uint8)
