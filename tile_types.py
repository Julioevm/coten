from typing import Tuple

import numpy as np  # type: ignore

# Tile graphics structured type compatible with Console.tiles_rgb.
graphic_dt = np.dtype(
    [
        ("ch", np.int32),  # Unicode codepoint.
        ("fg", "3B"),  # 3 unsigned bytes, for RGB colors.
        ("bg", "3B"),
    ]
)

# Tile struct used for statically defined tile data.
tile_dt = np.dtype(
    [
        ("walkable", bool),  # True if this tile can be walked over.
        ("transparent", bool),  # True if this tile doesn't block FOV.
        ("dark", graphic_dt),  # Graphics for when this tile is not in FOV.
        ("light", graphic_dt),  # Graphics for when the tile is in FOV.
    ]
)


def new_tile(
    *,  # Enforce the use of keywords, so that parameter order doesn't matter.
    walkable: int,
    transparent: int,
    dark: Tuple[int, Tuple[int, int, int], Tuple[int, int, int]],
    light: Tuple[int, Tuple[int, int, int], Tuple[int, int, int]],
) -> np.ndarray:
    """Helper function for defining individual tile types"""
    return np.array((walkable, transparent, dark, light), dtype=tile_dt)


# SHROUD represents unexplored, unseen tiles. Keep it nearly black so the
# explored map stands out with a strong silhouette.
SHROUD = np.array((ord(" "), (255, 255, 255), (4, 4, 9)), dtype=graphic_dt)

unknown = new_tile(
    walkable=False,
    transparent=False,
    dark=(ord("?"), (92, 88, 128), (14, 13, 24)),
    light=(ord("?"), (188, 182, 232), (40, 38, 68)),
)
floor = new_tile(
    walkable=True,
    transparent=True,
    dark=(ord("·"), (66, 68, 102), (14, 14, 26)),
    light=(ord("·"), (152, 160, 214), (42, 44, 80)),
)
wall = new_tile(
    walkable=False,
    transparent=False,
    dark=(ord("#"), (56, 52, 86), (10, 10, 18)),
    light=(ord("#"), (136, 128, 188), (29, 29, 56)),
)
arch = new_tile(
    walkable=True,
    transparent=True,
    dark=(ord("π"), (74, 66, 110), (10, 10, 18)),
    light=(ord("π"), (176, 154, 226), (29, 29, 56)),
)
pillar = new_tile(
    walkable=False,
    transparent=False,
    dark=(ord("O"), (74, 68, 108), (14, 14, 26)),
    light=(ord("O"), (186, 176, 232), (42, 44, 80)),
)
fence = new_tile(
    walkable=False,
    transparent=True,
    dark=(ord("#"), (94, 74, 54), (14, 14, 26)),
    light=(ord("#"), (208, 166, 114), (42, 44, 80)),
)
closed_door = new_tile(
    walkable=False,
    transparent=False,
    dark=(ord("+"), (148, 110, 64), (20, 16, 20)),
    light=(ord("+"), (255, 206, 118), (58, 44, 34)),
)
open_door = new_tile(
    walkable=True,
    transparent=True,
    dark=(ord("-"), (110, 84, 54), (14, 14, 26)),
    light=(ord("-"), (216, 174, 104), (42, 44, 80)),
)
down_stairs = new_tile(
    walkable=True,
    transparent=True,
    dark=(ord(">"), (152, 132, 72), (14, 14, 26)),
    light=(ord(">"), (255, 226, 124), (42, 44, 80)),
)
up_stairs = new_tile(
    walkable=True,
    transparent=True,
    dark=(ord("<"), (80, 150, 160), (14, 14, 26)),
    light=(ord("<"), (140, 245, 255), (42, 44, 80)),
)
dirt_floor = new_tile(
    walkable=True,
    transparent=True,
    dark=(ord(","), (112, 94, 52), (28, 22, 12)),
    light=(ord(","), (226, 196, 104), (74, 62, 30)),
)
cave_wall = new_tile(
    walkable=False,
    transparent=False,
    dark=(ord("#"), (80, 66, 38), (22, 18, 10)),
    light=(ord("#"), (186, 160, 94), (58, 48, 22)),
)
cave_down_stairs = new_tile(
    walkable=True,
    transparent=True,
    dark=(ord(">"), (152, 132, 72), (28, 22, 12)),
    light=(ord(">"), (255, 226, 124), (74, 62, 30)),
)
cave_up_stairs = new_tile(
    walkable=True,
    transparent=True,
    dark=(ord("<"), (80, 150, 160), (28, 22, 12)),
    light=(ord("<"), (140, 245, 255), (74, 62, 30)),
)
red = new_tile(
    walkable=True,
    transparent=True,
    dark=(ord("·"), (128, 50, 72), (30, 10, 18)),
    light=(ord("·"), (255, 132, 152), (88, 26, 42)),
)
blue = new_tile(
    walkable=False,
    transparent=True,
    dark=(ord("X"), (80, 90, 140), (16, 18, 40)),
    light=(ord("X"), (176, 206, 255), (36, 44, 96)),
)


stair_tiles = [down_stairs, up_stairs, cave_down_stairs, cave_up_stairs]

door_tiles = [closed_door, open_door]
