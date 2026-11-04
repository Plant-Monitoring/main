"""Room geometry shared by the light model and the 3D scene.

Coordinates are metres, z is up. The window is in the left wall (x = WALL_X_IN)
and faces south, so the sun shines in from the -x side.
"""

from dataclasses import dataclass

ROOM_X = (-2.5, 2.5)
ROOM_Y = (-2.0, 2.0)
ROOM_H = 2.7
WALL_T = 0.1

WALL_X_IN = ROOM_X[0] + WALL_T / 2
BACK_Y_IN = ROOM_Y[1] - WALL_T / 2

WINDOW_Y = (-0.4, 1.0)
WINDOW_Z = (0.85, 2.05)

SILL_DEPTH = 0.32
SILL_TOP = WINDOW_Z[0]

TABLE_CENTER = (-0.9, 0.3)
TABLE_SIZE = (1.0, 0.6)
TABLE_TOP = 0.45

LAMP_POS = (0.4, 0.0, ROOM_H - 0.05)

PLANT_LIMIT_X = (WALL_X_IN + 0.12, ROOM_X[1] - 0.2)
PLANT_LIMIT_Y = (ROOM_Y[0] + 0.2, BACK_Y_IN - 0.15)


@dataclass(frozen=True)
class Rect:
    x0: float
    x1: float
    y0: float
    y1: float

    def contains(self, x: float, y: float) -> bool:
        return self.x0 <= x <= self.x1 and self.y0 <= y <= self.y1


TABLE_RECT = Rect(
    TABLE_CENTER[0] - TABLE_SIZE[0] / 2,
    TABLE_CENTER[0] + TABLE_SIZE[0] / 2,
    TABLE_CENTER[1] - TABLE_SIZE[1] / 2,
    TABLE_CENTER[1] + TABLE_SIZE[1] / 2,
)
SILL_RECT = Rect(WALL_X_IN, WALL_X_IN + SILL_DEPTH, WINDOW_Y[0], WINDOW_Y[1])


def clamp(v: float, lo: float, hi: float) -> float:
    return lo if v < lo else hi if v > hi else v


def support_height(x: float, y: float) -> float:
    """Height of the surface a pot placed at (x, y) would stand on."""
    if SILL_RECT.contains(x, y):
        return SILL_TOP
    if TABLE_RECT.contains(x, y):
        return TABLE_TOP
    return 0.0


def surface_name(x: float, y: float) -> str:
    if SILL_RECT.contains(x, y):
        return "windowsill"
    if TABLE_RECT.contains(x, y):
        return "table"
    return "floor"


def snap_to_room(x: float, y: float) -> tuple[float, float, float]:
    x = clamp(x, *PLANT_LIMIT_X)
    y = clamp(y, *PLANT_LIMIT_Y)
    return x, y, support_height(x, y)


def drag_constraints() -> str:
    """Three.js-side constraint expressions (evaluated by NiceGUI on every drag event).

    Only the letters x, y, z may appear, numbers and operators: NiceGUI substitutes
    every x/y/z character with the current coordinate.
    """
    def f(v: float) -> str:
        return f"{v:.3f}"

    lx0, lx1 = PLANT_LIMIT_X
    ly0, ly1 = PLANT_LIMIT_Y
    s, t = SILL_RECT, TABLE_RECT
    cx = f"x = (x < {f(lx0)} ? {f(lx0)} : (x > {f(lx1)} ? {f(lx1)} : x))"
    cy = f"y = (y < {f(ly0)} ? {f(ly0)} : (y > {f(ly1)} ? {f(ly1)} : y))"
    on_sill = f"(x <= {f(s.x1)} && y >= {f(s.y0)} && y <= {f(s.y1)})"
    on_table = f"(x >= {f(t.x0)} && x <= {f(t.x1)} && y >= {f(t.y0)} && y <= {f(t.y1)})"
    cz = f"z = ({on_sill} ? {f(SILL_TOP)} : ({on_table} ? {f(TABLE_TOP)} : 0))"
    return ", ".join([cx, cy, cz])
