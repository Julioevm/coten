"""Lightweight ASCII visual effects: sparks, floating numbers, flashes and shake.

Effects are purely cosmetic and store no reference to game objects, so they
cannot interfere with saving/loading or with the game logic.
"""
from __future__ import annotations

import math
import random
import time
from dataclasses import dataclass, field
from typing import Iterable, List, Optional, Sequence, Tuple

import numpy as np
import tcod

import color

Color = Tuple[int, int, int]


@dataclass
class Particle:
    x: float
    y: float
    vx: float
    vy: float
    ch: str
    color: Color
    life: float
    age: float = 0.0
    gravity: float = 0.0
    drag: float = 0.0


@dataclass
class FloatingText:
    x: float
    y: float
    text: str
    color: Color
    life: float
    age: float = 0.0
    rise: float = 5.0


@dataclass
class Bolt:
    points: List[Tuple[int, int]]
    color: Color
    life: float
    age: float = 0.0


_particles: List[Particle] = []
_floaters: List[FloatingText] = []
_bolts: List[Bolt] = []

_flash_color: Color = (255, 255, 255)
_flash_strength: float = 0.0
_flash_remaining: float = 0.0
_flash_duration: float = 0.0

_shake_intensity: float = 0.0
_shake_remaining: float = 0.0
_shake_duration: float = 0.0

_last_time: float = time.monotonic()


def reset() -> None:
    """Clear every active effect (used when starting/loading a game)."""
    global _last_time, _flash_remaining, _flash_duration, _flash_strength
    global _shake_remaining, _shake_duration, _shake_intensity
    _particles.clear()
    _floaters.clear()
    _bolts.clear()
    _flash_remaining = 0.0
    _flash_duration = 0.0
    _flash_strength = 0.0
    _shake_remaining = 0.0
    _shake_duration = 0.0
    _shake_intensity = 0.0
    _last_time = time.monotonic()


def _vary(c: Color, spread: float = 0.25) -> Color:
    """Return a slightly random variation of a colour."""
    factor = 1.0 + random.uniform(-spread, spread)
    return (
        max(0, min(255, int(c[0] * factor))),
        max(0, min(255, int(c[1] * factor))),
        max(0, min(255, int(c[2] * factor))),
    )


def _fade(c: Color, amount: float) -> Color:
    amount = max(0.0, min(1.0, amount))
    # Never fade completely to black too early; keep the effect readable.
    scale = 0.28 + 0.72 * amount
    return (
        max(0, min(255, int(c[0] * scale))),
        max(0, min(255, int(c[1] * scale))),
        max(0, min(255, int(c[2] * scale))),
    )


def update(now: Optional[float] = None) -> None:
    """Advance all visual effects by delta time."""
    global _last_time, _flash_remaining, _shake_remaining
    now = time.monotonic() if now is None else now
    dt = now - _last_time
    _last_time = now
    if dt <= 0:
        return
    dt = min(dt, 0.1)

    for p in _particles:
        p.age += dt
        if p.drag:
            decay = max(0.0, 1.0 - p.drag * dt)
            p.vx *= decay
            p.vy *= decay
        p.x += p.vx * dt
        p.vy += p.gravity * dt
        p.y += p.vy * dt
    if _particles:
        _particles[:] = [p for p in _particles if p.age < p.life]

    for f in _floaters:
        f.age += dt
    if _floaters:
        _floaters[:] = [f for f in _floaters if f.age < f.life]

    for b in _bolts:
        b.age += dt
    if _bolts:
        _bolts[:] = [b for b in _bolts if b.age < b.life]

    if _flash_remaining > 0:
        _flash_remaining = max(0.0, _flash_remaining - dt)
    if _shake_remaining > 0:
        _shake_remaining = max(0.0, _shake_remaining - dt)


def has_active() -> bool:
    return bool(
        _particles
        or _floaters
        or _bolts
        or _flash_remaining > 0
        or _shake_remaining > 0
    )


def trigger_flash(c: Color, strength: float = 0.3, duration: float = 0.25) -> None:
    global _flash_color, _flash_strength, _flash_remaining, _flash_duration
    if strength >= _flash_strength * (
        _flash_remaining / _flash_duration if _flash_duration else 0
    ):
        _flash_color = c
        _flash_strength = strength
    _flash_remaining = max(_flash_remaining, duration)
    _flash_duration = max(_flash_duration, duration)


def trigger_shake(intensity: float = 1.0, duration: float = 0.2) -> None:
    global _shake_intensity, _shake_remaining, _shake_duration
    _shake_intensity = max(_shake_intensity, intensity)
    _shake_remaining = max(_shake_remaining, duration)
    _shake_duration = max(_shake_duration, duration)


def add_particle(
    x: float,
    y: float,
    vx: float,
    vy: float,
    ch: str,
    c: Color,
    life: float = 0.45,
    *,
    gravity: float = 0.0,
    drag: float = 0.0,
) -> None:
    _particles.append(
        Particle(
            x=x,
            y=y,
            vx=vx,
            vy=vy,
            ch=ch,
            color=c,
            life=life,
            gravity=gravity,
            drag=drag,
        )
    )


def add_floating_text(
    x: int, y: int, text: str, c: Color, life: float = 0.8, rise: float = 4.5
) -> None:
    _floaters.append(
        FloatingText(
            x=float(x), y=float(y), text=text, color=c, life=life, rise=rise
        )
    )


def add_bolt(points: Iterable[Tuple[int, int]], c: Color, life: float = 0.22) -> None:
    pts = list(points)
    if pts:
        _bolts.append(Bolt(points=pts, color=c, life=life))


def spawn_hit(
    x: int,
    y: int,
    damage: int,
    *,
    on_player: bool = False,
    bleed: bool = False,
    fatal: bool = False,
) -> None:
    """Damage number, sparks, blood and optional screen impact feedback."""
    damage = max(0, int(damage))
    text_color = color.ui_crimson_bright if on_player else (255, 226, 150)
    if damage > 0:
        add_floating_text(x, y, f"-{damage}", text_color, life=0.85, rise=4.8)
    spark_color = (255, 96, 96) if on_player else (255, 218, 130)
    count = min(16, 5 + damage * 2)
    for _ in range(count):
        angle = random.random() * math.tau
        speed = random.uniform(1.5, 8.5)
        add_particle(
            x + 0.5,
            y + 0.5,
            math.cos(angle) * speed,
            math.sin(angle) * speed,
            random.choice(("*", "+", ".", "'", "/", "\\")),
            _vary(spark_color),
            random.uniform(0.2, 0.48),
            gravity=7.0,
            drag=1.4,
        )
    if bleed:
        spawn_blood(x, y, count=3)
    if on_player:
        trigger_flash(color.ui_crimson, 0.32, 0.28)
        trigger_shake(0.9, 0.22)
    elif fatal:
        trigger_flash((255, 205, 135), 0.2, 0.2)
        trigger_shake(0.45, 0.14)


def spawn_miss(x: int, y: int, *, on_player: bool = False) -> None:
    add_floating_text(
        x, y, "MISS", (160, 190, 220) if not on_player else (255, 160, 160), 0.7, 3.5
    )
    for _ in range(3):
        angle = random.random() * math.tau
        add_particle(
            x + 0.5,
            y + 0.5,
            math.cos(angle) * 3.0,
            math.sin(angle) * 3.0,
            "~",
            (140, 170, 200),
            0.25,
        )


def spawn_blood(x: int, y: int, count: int = 6) -> None:
    for _ in range(count):
        angle = random.random() * math.tau
        speed = random.uniform(1.0, 5.5)
        add_particle(
            x + 0.5,
            y + 0.5,
            math.cos(angle) * speed,
            math.sin(angle) * speed - 1.5,
            random.choice((",", ".", "'", "`")),
            _vary((190, 28, 42)),
            random.uniform(0.35, 0.7),
            gravity=11.0,
            drag=0.8,
        )


def spawn_heal(x: int, y: int, amount: int, *, on_player: bool = True) -> None:
    add_floating_text(x, y, f"+{amount}", color.ui_green, life=0.95, rise=5.0)
    for _ in range(10):
        add_particle(
            x + random.uniform(0.1, 0.9),
            y + random.uniform(0.2, 0.9),
            random.uniform(-1.4, 1.4),
            random.uniform(-6.0, -2.0),
            random.choice(("+", "*", ".", "·")),
            _vary((110, 240, 145)),
            random.uniform(0.45, 0.85),
            gravity=-1.0,
            drag=0.8,
        )
    if on_player:
        trigger_flash((70, 190, 105), 0.16, 0.24)


def spawn_buff(x: int, y: int, c: Color) -> None:
    for _ in range(16):
        angle = random.random() * math.tau
        radius = random.uniform(0.4, 3.5)
        add_particle(
            x + 0.5 + math.cos(angle) * radius * 0.35,
            y + 0.5 + math.sin(angle) * radius * 0.35,
            math.cos(angle) * radius,
            math.sin(angle) * radius - 1.5,
            random.choice(("*", "+", "·", ".")),
            _vary(c),
            random.uniform(0.4, 0.8),
            gravity=-1.5,
            drag=1.0,
        )
    trigger_flash(c, 0.18, 0.25)


def spawn_death(x: int, y: int, base_color: Color, *, is_player: bool = False) -> None:
    count = 26 if is_player else 18
    colors = [base_color, (235, 225, 235), (190, 34, 48)]
    for i in range(count):
        angle = (i / count) * math.tau + random.uniform(-0.2, 0.2)
        speed = random.uniform(2.0, 9.0)
        add_particle(
            x + 0.5,
            y + 0.5,
            math.cos(angle) * speed,
            math.sin(angle) * speed,
            random.choice(("*", "%", "+", ".", "'", "\\", "/")),
            _vary(colors[i % len(colors)]),
            random.uniform(0.35, 0.85),
            gravity=5.0,
            drag=1.2,
        )
    if is_player:
        trigger_flash(color.ui_crimson, 0.65, 0.5)
        trigger_shake(1.5, 0.45)
    else:
        trigger_flash((255, 190, 110), 0.22, 0.22)
        trigger_shake(0.45, 0.14)


def spawn_sparkle(x: int, y: int, c: Color, *, count: int = 10, radius: float = 3.0) -> None:
    for _ in range(count):
        angle = random.random() * math.tau
        speed = random.uniform(0.6, radius)
        add_particle(
            x + 0.5,
            y + 0.5,
            math.cos(angle) * speed,
            math.sin(angle) * speed - 1.0,
            random.choice(("*", "+", ".", "·")),
            _vary(c),
            random.uniform(0.3, 0.7),
            gravity=-1.0,
            drag=1.5,
        )


def spawn_ring(x: int, y: int, radius: float, c: Color, *, count: int = 24) -> None:
    for i in range(count):
        angle = (i / count) * math.tau
        add_particle(
            x + 0.5,
            y + 0.5,
            math.cos(angle) * radius * 1.8,
            math.sin(angle) * radius * 1.8,
            random.choice(("-", "|", "/", "\\", "*", "+")),
            _vary(c),
            0.38,
            drag=2.6,
        )


def spawn_explosion(x: int, y: int, radius: int, c: Color = (255, 130, 50)) -> None:
    spawn_ring(x, y, max(1.0, float(radius)), c, count=26)
    for _ in range(12):
        add_particle(
            x + 0.5 + random.uniform(-radius, radius) * 0.5,
            y + 0.5 + random.uniform(-radius, radius) * 0.5,
            random.uniform(-2.0, 2.0),
            random.uniform(-4.0, -0.5),
            random.choice(("*", "~", "^", ".")),
            _vary(c),
            random.uniform(0.3, 0.65),
            gravity=2.0,
            drag=1.0,
        )
    trigger_flash((255, 140, 60), 0.3, 0.28)
    trigger_shake(0.6, 0.2)


def spawn_confusion(x: int, y: int) -> None:
    c = (190, 110, 255)
    for i in range(14):
        angle = (i / 14) * math.tau
        add_particle(
            x + 0.5 + math.cos(angle) * 0.8,
            y + 0.5 + math.sin(angle) * 0.8,
            -math.sin(angle) * 3.0,
            math.cos(angle) * 3.0 - 0.8,
            random.choice(("?", "~", "*", ".")),
            _vary(c),
            random.uniform(0.45, 0.85),
            drag=1.0,
        )
    trigger_flash(c, 0.18, 0.25)


def spawn_bolt(
    start: Tuple[int, int], end: Tuple[int, int], c: Color = (160, 230, 255)
) -> None:
    points = tcod.los.bresenham(start, end).tolist()
    add_bolt(points, c, life=0.25)
    for x, y in points[1::2]:
        for _ in range(2):
            add_particle(
                x + 0.5,
                y + 0.5,
                random.uniform(-2.5, 2.5),
                random.uniform(-2.5, 2.5),
                random.choice(("*", "+", "·", ".")),
                _vary(c),
                random.uniform(0.2, 0.45),
            )
    trigger_flash(c, 0.45, 0.22)
    trigger_shake(0.7, 0.16)


def spawn_whirlwind(x: int, y: int, c: Color = (255, 224, 140)) -> None:
    for i in range(28):
        angle = (i / 28) * math.tau
        add_particle(
            x + 0.5 + math.cos(angle) * 0.6,
            y + 0.5 + math.sin(angle) * 0.6,
            -math.sin(angle) * 7.0,
            math.cos(angle) * 7.0,
            random.choice(("/", "\\", "-", "|", "*")),
            _vary(c),
            random.uniform(0.3, 0.55),
            drag=2.2,
        )
    trigger_flash((255, 225, 150), 0.22, 0.2)
    trigger_shake(0.5, 0.16)


def _ease_out(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 2


def render_world(console: tcod.console.Console, width: int, height: int) -> None:
    """Render particles, floating text and bolts over the map area."""
    update()

    # Lightning / magic bolts.
    for bolt in _bolts:
        fade = max(0.0, 1.0 - bolt.age / bolt.life)
        fg = _fade(bolt.color, fade)
        points = bolt.points
        for i, (x, y) in enumerate(points):
            if not (0 <= x < width and 0 <= y < height):
                continue
            if i == 0 or i == len(points) - 1:
                glyph = "*"
            else:
                px, py = points[i - 1]
                nx, ny = points[min(i + 1, len(points) - 1)]
                dx, dy = nx - px, ny - py
                if abs(dx) > abs(dy):
                    glyph = "─"
                elif abs(dy) > abs(dx):
                    glyph = "│"
                elif (dx > 0) == (dy > 0):
                    glyph = "\\"
                else:
                    glyph = "/"
            console.print(x, y, glyph, fg=fg)

    # Sparks / particles.
    for p in _particles:
        x = int(round(p.x))
        y = int(round(p.y))
        if not (0 <= x < width and 0 <= y < height):
            continue
        life_ratio = 1.0 - (p.age / p.life if p.life else 1.0)
        console.print(x, y, p.ch, fg=_fade(p.color, life_ratio))

    # Floating combat numbers / labels.
    for f in _floaters:
        progress = f.age / f.life if f.life else 1.0
        ease = _ease_out(progress)
        cx = int(round(f.x - len(f.text) / 2.0))
        cy = int(round(f.y - f.rise * ease))
        if not (0 <= cy < height):
            continue
        cx = max(0, min(width - len(f.text), cx))
        fade = max(0.0, 1.0 - progress)
        fg = _fade(f.color, fade)
        # Soft dark shadow keeps numbers readable over tiles.
        console.print(cx + 1, cy + 1, f.text, fg=(8, 6, 12))
        console.print(cx, cy, f.text, fg=fg)


def apply_screen_fx(console: tcod.console.Console, width: int, height: int) -> None:
    """Apply screen shake and colour flash to the map region (no HUD)."""
    global _flash_remaining
    width = min(width, console.width)
    height = min(height, console.height)
    if width <= 0 or height <= 0:
        return

    # Camera shake by shifting the map region.
    if _shake_remaining > 0 and _shake_duration > 0:
        decay = _shake_remaining / _shake_duration
        amp = max(0, int(round(_shake_intensity * decay)))
        if amp > 0:
            dx = random.randint(-amp, amp)
            dy = random.randint(-amp, amp)
            if dx or dy:
                region = console.rgb[0:width, 0:height].copy()
                console.rgb[0:width, 0:height] = (
                    ord(" "),
                    (0, 0, 0),
                    (0, 0, 0),
                )
                src_x0 = max(0, -dx)
                src_x1 = min(width, width - dx)
                src_y0 = max(0, -dy)
                src_y1 = min(height, height - dy)
                dst_x0 = max(0, dx)
                dst_y0 = max(0, dy)
                if src_x1 > src_x0 and src_y1 > src_y0:
                    console.rgb[
                        dst_x0 : dst_x0 + (src_x1 - src_x0),
                        dst_y0 : dst_y0 + (src_y1 - src_y0),
                    ] = region[src_x0:src_x1, src_y0:src_y1]

    # Colour flash.
    if _flash_remaining > 0 and _flash_duration > 0:
        factor = _flash_strength * (_flash_remaining / _flash_duration)
        if factor > 0:
            factor = min(0.85, factor)
            region = console.rgb[0:width, 0:height]
            flash = np.array(_flash_color, dtype=np.float32)
            fg = region["fg"].astype(np.float32)
            bg = region["bg"].astype(np.float32)
            region["fg"] = np.clip(
                fg * (1.0 - factor) + flash * factor, 0, 255
            ).astype(np.uint8)
            region["bg"] = np.clip(
                bg * (1.0 - factor) + flash * factor, 0, 255
            ).astype(np.uint8)
