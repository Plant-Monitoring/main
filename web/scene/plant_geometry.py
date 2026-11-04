"""Procedural plant geometry (pure Python, no NiceGUI dependency).

Coordinates are relative to the soil surface centre, metres, z up.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field

GOLDEN = math.pi * (3 - math.sqrt(5))

FLOWER_COLORS = {
    "calibrachoa": "#d14fa0", "geranium": "#e2404f", "african violet": "#8a5cd6", "pansy": "#7b56d9",
    "primrose": "#f2d14b", "begonia": "#f06b7c", "marigold": "#f4a12a", "rose": "#d8314a",
    "lavender": "#9a86e0", "anthurium": "#d63a3a", "orchid": "#e6a1d8", "peace lily": "#f4f4ee",
    "cyclamen": "#e85a9b", "sunflower": "#f6c533", "bromeliad": "#ef5a3c",
}

LEAF_COLORS = {
    "green": "#3f8f47", "yellow": "#c4b23d", "brown": "#8d5e2f", "pale": "#a7c48c", "black": "#2f3326",
}


@dataclass
class PlantGeometry:
    leaf_vertices: list[list[float]] = field(default_factory=list)
    leaf_faces: list[list[int]] = field(default_factory=list)
    flower_vertices: list[list[float]] = field(default_factory=list)
    flower_faces: list[list[int]] = field(default_factory=list)
    stems: list[tuple[list[float], list[float], list[float], float]] = field(default_factory=list)
    flower_color: str | None = None
    nominal_height: float = 0.3  # metres


def _leaf(geo: PlantGeometry, base, yaw, pitch, length, width, droop, cup, nu=7, nv=2):
    cy, sy = math.cos(yaw), math.sin(yaw)
    cp, sp = math.cos(pitch), math.sin(pitch)
    fwd = (cp * cy, cp * sy, sp)
    side = (-sy, cy, 0.0)
    nrm = (-sp * cy, -sp * sy, cp)
    start = len(geo.leaf_vertices)
    cols = 2 * nv + 1
    for i in range(nu + 1):
        u = i / nu
        half = width * 0.5 * (math.sin(math.pi * min(u * 1.08, 1.0)) ** 0.75)
        for j in range(cols):
            v = (j - nv) / nv
            a = u * length
            b = v * half
            c = cup * width * v * v - 0.02 * length * (1 - abs(v))
            p = [base[k] + a * fwd[k] + b * side[k] + c * nrm[k] for k in range(3)]
            p[2] -= droop * length * u * u
            geo.leaf_vertices.append([round(q, 4) for q in p])
    for i in range(nu):
        for j in range(cols - 1):
            a = start + i * cols + j
            b = a + cols
            geo.leaf_faces.append([a, b, a + 1])
            geo.leaf_faces.append([a + 1, b, b + 1])


def _flower(geo: PlantGeometry, center, radius, petals=5):
    start = len(geo.flower_vertices)
    geo.flower_vertices.append([round(c, 4) for c in (center[0], center[1], center[2] - radius * 0.25)])
    ring = petals * 4
    for k in range(ring):
        ang = 2 * math.pi * k / ring
        r = radius * (0.55 + 0.45 * abs(math.cos(petals * ang / 2)))
        geo.flower_vertices.append([round(center[0] + r * math.cos(ang), 4),
                                    round(center[1] + r * math.sin(ang), 4),
                                    round(center[2], 4)])
    for k in range(ring):
        geo.flower_faces.append([start, start + 1 + k, start + 1 + (k + 1) % ring])


def build(species_name: str, form: str, pot_radius: float = 0.11) -> PlantGeometry:
    rng = random.Random(species_name)
    geo = PlantGeometry()
    name = species_name.lower()
    geo.flower_color = next((c for k, c in FLOWER_COLORS.items() if k in name), None)

    if form == "upright":
        n = 8
        for i in range(n):
            yaw = i * GOLDEN
            r = pot_radius * 0.35 * rng.uniform(0.2, 1.0)
            base = (r * math.cos(yaw), r * math.sin(yaw), 0.0)
            _leaf(geo, base, yaw, math.radians(rng.uniform(72, 86)), rng.uniform(0.32, 0.46),
                  rng.uniform(0.045, 0.06), 0.03, 0.15, nu=8)
        geo.nominal_height = 0.45
    elif form == "arching":
        n = 18
        for i in range(n):
            yaw = i * GOLDEN
            base = (0.01 * math.cos(yaw), 0.01 * math.sin(yaw), 0.01)
            _leaf(geo, base, yaw, math.radians(rng.uniform(45, 70)), rng.uniform(0.24, 0.34),
                  rng.uniform(0.022, 0.03), 0.95, 0.2, nu=9, nv=1)
        geo.nominal_height = 0.2
    elif form == "bushy":
        n = 70
        dome_r, dome_h = pot_radius * 1.55, 0.17
        for i in range(n):
            t = (i + 0.5) / n
            yaw = i * GOLDEN
            elev = math.asin(1 - t) * 0.95
            r = dome_r * math.cos(elev) * rng.uniform(0.75, 1.0)
            z = 0.03 + dome_h * math.sin(elev) * rng.uniform(0.85, 1.0)
            tip = (r * math.cos(yaw), r * math.sin(yaw), z)
            if i % 9 == 0:
                mid = (tip[0] * 0.35, tip[1] * 0.35, z * 0.75)
                geo.stems.append(([0.0, 0.0, 0.0], list(mid), list(tip), 0.004))
            _leaf(geo, tip, yaw + rng.uniform(-0.6, 0.6), math.radians(rng.uniform(5, 40)),
                  rng.uniform(0.045, 0.06), rng.uniform(0.024, 0.032), 0.15, 0.1, nu=4, nv=1)
        if geo.flower_color:
            for i in range(26):
                yaw = i * GOLDEN * 1.7 + 0.3
                elev = math.radians(rng.uniform(15, 80))
                r = dome_r * 1.02 * math.cos(elev)
                z = 0.04 + dome_h * 1.05 * math.sin(elev)
                _flower(geo, (r * math.cos(yaw), r * math.sin(yaw), z), rng.uniform(0.022, 0.03))
        geo.nominal_height = 0.2
    else:  # broad
        n = 10
        for i in range(n):
            yaw = i * GOLDEN
            h = 0.05 + 0.2 * (1 - i / n) * rng.uniform(0.8, 1.0)
            reach = pot_radius * rng.uniform(0.4, 0.9)
            base = (reach * math.cos(yaw), reach * math.sin(yaw), h)
            geo.stems.append(([0.0, 0.0, 0.0], [base[0] * 0.2, base[1] * 0.2, h * 0.7], list(base), 0.005))
            length = rng.uniform(0.17, 0.24)
            _leaf(geo, base, yaw, math.radians(rng.uniform(20, 45)), length, length * 0.55, 0.45, 0.12, nu=8)
        if geo.flower_color:
            for i in range(3):
                yaw = i * 2.1
                top = (0.03 * math.cos(yaw), 0.03 * math.sin(yaw), 0.34)
                geo.stems.append(([0.0, 0.0, 0.0], [top[0], top[1], 0.18], list(top), 0.004))
                _flower(geo, top, 0.035, petals=1)
        geo.nominal_height = 0.32
    return geo


def mix(c1: str, c2: str, t: float) -> str:
    t = max(0.0, min(1.0, t))
    a = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(a, b))


def leaf_color(condition: float, color_name: str | None = None) -> str:
    """Leaf colour from a 0..100 condition score, or from a predicted colour class."""
    if color_name and color_name != "green":
        return LEAF_COLORS.get(color_name, LEAF_COLORS["green"])
    if condition >= 70:
        return LEAF_COLORS["green"]
    if condition >= 40:
        return mix(LEAF_COLORS["yellow"], LEAF_COLORS["green"], (condition - 40) / 30)
    return mix(LEAF_COLORS["brown"], LEAF_COLORS["yellow"], condition / 40)


def soil_color(moisture: float) -> str:
    return mix("#9a7651", "#3a271a", moisture / 100)
