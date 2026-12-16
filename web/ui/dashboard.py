"""Main dashboard page: 3D room plus the monitoring panels from the design mockup."""

from __future__ import annotations

import math
import time

from nicegui import ui

from .. import config, services
from ..core import lighting, plant_model
from ..scene.room3d import LUX_LEGEND, RoomScene
from . import theme as t
from .fmt import fmt_lux
from .panels import PanelsMixin
from .refresh import RefreshMixin
from .handlers import HandlersMixin


class Dashboard(PanelsMixin, RefreshMixin, HandlersMixin):
    def __init__(self):
        self.sim = services.sim
        self._seen_water = services.water_events
        self._light_hour = None
        self._map_hour = None
        self._chart_hour = None
        self._shown_condition = None
        self._shown_moisture = None
        self._profile: lighting.DayProfile | None = None
        self._dirty_profile = True
        self._dirty_compare = True
        self._imported: tuple[str, list[float]] | None = None
        self._last_tick = time.monotonic()

        t.apply()
        self._header()
        with ui.element("div").classes("grid w-full gap-3 px-3 pb-6 grid-cols-1 lg:grid-cols-12"):
            self._main_view()
            self._lighting_panel()
            self._temperature_panel()
            self._watering_panel()
            self._reservoir_panel()
            self._position_panel()
            self._ml_panel()
            self._movement_panel()
            self._compare_panel()
            self._sensor_panel()

        self.room.set_markers()
        self.room.update_lighting()
        self._refresh_all()
        ui.timer(0.5, self._tick)
        ui.timer(0.1, lambda: self.room.tick(0.1))

    # ================================================================== layout
    def _header(self):
        with ui.row().classes("w-full items-center justify-between px-4 py-3 gap-2"):
            with ui.row().classes("items-center gap-2 no-wrap"):
                ui.icon("eco", color=t.GREEN).classes("text-2xl")
                ui.label("Plant Monitor").classes("text-lg font-semibold")
                ui.badge("3D", color="positive").props("outline")
            with ui.row().classes("items-center gap-3"):
                self.species_select = ui.select(
                    plant_model.species_names(), value=self.sim.state.species, with_input=True,
                    on_change=self._species_changed,
                ).props("dense outlined dark options-dense").classes("w-48")
                with ui.row().classes("items-center gap-1 no-wrap"):
                    self.api_dot = ui.icon("circle").classes("text-xs")
                    self.api_label = ui.label("API").classes("pm-sub")
                    self.api_label.tooltip(config.API_URL)
                self.source_badge = ui.badge("simulated", color="grey-8")

    def _main_view(self):
        with ui.element("div").classes("pm-card lg:col-span-8 relative overflow-hidden") \
                .style("padding:0;height:540px"):
            self.room = RoomScene(self.sim, self._plant_moved)
            with ui.element("div").classes("absolute top-3 left-3 pm-chip"):
                ui.label("Main 3D View").classes("pm-title")
                ui.label("Drag the plant · double-click floor, table or sill to move it").classes("pm-sub hidden sm:block")
            with ui.column().classes("absolute top-3 right-3 gap-2"):
                self.chip_light = self._chip("light_mode", t.YELLOW, "Light")
                self.chip_temp = self._chip("thermostat", t.ORANGE, "Temperature")
                self.chip_moist = self._chip("water_drop", t.BLUE, "Soil moisture")
            with ui.element("div").classes("absolute bottom-16 xl:bottom-3 left-3 pm-chip"):
                with ui.row().classes("items-center gap-2 no-wrap"):
                    self.status_icon = ui.icon("check_circle", color=t.GREEN)
                    self.status_label = ui.label("").classes("text-sm")
            with ui.row().classes("absolute bottom-3 right-3 gap-1 pm-chip items-center"):
                for name in ("Overview", "Plant", "Window", "Room", "Top"):
                    ui.button(name, on_click=lambda n=name: self.room.set_camera(n)) \
                        .props("flat dense no-caps size=sm color=grey-4")
                ui.separator().props("vertical")
                ui.switch("Light map", on_change=self._lightmap_changed) \
                    .props("dense size=sm color=warning").classes("text-xs")
            with ui.row().classes("absolute bottom-16 right-3 pm-chip gap-2 items-center no-wrap") as self.legend:
                ui.label("lux at pot height").classes("k")
                for lux, color in LUX_LEGEND:
                    with ui.row().classes("items-center gap-1 no-wrap"):
                        ui.element("div").style(f"width:10px;height:10px;border-radius:2px;background:{color}")
                        ui.label(fmt_lux(lux)).classes("text-xs")
            self.legend.set_visibility(False)

    @staticmethod
    def _compass(azimuth: float) -> str:
        deg = (180 + math.degrees(azimuth)) % 360  # azimuth from south, west positive -> compass bearing
        names = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
        return names[int((deg + 22.5) // 45) % 8]
