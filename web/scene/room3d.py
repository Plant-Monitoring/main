"""The interactive 3D room: furniture, daylight, the plant and its watering system."""

from __future__ import annotations

import math
import random
from typing import Callable

from nicegui import ui

from ..core import lighting, room
from ..core.state import Simulation
from . import plant_geometry as pg
from .components import SCENE_JS, LightRig, Mesh

EDGE = "#9cc0e4"
FLOOR = "#4a525d"
WALL = "#5a6472"
WOOD = "#6b625a"
FABRIC = "#56637a"

POT_HEIGHT = 0.175
SOIL_Z = 0.16
TANK_POS = (0.19, -0.11)
TANK_H = 0.22

CAMERAS = {
    "Overview": ((0.45, -1.45, 1.3), (-1.25, 0.4, 0.68)),
    "Room": ((2.9, -3.6, 2.9), (-0.4, 0.4, 0.5)),
    "Plant": None,  # computed from the plant position
    "Window": ((1.6, 0.4, 1.5), (-2.4, 0.3, 1.2)),
    "Top": ((0.0, -0.01, 6.5), (0.0, 0.0, 0.0)),
}


def _sky_color(elev_deg: float, cloud: float) -> str:
    if elev_deg < -6:
        return "#0b1220"
    if elev_deg < 3:
        return pg.mix("#1d2a44", "#e59a5c", (elev_deg + 6) / 9)
    clear = pg.mix("#86b6e6", "#4f93d9", min(elev_deg / 40, 1))
    return pg.mix(clear, "#9aa6b2", cloud)


LUX_LEGEND = [(30, "#4059d9"), (300, "#1fa39a"), (3000, "#9cd645"), (30000, "#ffe066")]


def _lux_color(lux: float) -> list[float]:
    t = max(0.0, min(1.0, (math.log10(max(lux, 1.0)) - 1.5) / 3.0))
    stops = [(0.0, (0.25, 0.35, 0.85)), (1 / 3, (0.12, 0.64, 0.6)), (2 / 3, (0.61, 0.84, 0.27)), (1.0, (1.0, 0.88, 0.4))]
    for (t0, c0), (t1, c1) in zip(stops, stops[1:]):
        if t <= t1:
            k = (t - t0) / (t1 - t0)
            return [c0[i] + (c1[i] - c0[i]) * k for i in range(3)]
    return list(stops[-1][1])


class RoomScene:
    def __init__(self, sim: Simulation, on_plant_moved: Callable[[], None]):
        self.sim = sim
        self.on_plant_moved = on_plant_moved
        self._rng = random.Random(3)
        self._water_t = -1.0
        self._preview: tuple[float, str] | None = None
        self._condition = 100.0
        self._setup_pending = False

        ui.add_head_html(SCENE_JS)
        self.scene = ui.scene(
            background_color="#0d1218",
            grid=False,
            camera=ui.scene.perspective_camera(fov=50, near=0.05, far=60),
            on_drag_end=self._dragged,
            on_click=self._clicked,
            click_events=["dblclick"],
            drag_constraints=room.drag_constraints(),
            fps=30,
        ).classes("w-full h-full")

        with self.scene:
            self.rig = LightRig(self._rig_state())
            self._build_room()
            self._build_daylight()
            self.markers = self.scene.group()
            self.lightmap = self.scene.point_cloud([[0, 0, 0]], [[0, 0, 0]], point_size=0.22).visible(False)
            self._build_plant()
        self.set_camera("Overview", duration=0)
        self.scene.on("init", lambda: self.schedule_setup())

    # ------------------------------------------------------------------ building
    def _box(self, size, center, color, edges=True, opacity=1.0, name=None):
        w, d, h = size
        box = self.scene.box(w, d, h).move(*center).material(color, opacity)
        if name:
            box.with_name(name)
        if edges:
            self.scene.box(w, d, h, wireframe=True).move(*center).material(EDGE, 0.22)
        return box

    def _box_span(self, x0, x1, y0, y1, z0, z1, color, **kw):
        return self._box((x1 - x0, y1 - y0, z1 - z0), ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), color, **kw)

    def _build_room(self):
        X0, X1 = room.ROOM_X
        Y0, Y1 = room.ROOM_Y
        H, T = room.ROOM_H, room.WALL_T
        wy0, wy1 = room.WINDOW_Y
        wz0, wz1 = room.WINDOW_Z
        wx = X0 + T / 2

        self._box_span(X0, X1, Y0, Y1, -0.05, 0.0, FLOOR, name="floor")
        self._box_span(X0, X1, Y1 - T, Y1, 0, H, WALL, name="wall")
        for y0, y1, z0, z1 in ((Y0, Y1 - T, 0, wz0), (Y0, Y1 - T, wz1, H), (Y0, wy0, wz0, wz1), (wy1, Y1 - T, wz0, wz1)):
            self._box_span(X0, X0 + T, y0, y1, z0, z1, WALL, name="wall")

        sky = self.scene.plane(4.5, 3.2).move(X0 - 1.6, (wy0 + wy1) / 2, 1.4).rotate(0, math.pi / 2, 0)
        self.sky = sky.material("#86b6e6", 1.0, side="both")

        self.scene.box(0.01, wy1 - wy0, wz1 - wz0).move(wx, (wy0 + wy1) / 2, (wz0 + wz1) / 2).material("#a9d1ff", 0.1)
        for y0, y1, z0, z1 in ((wy0 - 0.03, wy1 + 0.03, wz0 - 0.03, wz0), (wy0 - 0.03, wy1 + 0.03, wz1, wz1 + 0.03),
                               (wy0 - 0.03, wy0, wz0, wz1), (wy1, wy1 + 0.03, wz0, wz1),
                               ((wy0 + wy1) / 2 - 0.015, (wy0 + wy1) / 2 + 0.015, wz0, wz1)):
            self._box_span(wx - 0.03, wx + 0.03, y0, y1, z0, z1, "#cfd6de", edges=False)
        s = room.SILL_RECT
        self._box_span(s.x0, s.x1, s.y0 - 0.05, s.y1 + 0.05, room.SILL_TOP - 0.03, room.SILL_TOP, "#5d6670", name="sill")
        self._box_span(room.WALL_X_IN + 0.02, room.WALL_X_IN + 0.1, -0.3, 0.9, 0.15, 0.68, "#6b7684", name="radiator")

        t = room.TABLE_RECT
        self._box_span(t.x0, t.x1, t.y0, t.y1, room.TABLE_TOP - 0.04, room.TABLE_TOP, WOOD, name="table")
        for lx in (t.x0 + 0.05, t.x1 - 0.05):
            for ly in (t.y0 + 0.05, t.y1 - 0.05):
                self._box_span(lx - 0.02, lx + 0.02, ly - 0.02, ly + 0.02, 0, room.TABLE_TOP - 0.04, WOOD, edges=False)
        self.scene.plane(2.2, 1.6).move(t.x0 + 0.5, t.y0 + 0.3, 0.003).material("#3a3446", 1.0, side="both")

        self._box_span(0.1, 2.3, 1.15, Y1 - T, 0, 0.42, FABRIC, name="sofa")
        self._box_span(0.1, 2.3, 1.7, Y1 - T, 0.42, 0.9, FABRIC, name="sofa")
        for ax in (0.1, 2.1):
            self._box_span(ax, ax + 0.2, 1.15, Y1 - T, 0.42, 0.62, FABRIC, name="sofa")
        for cx in (0.65, 1.75):
            self._box_span(cx - 0.45, cx + 0.45, 1.25, 1.68, 0.42, 0.52, "#566173", edges=False)

        bx0, bx1, by0, by1 = -2.3, -1.45, 1.6, Y1 - T
        self._box_span(bx0, bx0 + 0.03, by0, by1, 0, 2.0, WOOD, name="shelf")
        self._box_span(bx1 - 0.03, bx1, by0, by1, 0, 2.0, WOOD, name="shelf")
        rng = random.Random(11)
        book_colors = ["#7a5a4a", "#4f6a7d", "#8b7a5a", "#5d7a62", "#6e5a7d", "#9a6b55"]
        for level in range(5):
            z = 0.05 + level * 0.4
            self._box_span(bx0, bx1, by0, by1, z - 0.025, z, WOOD, edges=False, name="shelf")
            if level == 4:
                break
            x = bx0 + 0.05
            while x < bx1 - 0.1:
                w = rng.uniform(0.025, 0.05)
                h = rng.uniform(0.2, 0.3)
                self._box_span(x, x + w, by0 + 0.04, by1 - 0.02, z, z + h, rng.choice(book_colors), edges=False)
                x += w + 0.004

        lx, ly, lz = room.LAMP_POS
        self.scene.cylinder(0.12, 0.2, 0.12, 24).move(lx, ly, lz - 0.08).rotate(math.pi / 2, 0, 0).material("#444b55")
        self.lamp_bulb = self.scene.sphere(0.06).move(lx, ly, lz - 0.14).material("#6b6f75")

    def _build_daylight(self):
        dummy_v = [[0, 0, 0], [0.01, 0, 0], [0, 0.01, 0]]
        self.shaft = Mesh(dummy_v, [[0, 1, 2]], depth_write=False).material("#ffd27a", 0.08, side="both").visible(False)
        self.patch = Mesh(dummy_v, [[0, 1, 2]], depth_write=False).material("#ffe2a0", 0.2, side="both").visible(False)

    def _build_plant(self):
        s = self.sim.state
        self.plant = self.scene.group().move(s.x, s.y, s.z).draggable().with_name("plant")
        with self.plant:
            profile = [[0, 0], [0.075, 0], [0.082, 0.012], [0.105, POT_HEIGHT - 0.022], [0.118, POT_HEIGHT - 0.02],
                       [0.118, POT_HEIGHT], [0.108, POT_HEIGHT], [0.1, SOIL_Z - 0.01]]
            self.scene.lathe(profile, 40).rotate(math.pi / 2, 0, 0).material("#b4643f", 1.0, side="both")
            self.scene.lathe(profile, 40, wireframe=True).rotate(math.pi / 2, 0, 0).material(EDGE, 0.12)
            self.soil = self.scene.cylinder(0.101, 0.101, 0.012, 32).move(0, 0, SOIL_Z) \
                .rotate(math.pi / 2, 0, 0).material(pg.soil_color(s.moisture))
            self.scene.box(0.012, 0.03, 0.07).move(-0.045, 0.055, SOIL_Z + 0.02).material("#23272e")
            self.led = self.scene.sphere(0.006, 12, 8).move(-0.045, 0.055, SOIL_Z + 0.058).material("#3ddc84")

            tx, ty = TANK_POS
            self.scene.cylinder(0.055, 0.055, TANK_H, 32).move(tx, ty, TANK_H / 2) \
                .rotate(math.pi / 2, 0, 0).material("#cfe6ff", 0.18, side="both")
            self.scene.cylinder(0.058, 0.058, 0.015, 32).move(tx, ty, TANK_H + 0.007) \
                .rotate(math.pi / 2, 0, 0).material("#5f6b78")
            self.water_level = self.scene.cylinder(0.05, 0.05, 1.0, 32).rotate(math.pi / 2, 0, 0)
            self.scene.quadratic_bezier_tube([tx, ty, TANK_H + 0.01], [tx - 0.02, ty + 0.02, TANK_H + 0.12],
                                             [0.06, -0.03, POT_HEIGHT + 0.03], 24, 0.006, 8).material("#9fb4c8")
            self.foliage = self.scene.group().move(0, 0, SOIL_Z)
            self.droplets = self.scene.point_cloud([[0, 0, 0]], None, point_size=0.018) \
                .material("#7cc4ff", 0.9).visible(False)
        self._build_foliage()
        self.update_reservoir()

    def _build_foliage(self):
        for child in list(self.foliage.children):
            child.delete()
        geo = pg.build(self.sim.state.species, self.sim.species.form)
        self._nominal_height = geo.nominal_height
        with self.scene, self.foliage:
            self.leaves = Mesh(geo.leaf_vertices, geo.leaf_faces, shininess=30).material("#3f8f47", 1.0, side="both")
            for start, mid, end, r in geo.stems:
                self.scene.quadratic_bezier_tube(start, mid, end, 12, r, 5).material("#4f7a3a")
            self.flowers = None
            if geo.flower_vertices:
                self.flowers = Mesh(geo.flower_vertices, geo.flower_faces, shininess=10) \
                    .material(geo.flower_color, 1.0, side="both")
        self.update_foliage()
        self.schedule_setup()

    # ------------------------------------------------------------------ updates
    def schedule_setup(self, delay: float = 0.8):
        if self._setup_pending:
            return
        self._setup_pending = True

        def run():
            self._setup_pending = False
            ui.run_javascript(f"plantSceneSetup({self.scene.id}, 0.8)")

        ui.timer(delay, run, once=True)

    def _rig_state(self) -> dict:
        sim = self.sim
        sun = sim.sun()
        sky = lighting.sky_illuminance(sun, sim.state.cloud)
        elev = math.degrees(sun.elevation)
        warm = pg.mix("#ff9d5c", "#fff4e0", min(max(elev, 0) / 25, 1))
        lamp_on = sim.state.lamp_on and (sim.hour >= 17 or sim.hour < 6)
        sun_i = 3.2 * min(sky.direct_normal / 60000, 1.2) if sun.up else 0.0
        return {
            "target": [-0.6, 0.3, 0.4],
            "sun_dir": list(sun.vector),
            "sun_intensity": sun_i,
            "sun_color": warm,
            "sky_intensity": 0.3 + 1.6 * min(sky.diffuse_horizontal / 12000, 1.0),
            "sky_color": _sky_color(elev, sim.state.cloud),
            "lamp_pos": list(room.LAMP_POS[:2]) + [room.LAMP_POS[2] - 0.25],
            "lamp_intensity": 4.0 if lamp_on else 0.0,
        }

    def update_lighting(self):
        sim = self.sim
        state = self._rig_state()
        self.rig.set_state(state)
        self.sky.material(state["sky_color"], 1.0, side="both")
        self.lamp_bulb.material("#fff1c4" if state["lamp_intensity"] > 0 else "#6b6f75")
        sun = sim.sun()
        sky = lighting.sky_illuminance(sun, sim.state.cloud)
        beam = lighting.beam_geometry(sun) if sky.direct_normal > 500 else None
        if beam is None:
            self.shaft.visible(False)
            self.patch.visible(False)
        else:
            shaft, patch = beam
            verts = [c[:3] for c in shaft] + [c[3:] for c in shaft]
            faces = []
            for i in range(4):
                j = (i + 1) % 4
                faces += [[i, j, 4 + j], [i, 4 + j, 4 + i]]
            strength = min(sky.direct_normal / 70000, 1.0)
            self.shaft.set_geometry(verts, faces).material("#ffd27a", 0.04 + 0.08 * strength, side="both").visible(True)
            if len(patch) >= 3:
                pv = [[x, y, 0.006] for x, y in patch]
                pf = [[0, i, i + 1] for i in range(1, len(pv) - 1)]
                self.patch.set_geometry(pv, pf).material("#ffe2a0", 0.08 + 0.22 * strength, side="both").visible(True)
            else:
                self.patch.visible(False)
        if self.lightmap.visible_:
            self.update_lightmap()

    def update_lightmap(self):
        sim = self.sim
        sun = sim.sun()
        sky = lighting.sky_illuminance(sun, sim.state.cloud)
        lamp = sim.state.lamp_on and (sim.hour >= 17 or sim.hour < 6)
        pts, cols = [], []
        x0, x1 = room.PLANT_LIMIT_X
        y0, y1 = room.PLANT_LIMIT_Y
        nx, ny = 22, 17
        for i in range(nx):
            x = x0 + (x1 - x0) * i / (nx - 1)
            for j in range(ny):
                y = y0 + (y1 - y0) * j / (ny - 1)
                z = room.support_height(x, y)
                lux = lighting.light_at((x, y, z + 0.25), sun, sky, lamp).total
                pts.append([round(x, 3), round(y, 3), round(z + 0.012, 3)])
                cols.append([round(c, 3) for c in _lux_color(lux)])
        self.lightmap.set_points(pts, cols)

    def set_lightmap(self, on: bool):
        self.lightmap.visible(on)
        if on:
            self.update_lightmap()

    def update_plant_position(self):
        s = self.sim.state
        self.plant.move(s.x, s.y, s.z)

    def update_soil(self):
        self.soil.material(pg.soil_color(self.sim.state.moisture))

    def update_reservoir(self):
        frac = max(self.sim.reservoir_fraction, 0.002)
        h = (TANK_H - 0.012) * frac
        tx, ty = TANK_POS
        self.water_level.scale(1, h, 1).move(tx, ty, 0.006 + h / 2)
        self.water_level.material("#e5484d" if self.sim.reservoir_low else "#3d8bfd", 0.75)

    def set_condition(self, condition: float):
        self._condition = condition
        self.update_foliage()
        self.led.material("#3ddc84" if condition >= 70 else "#ffb02e" if condition >= 40 else "#ff4d4f")

    def preview_prediction(self, preview: tuple[float, str] | None):
        """preview = (height_cm, colour class) or None for the current plant."""
        self._preview = preview
        self.update_foliage()

    def update_foliage(self):
        s = self.sim.state
        height = self._preview[0] if self._preview else s.height_cm
        color_name = self._preview[1] if self._preview else (s.color if s.color != "green" else None)
        f = max(0.35, min(2.6, height / 100.0 / self._nominal_height))
        self.foliage.scale(f)
        self.leaves.material(pg.leaf_color(self._condition, color_name), 1.0, side="both")

    def set_markers(self):
        for child in list(self.markers.children):
            child.delete()
        with self.scene, self.markers:
            for i, p in enumerate(self.sim.state.positions):
                active = i == self.sim.state.active_position
                color = "#3ddc84" if active else "#86a9cc"
                self.scene.ring(0.14, 0.16, 40).move(p.x, p.y, p.z + 0.004).material(color, 0.9, side="both")
                self.scene.text(p.name, "color:#cfe3f7;font-size:11px;background:rgba(13,18,24,.75);"
                                        "padding:1px 6px;border-radius:8px;border:1px solid #2c3a48") \
                    .move(p.x, p.y - 0.2, p.z + 0.02)

    def set_camera(self, name: str, duration: float = 0.8):
        if name == "Plant":
            s = self.sim.state
            pos, look = (s.x + 0.9, s.y - 0.9, s.z + 0.75), (s.x, s.y, s.z + 0.2)
        else:
            pos, look = CAMERAS[name]
        self.scene.move_camera(*pos, look_at_x=look[0], look_at_y=look[1], look_at_z=look[2], duration=duration)

    # ------------------------------------------------------------------ watering animation
    def start_watering(self, seconds: float = 2.4):
        self._water_t = seconds
        self.droplets.visible(True)

    def tick(self, dt: float):
        if self._water_t < 0:
            return
        self._water_t -= dt
        if self._water_t < 0:
            self.droplets.visible(False)
            return
        pts = []
        start = (0.06, -0.03, POT_HEIGHT + 0.03)
        for _ in range(90):
            t = self._rng.random()
            spread = 0.004 + 0.02 * t
            tx = start[0] - 0.06 * t + self._rng.uniform(-spread, spread)
            ty = start[1] + 0.03 * t + self._rng.uniform(-spread, spread)
            tz = start[2] + 0.02 * t - 0.07 * t * t
            pts.append([round(tx, 4), round(ty, 4), round(max(tz, SOIL_Z + 0.008), 4)])
        self.droplets.set_points(pts)

    # ------------------------------------------------------------------ events
    def _dragged(self, e):
        if e.object_name != "plant":
            return
        self.sim.move_plant(e.x, e.y)
        self.update_plant_position()
        self.on_plant_moved()

    def _clicked(self, e):
        if e.click_type != "dblclick" or not e.hits:
            return
        hit = next((h for h in e.hits if h.object_name in ("floor", "table", "sill")), None)
        if hit is None:
            return
        self.sim.move_plant(hit.x, hit.y)
        self.update_plant_position()
        self.on_plant_moved()
