"""Daylight model: sun position, outdoor illuminance and illuminance inside the room.

The model is deliberately simple but physically grounded:

* sun position from declination / hour angle for a given latitude and day of year,
* clear-sky direct and diffuse outdoor illuminance, blended with an overcast sky,
* direct sun at a point if the ray towards the sun passes through the window,
* diffuse daylight through the window integrated as a point-to-rectangle form factor
  (sky luminance for rays coming down, ground-reflected luminance for rays coming up),
* a small inter-reflected component and an optional ceiling lamp.

It ignores occlusion by furniture, which is good enough for comparing positions.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from . import room

LATITUDE_DEG = 46.55  # Maribor

GLASS_TRANSMITTANCE = 0.78
GROUND_REFLECTANCE = 0.2
ROOM_REFLECTANCE = 0.5
LAMP_CANDELA = 450.0

_WINDOW_SAMPLES = 8


@dataclass(frozen=True)
class Sun:
    elevation: float  # radians
    azimuth: float  # radians from south, positive towards west

    @property
    def up(self) -> bool:
        return self.elevation > 0

    @property
    def vector(self) -> tuple[float, float, float]:
        """Unit vector from the scene towards the sun (south = -x, west = -y)."""
        ce = math.cos(self.elevation)
        return (-ce * math.cos(self.azimuth), -ce * math.sin(self.azimuth), math.sin(self.elevation))


@dataclass(frozen=True)
class Sky:
    direct_normal: float  # lux on a surface facing the sun
    diffuse_horizontal: float  # lux on a horizontal surface from the sky dome


@dataclass(frozen=True)
class LightAtPoint:
    direct: float
    diffuse: float
    reflected: float
    lamp: float

    @property
    def total(self) -> float:
        return self.direct + self.diffuse + self.reflected + self.lamp

    @property
    def in_sun(self) -> bool:
        return self.direct > 0


def sun_position(day_of_year: int, hour: float, latitude_deg: float = LATITUDE_DEG) -> Sun:
    phi = math.radians(latitude_deg)
    decl = math.radians(23.44) * math.sin(2 * math.pi * (284 + day_of_year) / 365)
    h = math.radians(15.0 * (hour - 12.0))
    sin_e = math.sin(phi) * math.sin(decl) + math.cos(phi) * math.cos(decl) * math.cos(h)
    e = math.asin(max(-1.0, min(1.0, sin_e)))
    cos_e = math.cos(e)
    if cos_e < 1e-6:
        return Sun(e, 0.0)
    cos_a = (sin_e * math.sin(phi) - math.sin(decl)) / (cos_e * math.cos(phi))
    a = math.acos(max(-1.0, min(1.0, cos_a)))
    return Sun(e, a if h > 0 else -a)


def sky_illuminance(sun: Sun, cloud: float = 0.0) -> Sky:
    """Outdoor illuminance; cloud is 0 (clear) .. 1 (overcast)."""
    cloud = max(0.0, min(1.0, cloud))
    deg = math.degrees(sun.elevation)
    if deg <= -6:
        return Sky(0.0, 0.0)
    if deg <= 0:
        return Sky(0.0, 400.0 * (deg + 6) / 6)
    s = math.sin(sun.elevation)
    dn_clear = 100_000.0 * math.exp(-0.2 / max(s, 0.02))
    dh_clear = 1_000.0 + 14_000.0 * s ** 0.6
    dh_overcast = 22_000.0 * s
    direct = dn_clear * (1 - cloud) ** 1.5
    diffuse = (1 - cloud) * dh_clear + cloud * dh_overcast
    return Sky(direct, diffuse)


def _glass_transmittance(cos_incidence: float) -> float:
    if cos_incidence <= 0:
        return 0.0
    return GLASS_TRANSMITTANCE * (1 - (1 - cos_incidence) ** 5)


def sun_hits_point(p: tuple[float, float, float], sun: Sun) -> bool:
    """True if the ray from p towards the sun leaves the room through the window."""
    if not sun.up:
        return False
    sx, sy, sz = sun.vector
    if sx >= -1e-6:
        return False
    t = (room.WALL_X_IN - p[0]) / sx
    if t <= 0:
        return False
    y = p[1] + t * sy
    z = p[2] + t * sz
    return room.WINDOW_Y[0] <= y <= room.WINDOW_Y[1] and room.WINDOW_Z[0] <= z <= room.WINDOW_Z[1]


def _window_diffuse(p: tuple[float, float, float], sky: Sky) -> float:
    if sky.diffuse_horizontal <= 0:
        return 0.0
    l_sky = sky.diffuse_horizontal / math.pi
    l_ground = GROUND_REFLECTANCE * (sky.diffuse_horizontal + 0.5 * sky.direct_normal) / math.pi
    y0, y1 = room.WINDOW_Y
    z0, z1 = room.WINDOW_Z
    dy = (y1 - y0) / _WINDOW_SAMPLES
    dz = (z1 - z0) / _WINDOW_SAMPLES
    da = dy * dz
    wx = room.WALL_X_IN
    total = 0.0
    for i in range(_WINDOW_SAMPLES):
        wy = y0 + (i + 0.5) * dy
        for j in range(_WINDOW_SAMPLES):
            wz = z0 + (j + 0.5) * dz
            rx, ry, rz = p[0] - wx, p[1] - wy, p[2] - wz
            r2 = rx * rx + ry * ry + rz * rz
            if r2 < 1e-6 or rx <= 0:
                continue
            r = math.sqrt(r2)
            cos_w = rx / r
            cos_r = -rz / r
            if cos_r <= 0:
                cos_r = 0.25 * cos_w  # leaves are not perfectly horizontal
            lum = l_sky if rz < 0 else l_ground
            total += lum * _glass_transmittance(cos_w) * cos_w * cos_r * da / r2
    return total


def _reflected(sky: Sky) -> float:
    win_area = (room.WINDOW_Y[1] - room.WINDOW_Y[0]) * (room.WINDOW_Z[1] - room.WINDOW_Z[0])
    w = room.ROOM_X[1] - room.ROOM_X[0]
    d = room.ROOM_Y[1] - room.ROOM_Y[0]
    surfaces = 2 * w * d + 2 * (w + d) * room.ROOM_H
    vertical_out = 0.5 * sky.diffuse_horizontal + 0.15 * sky.direct_normal
    rho = ROOM_REFLECTANCE
    return GLASS_TRANSMITTANCE * win_area * vertical_out * rho / (surfaces * (1 - rho))


def _lamp(p: tuple[float, float, float]) -> float:
    lx, ly, lz = room.LAMP_POS
    rx, ry, rz = p[0] - lx, p[1] - ly, p[2] - lz
    r2 = rx * rx + ry * ry + rz * rz
    cos_r = -rz / math.sqrt(r2)
    return LAMP_CANDELA * max(cos_r, 0.0) / r2


def light_at(p: tuple[float, float, float], sun: Sun, sky: Sky, lamp_on: bool = False) -> LightAtPoint:
    direct = 0.0
    if sky.direct_normal > 0 and sun_hits_point(p, sun):
        cos_i = -sun.vector[0]
        direct = sky.direct_normal * max(sun.vector[2], 0.0) * _glass_transmittance(cos_i)
    return LightAtPoint(
        direct=direct,
        diffuse=_window_diffuse(p, sky),
        reflected=_reflected(sky),
        lamp=_lamp(p) if lamp_on else 0.0,
    )


@dataclass(frozen=True)
class DayProfile:
    hours: list[float]
    lux: list[float]
    in_sun: list[bool]
    direct_hours: float
    indirect_hours: float
    night_hours: float
    mean_day_lux: float
    lux_hours: float  # integral of lux over the day, in lux·h

    @property
    def dli(self) -> float:
        """Daily light integral in mol/m²/day (sunlight conversion ≈ 0.0185 µmol/s/m² per lux)."""
        return self.lux_hours * 3600 * 0.0185 / 1e6


def day_profile(p: tuple[float, float, float], day_of_year: int, cloud: float = 0.0,
                lamp_hours: tuple[float, float] | None = None, step: float = 0.25) -> DayProfile:
    hours, lux, sun_flags = [], [], []
    direct_h = daylight_h = 0.0
    day_lux_sum = 0.0
    n = int(round(24 / step))
    for k in range(n + 1):
        h = k * step
        sun = sun_position(day_of_year, h)
        sky = sky_illuminance(sun, cloud)
        lamp_on = lamp_hours is not None and lamp_hours[0] <= h < lamp_hours[1]
        res = light_at(p, sun, sky, lamp_on)
        hours.append(h)
        lux.append(res.total)
        sun_flags.append(res.in_sun)
        if k < n:
            if sun.up:
                daylight_h += step
                day_lux_sum += res.total * step
            if res.in_sun:
                direct_h += step
    lux_hours = sum(v * step for v in lux[:-1])
    return DayProfile(
        hours=hours,
        lux=lux,
        in_sun=sun_flags,
        direct_hours=direct_h,
        indirect_hours=max(daylight_h - direct_h, 0.0),
        night_hours=24.0 - daylight_h,
        mean_day_lux=day_lux_sum / daylight_h if daylight_h else 0.0,
        lux_hours=lux_hours,
    )


def beam_geometry(sun: Sun) -> tuple[list[list[float]], list[list[float]]] | None:
    """Window-to-surface light shaft and the sunlit patch on the floor.

    Returns (shaft corner pairs, floor patch polygon) or None if no sun enters.
    """
    if not sun.up:
        return None
    sx, sy, sz = sun.vector
    if sx >= -1e-3:
        return None
    dx, dy, dz = -sx, -sy, -sz
    x_in = room.WALL_X_IN + 0.01
    corners = [
        (x_in, room.WINDOW_Y[0], room.WINDOW_Z[0]),
        (x_in, room.WINDOW_Y[1], room.WINDOW_Z[0]),
        (x_in, room.WINDOW_Y[1], room.WINDOW_Z[1]),
        (x_in, room.WINDOW_Y[0], room.WINDOW_Z[1]),
    ]
    ends = []
    for px, py, pz in corners:
        ts = [-pz / dz, (room.ROOM_X[1] - px) / dx]
        if dy > 1e-6:
            ts.append((room.BACK_Y_IN - py) / dy)
        elif dy < -1e-6:
            ts.append((room.ROOM_Y[0] - py) / dy)
        t = min(t for t in ts if t > 0)
        ends.append((px + t * dx, py + t * dy, pz + t * dz))
    shaft = [[*c, *e] for c, e in zip(corners, ends)]
    floor = []
    for px, py, pz in corners:
        t = -pz / dz
        floor.append((px + t * dx, py + t * dy))
    patch = _clip_polygon(floor, room.WALL_X_IN, room.ROOM_X[1], room.ROOM_Y[0], room.BACK_Y_IN)
    return shaft, [[x, y] for x, y in patch]


def _clip_polygon(poly, x0, x1, y0, y1):
    def clip(points, inside, intersect):
        out = []
        for i, cur in enumerate(points):
            prev = points[i - 1]
            if inside(cur):
                if not inside(prev):
                    out.append(intersect(prev, cur))
                out.append(cur)
            elif inside(prev):
                out.append(intersect(prev, cur))
        return out

    def ix(a, b, x):
        t = (x - a[0]) / (b[0] - a[0])
        return (x, a[1] + t * (b[1] - a[1]))

    def iy(a, b, y):
        t = (y - a[1]) / (b[1] - a[1])
        return (a[0] + t * (b[0] - a[0]), y)

    pts = list(poly)
    for inside, inter in (
        (lambda p: p[0] >= x0, lambda a, b: ix(a, b, x0)),
        (lambda p: p[0] <= x1, lambda a, b: ix(a, b, x1)),
        (lambda p: p[1] >= y0, lambda a, b: iy(a, b, y0)),
        (lambda p: p[1] <= y1, lambda a, b: iy(a, b, y1)),
    ):
        if not pts:
            break
        pts = clip(pts, inside, inter)
    return pts
