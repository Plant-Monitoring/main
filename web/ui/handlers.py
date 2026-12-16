"""Dashboard event handlers for sliders, buttons and file uploads."""

from __future__ import annotations

import datetime as dt

from nicegui import ui

from .. import services
from ..core import plant_model, room
from ..core.api_client import ApiError
from ..core.sensors import parse_light_file
from ..core.state import SavedPosition
from .fmt import fmt_lux


class HandlersMixin:
    """Mixin for Dashboard (see dashboard.py)."""

    def _plant_moved(self):
        s = self.sim.state
        lux = self.sim.current()["lux"]
        text = f"Moved to {room.surface_name(s.x, s.y)} ({s.x:.2f}, {s.y:.2f}), now {fmt_lux(lux)} lux"
        services.log_movement(text)
        ui.notify("Plant moved! Position updated.", type="positive", position="top")
        self._dirty_profile = True
        self._refresh_positions()
        self._refresh_movement()
        self.room.update_lighting()

    def _lightmap_changed(self, e):
        self.room.set_lightmap(e.value)
        self.legend.set_visibility(e.value)
        self._map_hour = self.sim.hour

    def _species_changed(self, e):
        if not e.value:
            return
        self.sim.state.species = e.value
        self.sim.save()
        self.room._build_foliage()
        self._dirty_profile = self._dirty_compare = True
        self._shown_condition = None

    def _hour_changed(self, e):
        if self.sim.state.live_clock:
            return
        self.sim.state.sim_hour = float(e.value)
        self.sim.save()

    def _day_changed(self, e):
        if self.sim.state.sim_day == int(e.value):
            return
        self.sim.state.sim_day = int(e.value)
        self.sim.save()
        self._dirty_profile = self._dirty_compare = True

    def _jump_to(self, md):
        today = dt.date.today()
        if md is None:
            offset = 0
        else:
            target = dt.date(today.year, *md)
            offset = (target - today).days
            if offset > 182:
                offset -= 365
            elif offset < -183:
                offset += 365
        self.day_slider.set_value(offset)

    def _cloud_changed(self, e):
        self.sim.state.cloud = float(e.value)
        self.sim.save()
        self._light_hour = None
        self._map_hour = None
        self._dirty_profile = self._dirty_compare = True

    def _speed_changed(self, e):
        self.sim.state.speed = float(e.value or 0)
        self.sim.save()

    def _live_changed(self, e):
        self.sim.state.live_clock = bool(e.value)
        self.hour_slider.set_enabled(not e.value)
        self.sim.save()

    def _lamp_changed(self, e):
        self.sim.state.lamp_on = bool(e.value)
        self.sim.save()
        self._light_hour = None
        self._dirty_profile = self._dirty_compare = True

    def _auto_changed(self, e):
        self.sim.state.auto_water = bool(e.value)
        self.sim.save()

    def _water(self):
        if services.water_now():
            ui.notify("Watering…", type="info", position="top")
        else:
            ui.notify("Reservoir is empty, refill it first", type="negative", position="top")

    def _refill(self):
        self.sim.refill()
        self.room.update_reservoir()
        ui.notify("Reservoir refilled", type="positive", position="top")

    def _position_selected(self, e):
        if e.value is None:
            return
        s = self.sim.state
        idx = int(e.value)
        if not (0 <= idx < len(s.positions)):
            return
        p = s.positions[idx]
        s.active_position = idx
        if abs(p.x - s.x) > 0.02 or abs(p.y - s.y) > 0.02:
            self.sim.move_plant(p.x, p.y)
            self.room.update_plant_position()
            self._plant_moved()
        self.room.set_markers()

    def _save_position(self):
        s = self.sim.state
        name = (self.pos_name.value or "").strip() or f"Position {len(s.positions) + 1}"
        s.positions.append(SavedPosition(name, round(s.x, 3), round(s.y, 3), round(s.z, 3)))
        s.active_position = len(s.positions) - 1
        self.sim.save()
        self.pos_name.set_value("")
        self.room.set_markers()
        self._refresh_positions()
        self._dirty_compare = True
        ui.notify(f"Saved “{name}”", type="positive", position="top")

    def _delete_position(self):
        s = self.sim.state
        idx = self.pos_radio.value
        if idx is None or not (0 <= int(idx) < len(s.positions)):
            ui.notify("Select a saved position first", position="top")
            return
        removed = s.positions.pop(int(idx))
        s.active_position = 0
        self.sim.save()
        self.room.set_markers()
        self._refresh_positions()
        self._dirty_compare = True
        ui.notify(f"Deleted “{removed.name}”", position="top")

    def _height_changed(self, e):
        if e.value:
            self.sim.state.height_cm = float(e.value)
            self.sim.save()
            self.room.update_foliage()

    def _color_changed(self, e):
        if e.value:
            self.sim.state.color = e.value
            self.sim.save()
            self.room.update_foliage()

    def _preview_changed(self, _=None):
        self._apply_preview()

    def _apply_preview(self):
        p = self.sim.state.prediction
        if self.g_preview.value and p:
            self.room.preview_prediction((p["height"] + p["guess"], p["color"]))
        else:
            self.room.preview_prediction(None)

    async def _predict(self):
        sim = self.sim
        days = float(self.g_days.value or 14)
        height = float(self.g_height.value or sim.state.height_cm)
        rep = plant_model.evaluate_position(sim.sensor_point, sim.species, sim.day_of_year, sim.state.cloud,
                                            sim.lamp_hours)
        per_week = min(7.0, 7 * 24 / max(rep.hours_per_watering, 1))
        payload = plant_model.growth_request(rep, days, height, per_week, self.g_color.value or "green")
        try:
            res = await services.api.growth(payload)
        except ApiError as ex:
            ui.notify(f"Prediction failed: {ex}", type="negative", position="top", multi_line=True)
            return
        idx = int(res.get("color", 0))
        color = plant_model.GROWTH_COLORS[idx] if 0 <= idx < len(plant_model.GROWTH_COLORS) else "green"
        sim.state.prediction = {
            "days": days, "height": height, "guess": float(res.get("guess", 0.0)), "color": color,
            "direct": payload["avg_direct_light"], "indirect": payload["avg_indirect_light"], "temp": payload["avg_temp"],
        }
        sim.save()
        self._render_prediction()
        self._apply_preview()

    async def _photo_uploaded(self, e):
        e.sender.reset()
        data = await e.file.read()
        self.photo_result.set_text("Analysing…")
        try:
            res = await services.api.detect(e.file.name, data, e.file.content_type)
        except ApiError as ex:
            self.photo_result.set_text(self._photo_text())
            ui.notify(f"Photo check failed: {ex}", type="negative", position="top", multi_line=True)
            return
        s = self.sim.state
        s.health_label = res.get("status", "Unknown")
        s.health_confidence = float(res.get("confidence", 0))
        self.sim.save()
        self.photo_result.set_text(self._photo_text())
        summary = res.get("summary")
        if summary:
            ui.notify(summary, position="top", multi_line=True)

    async def _file_uploaded(self, e):
        e.sender.reset()
        data = await e.file.read()
        try:
            values = parse_light_file(e.file.name, data)
        except Exception as ex:
            ui.notify(f"Could not read file: {ex}", type="negative", position="top")
            return
        if not values:
            ui.notify("No numeric values found in the file", type="warning", position="top")
            return
        self._imported = (e.file.name, values)
        self._refresh_sensor_chart()

    def _clear_import(self):
        self._imported = None
        self._chart_key = None
        self._refresh_sensor_chart()
