"""Main dashboard page: 3D room plus the monitoring panels from the design mockup."""

from __future__ import annotations

import datetime as dt
import math
import time

from nicegui import ui

from .. import config, services
from ..core import lighting, plant_model, room
from ..core.api_client import ApiError
from ..core.sensors import parse_light_file
from ..core.state import RESERVOIR_CAPACITY_L, SavedPosition
from ..scene.room3d import LUX_LEGEND, RoomScene
from . import theme as t


def fmt_hour(h: float) -> str:
    m = int(round(h * 60)) % (24 * 60)
    return f"{m // 60:02d}:{m % 60:02d}"


def fmt_lux(v: float) -> str:
    return f"{v / 1000:.1f}k" if v >= 10_000 else f"{v:,.0f}"


class Dashboard:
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

    def _chip(self, icon, color, key):
        with ui.element("div").classes("pm-chip"):
            with ui.row().classes("items-center gap-2 no-wrap"):
                ui.icon(icon, color=color).classes("text-xl")
                with ui.column().classes("gap-0"):
                    ui.label(key).classes("k")
                    value = ui.label("—").classes("v")
        return value

    def _lighting_panel(self):
        s = self.sim.state
        with t.card("Lighting Simulation", classes="lg:col-span-4"):
            with ui.row().classes("w-full items-end justify-between no-wrap mt-1"):
                with ui.column().classes("gap-0"):
                    ui.label("Light at plant").classes("pm-sub")
                    with ui.row().classes("items-baseline gap-1 no-wrap"):
                        self.lux_big = ui.label("—").classes("pm-big")
                        ui.label("lux").classes("pm-sub")
                    self.lux_parts = ui.label("").classes("pm-sub")
                with ui.column().classes("gap-0 items-end"):
                    self.clock_label = ui.label("").classes("text-xl font-semibold")
                    self.date_label = ui.label("").classes("pm-sub")
                    self.sun_label = ui.label("").classes("pm-sub")
            self.hour_slider = ui.slider(min=0, max=23.75, step=0.25, value=s.sim_hour,
                                         on_change=self._hour_changed).props("color=warning label-always=false")
            with ui.row().classes("w-full items-center gap-2 no-wrap"):
                ui.icon("calendar_month", color=t.MUTED)
                self.day_slider = ui.slider(min=-183, max=182, step=1, value=s.sim_day,
                                            on_change=self._day_changed).classes("grow")
                for label, md in (("Today", None), ("Jun", (6, 21)), ("Dec", (12, 21))):
                    ui.button(label, on_click=lambda md=md: self._jump_to(md)) \
                        .props("flat dense no-caps size=sm color=grey-4")
            with ui.row().classes("w-full items-center gap-2 no-wrap"):
                ui.icon("cloud", color=t.MUTED)
                self.cloud_slider = ui.slider(min=0, max=1, step=0.05, value=s.cloud,
                                              on_change=self._cloud_changed).classes("grow").props("color=blue-grey-4")
                self.cloud_label = ui.label("").classes("pm-sub w-24 text-right")
            with ui.row().classes("w-full items-center justify-between no-wrap"):
                self.speed_toggle = ui.toggle({0: "Pause", 0.25: "15 min/s", 1: "1 h/s", 4: "4 h/s"}, value=s.speed,
                                              on_change=self._speed_changed).props("dense no-caps size=sm toggle-color=positive")
                with ui.column().classes("gap-0"):
                    ui.switch("Live clock", value=s.live_clock, on_change=self._live_changed).props("dense size=sm")
                    ui.switch("Lamp 17–22h", value=s.lamp_on, on_change=self._lamp_changed).props("dense size=sm color=warning")
            opts = t.echart_base()
            opts.update({
                "grid": {"left": 44, "right": 10, "top": 16, "bottom": 22},
                "xAxis": {"type": "value", "min": 0, "max": 24, "interval": 6,
                          "axisLabel": {"formatter": "{value}h"}, "splitLine": {"show": False}},
                "yAxis": {"type": "log", "min": 10, "logBase": 10,
                          "splitLine": {"lineStyle": {"color": t.LINE}}},
                "series": [{"type": "line", "showSymbol": False, "data": [], "smooth": True,
                            "lineStyle": {"color": t.YELLOW, "width": 2},
                            "areaStyle": {"color": "rgba(255,201,60,0.12)"},
                            "markArea": {"silent": True, "itemStyle": {"color": "rgba(61,220,132,0.08)"}, "data": []},
                            "markLine": {"silent": True, "symbol": "none", "data": [],
                                         "lineStyle": {"color": t.TEXT, "type": "dashed"}, "label": {"show": False}}}],
            })
            self.profile_chart = ui.echart(opts).classes("w-full h-40")
            self.profile_label = ui.label("").classes("pm-sub")

    def _temperature_panel(self):
        with t.card("Temperature", classes="lg:col-span-3"):
            with ui.row().classes("w-full items-center gap-4 no-wrap mt-2"):
                with ui.element("div").style(
                        "width:18px;height:120px;border-radius:10px;background:#1b2631;position:relative;overflow:hidden"):
                    self.thermo_fill = ui.element("div").style(
                        "position:absolute;bottom:0;width:100%;height:50%;"
                        "background:linear-gradient(to top,#4ea1ff,#ffb02e,#ff4d4f);transition:height .4s")
                with ui.column().classes("gap-1"):
                    self.temp_big = ui.label("—").classes("pm-big")
                    self.temp_range = ui.label("").classes("pm-sub")
                    self.temp_state = ui.label("").classes("text-sm")
                    self.temp_day = ui.label("").classes("pm-sub")

    def _watering_panel(self):
        with t.card("Watering System", classes="lg:col-span-3"):
            with ui.row().classes("w-full items-baseline justify-between no-wrap mt-2"):
                self.moist_big = ui.label("—").classes("pm-big")
                self.moist_range = ui.label("").classes("pm-sub")
            _, self.moist_bar = t.bar(t.BLUE)
            self.moist_eta = ui.label("").classes("pm-sub mt-1")
            with ui.row().classes("w-full items-center justify-between no-wrap mt-2"):
                ui.button("Water now", icon="water_drop", on_click=self._water).props("unelevated no-caps color=blue-6")
                ui.switch("Auto", value=self.sim.state.auto_water, on_change=self._auto_changed).props("dense")

    def _reservoir_panel(self):
        with t.card("Reservoir", classes="lg:col-span-3"):
            with ui.row().classes("w-full items-baseline justify-between no-wrap mt-2"):
                self.res_big = ui.label("—").classes("pm-big")
                self.res_l = ui.label("").classes("pm-sub")
            _, self.res_bar = t.bar(t.BLUE)
            self.res_warn = ui.element("div").classes("pm-warn mt-2")
            with self.res_warn:
                with ui.row().classes("items-center gap-2 no-wrap"):
                    ui.icon("warning")
                    ui.label("Reservoir low! Please refill.")
            self.res_ok = ui.label("").classes("pm-sub mt-2")
            ui.button("Refill", icon="local_drink", on_click=self._refill).props("outline no-caps size=sm").classes("mt-2")

    def _position_panel(self):
        with t.card("Position Editor", classes="lg:col-span-3"):
            self.pos_radio = ui.radio({}, on_change=self._position_selected).props("dense dark").classes("mt-1")
            self.pos_now = ui.label("").classes("pm-sub")
            with ui.row().classes("w-full items-center gap-1 no-wrap mt-1"):
                self.pos_name = ui.input(placeholder="Name").props("dense outlined dark").classes("grow")
                ui.button(icon="bookmark_add", on_click=self._save_position).props("flat dense color=positive") \
                    .tooltip("Save current position")
                ui.button(icon="delete", on_click=self._delete_position).props("flat dense color=grey-5") \
                    .tooltip("Delete selected")

    def _ml_panel(self):
        with t.card("Plant Health & Growth (ML)", classes="lg:col-span-5"):
            with ui.row().classes("w-full gap-4 no-wrap mt-2 items-start"):
                with ui.column().classes("gap-1 w-2/5"):
                    ui.label("Condition score (sensors)").classes("pm-sub")
                    self.cond_big = ui.label("—").classes("pm-big")
                    _, self.cond_bar = t.bar(t.GREEN)
                    ui.label("Photo check (EfficientNetB0)").classes("pm-sub mt-3")
                    self.photo_result = ui.label(self._photo_text()).classes("text-sm")
                    photo_up = ui.upload(on_upload=self._photo_uploaded, auto_upload=True, max_file_size=12_000_000) \
                        .props('accept="image/*"').classes("hidden")
                    ui.button("Upload photo", icon="photo_camera", on_click=lambda: photo_up.run_method("pickFiles")) \
                        .props("outline no-caps size=sm color=positive")
                with ui.column().classes("gap-1 grow"):
                    ui.label("Growth prediction").classes("pm-sub")
                    with ui.row().classes("w-full gap-2 no-wrap"):
                        self.g_days = ui.number("Days", value=14, min=1, max=120, step=1).props("dense outlined dark").classes("w-1/3")
                        self.g_height = ui.number("Height cm", value=self.sim.state.height_cm, min=1, max=300, step=0.5,
                                                  on_change=self._height_changed).props("dense outlined dark").classes("w-1/3")
                        self.g_color = ui.select(plant_model.GROWTH_COLORS, value=self.sim.state.color, label="Colour",
                                                 on_change=self._color_changed).props("dense outlined dark").classes("w-1/3")
                    ui.button("Predict", icon="auto_graph", on_click=self._predict).props("unelevated no-caps color=positive")
                    self.g_result = ui.column().classes("gap-0 mt-1")
                    self.g_preview = ui.switch("Show prediction in 3D", on_change=self._preview_changed).props("dense size=sm")
            self._render_prediction()

    def _movement_panel(self):
        with t.card("Plant Movement Detection", classes="lg:col-span-3"):
            self.move_last = ui.label("").classes("text-sm mt-2")
            self.move_log = ui.column().classes("gap-1 mt-2")

    def _compare_panel(self):
        with t.card("Comparing Positions", classes="lg:col-span-4"):
            opts = t.echart_base()
            opts.update({
                "legend": {"top": 0, "textStyle": {"color": t.MUTED}, "itemWidth": 10, "itemHeight": 10},
                "grid": {"left": 32, "right": 8, "top": 30, "bottom": 24},
                "xAxis": {"type": "category", "data": [], "axisLabel": {"interval": 0}},
                "yAxis": {"type": "value", "min": 0, "max": 100, "splitLine": {"lineStyle": {"color": t.LINE}}},
                "series": [
                    {"name": "Light", "type": "bar", "data": [], "itemStyle": {"color": t.YELLOW, "borderRadius": [4, 4, 0, 0]}},
                    {"name": "Temperature", "type": "bar", "data": [], "itemStyle": {"color": t.BLUE, "borderRadius": [4, 4, 0, 0]}},
                    {"name": "Moisture", "type": "bar", "data": [], "itemStyle": {"color": t.GREEN, "borderRadius": [4, 4, 0, 0]}},
                ],
            })
            self.compare_chart = ui.echart(opts).classes("w-full h-48")
            self.compare_best = ui.label("").classes("text-sm")
            self.compare_detail = ui.label("").classes("pm-sub")

    def _sensor_panel(self):
        with t.card("Sensor Data", classes="lg:col-span-12"):
            with ui.row().classes("w-full items-center justify-between"):
                self.sensor_info = ui.label("").classes("pm-sub")
                with ui.row().classes("items-center gap-2"):
                    self.import_stats = ui.label("").classes("pm-sub")
                    self.back_live = ui.button("Back to live", on_click=self._clear_import) \
                        .props("flat dense no-caps size=sm color=grey-4")
                    file_up = ui.upload(on_upload=self._file_uploaded, auto_upload=True) \
                        .props('accept=".bin,.npz"').classes("hidden")
                    ui.button("Import .bin / .npz", icon="upload_file", on_click=lambda: file_up.run_method("pickFiles")) \
                        .props("outline no-caps size=sm color=warning")
            opts = t.echart_base()
            opts.update({
                "legend": {"top": 0, "textStyle": {"color": t.MUTED}},
                "grid": {"left": 50, "right": 50, "top": 30, "bottom": 26},
                "xAxis": {"type": "category", "data": []},
                "yAxis": [{"type": "value", "name": "lux", "splitLine": {"lineStyle": {"color": t.LINE}}},
                          {"type": "value", "name": "°C / %", "splitLine": {"show": False}}],
                "series": [
                    {"name": "Light", "type": "line", "showSymbol": False, "data": [], "lineStyle": {"color": t.YELLOW},
                     "itemStyle": {"color": t.YELLOW}},
                    {"name": "Temperature", "type": "line", "showSymbol": False, "yAxisIndex": 1, "data": [],
                     "lineStyle": {"color": t.ORANGE}, "itemStyle": {"color": t.ORANGE}},
                    {"name": "Moisture", "type": "line", "showSymbol": False, "yAxisIndex": 1, "data": [],
                     "lineStyle": {"color": t.BLUE}, "itemStyle": {"color": t.BLUE}},
                ],
            })
            self.sensor_chart = ui.echart(opts).classes("w-full h-56")

    # ================================================================== refresh
    def _tick(self):
        now = time.monotonic()
        self._last_tick = now
        sim = self.sim
        hour = sim.hour

        if self._light_hour is None or abs(hour - self._light_hour) >= 1 / 30:
            self._light_hour = hour
            self.room.update_lighting()
        if self.room.lightmap.visible_ and (self._map_hour is None or abs(hour - self._map_hour) >= 0.25):
            self._map_hour = hour
            self.room.update_lightmap()

        if services.water_events != self._seen_water:
            self._seen_water = services.water_events
            self.room.start_watering()
            self.room.update_reservoir()

        if self._dirty_profile:
            self._dirty_profile = False
            self._profile = lighting.day_profile(sim.sensor_point, sim.day_of_year, sim.state.cloud, sim.lamp_hours)
            self._chart_hour = None
        if self._dirty_compare:
            self._dirty_compare = False
            self._refresh_compare()

        self._refresh_live(hour)
        if not sim.state.live_clock and abs(self.hour_slider.value - sim.state.sim_hour) > 0.2:
            self.hour_slider.set_value(round(sim.state.sim_hour * 4) / 4)
        if self.day_slider.value != sim.state.sim_day and -183 <= sim.state.sim_day <= 182:
            self.day_slider.set_value(sim.state.sim_day)

    def _refresh_all(self):
        self._refresh_positions()
        self._refresh_movement()
        self._tick()

    def _refresh_live(self, hour: float):
        sim = self.sim
        cur = sim.current()
        light = sim.light()
        sp = sim.species
        sun = sim.sun()

        self.chip_light.set_text(f"{fmt_lux(cur['lux'])} lux")
        self.chip_temp.set_text(f"{cur['temp']:.1f} °C")
        self.chip_moist.set_text(f"{cur['moisture']:.0f} %")

        self.lux_big.set_text(fmt_lux(cur["lux"]))
        parts = [f"direct {fmt_lux(light.direct)}", f"sky {fmt_lux(light.diffuse)}", f"room {fmt_lux(light.reflected)}"]
        if light.lamp:
            parts.append(f"lamp {fmt_lux(light.lamp)}")
        self.lux_parts.set_text(" · ".join(parts) + ("  ☀ in direct sun" if light.in_sun else ""))
        self.clock_label.set_text(fmt_hour(hour))
        self.date_label.set_text(sim.date.strftime("%a, %d %b %Y"))
        self.sun_label.set_text(
            f"sun {math.degrees(sun.elevation):.0f}° up, {self._compass(sun.azimuth)}" if sun.up else "sun below horizon")
        self.cloud_label.set_text("clear" if sim.state.cloud < 0.15 else "overcast" if sim.state.cloud > 0.8
                                  else f"{sim.state.cloud:.0%} cloud")

        if self._profile and (self._chart_hour is None or abs(hour - self._chart_hour) >= 0.1):
            self._chart_hour = hour
            p = self._profile
            lo, hi = sp.lux_range
            series = self.profile_chart.options["series"][0]
            series["data"] = [[h, round(max(v, 10), 1)] for h, v in zip(p.hours, p.lux)]
            series["markArea"]["data"] = [[{"yAxis": lo}, {"yAxis": hi}]]
            series["markLine"]["data"] = [{"xAxis": round(hour, 2)}]
            self.profile_chart.update()
            self.profile_label.set_text(
                f"{p.direct_hours:.1f} h direct sun · {p.indirect_hours:.1f} h daylight only · "
                f"avg {fmt_lux(p.mean_day_lux)} lux · DLI {p.dli:.1f} mol/m²/d · ideal {fmt_lux(lo)}–{fmt_lux(hi)} lux")

        t_lo, t_hi = sp.temp_range
        temp = cur["temp"]
        self.temp_big.set_text(f"{temp:.1f} °C")
        self.thermo_fill.style(f"height:{max(5, min(100, (temp - 5) / 30 * 100)):.0f}%")
        self.temp_range.set_text(f"Optimal {t_lo:.0f}–{t_hi:.0f} °C")
        ok = t_lo <= temp <= t_hi
        self.temp_state.set_text("✓ Optimal" if ok else ("↓ Too cold" if temp < t_lo else "↑ Too warm"))
        self.temp_state.style(f"color:{t.GREEN if ok else t.ORANGE}")
        if self._profile:
            self.temp_day.set_text(sim.date.strftime("%d %b") + f" · heating {'on' if plant_model.heating_on(sim.day_of_year) else 'off'}")

        m_lo, m_hi = sp.moisture_range
        moist = cur["moisture"]
        self.moist_big.set_text(f"{moist:.0f} %")
        self.moist_range.set_text(f"ideal {m_lo:.0f}–{m_hi:.0f} %")
        self.moist_bar.style(f"width:{moist:.0f}%;background:{t.BLUE if moist >= m_lo else t.ORANGE}")
        rate = plant_model.drying_rate(cur["lux"], temp)
        hours_left = max(moist - m_lo, 0) / rate
        self.moist_eta.set_text("Needs water now" if hours_left <= 0 else
                                f"Next watering in ~{hours_left:.0f} h" if hours_left < 72 else
                                f"Next watering in ~{hours_left / 24:.1f} days")
        if self._shown_moisture is None or abs(moist - self._shown_moisture) > 0.8:
            self._shown_moisture = moist
            self.room.update_soil()

        frac = sim.reservoir_fraction
        self.res_big.set_text(f"{frac:.0%}")
        self.res_l.set_text(f"{sim.state.reservoir_l:.2f} / {RESERVOIR_CAPACITY_L:.1f} L")
        self.res_bar.style(f"width:{frac * 100:.0f}%;background:{t.RED if sim.reservoir_low else t.BLUE}")
        self.res_warn.set_visibility(sim.reservoir_low)
        doses = int(sim.state.reservoir_l / 0.2)
        self.res_ok.set_text(f"Enough for {doses} watering{'s' if doses != 1 else ''}")
        self.res_ok.set_visibility(not sim.reservoir_low)

        cond = plant_model.condition_score(cur["lux"], temp, moist, sp)
        if self._profile and self._profile.mean_day_lux:
            lo, hi = sp.lux_range
            day_light = plant_model.range_score(self._profile.mean_day_lux, lo, hi, log=True, falloff=0.9)
            cond = 0.6 * cond + 0.4 * day_light
        self.cond_big.set_text(f"{cond:.0f} %")
        color = t.GREEN if cond >= 70 else t.ORANGE if cond >= 40 else t.RED
        self.cond_bar.style(f"width:{cond:.0f}%;background:{color}")
        if self._shown_condition is None or abs(cond - self._shown_condition) > 2:
            self._shown_condition = cond
            self.room.set_condition(cond)
        problems = []
        if moist < m_lo:
            problems.append("needs water")
        elif moist > m_hi + 15:
            problems.append("too wet")
        if not ok:
            problems.append("too cold" if temp < t_lo else "too warm")
        if self._profile and self._profile.mean_day_lux < sp.lux_range[0] * 0.6:
            problems.append("too little light here")
        if sim.reservoir_low:
            problems.append("reservoir low")
        healthy = cond >= 70 and not problems
        self.status_label.set_text("Plant is healthy" if healthy else "Attention: " + ", ".join(problems or ["check conditions"]))
        self.status_icon.props(f'name={"check_circle" if healthy else "error"} color={"positive" if healthy else "warning"}')

        online = services.api_status["online"]
        self.api_dot.style(f"color:{t.GREEN if online else t.RED}")
        self.api_label.set_text("API online" if online else "API offline")
        src = sim.sensor_source
        if src == "stm32":
            self.source_badge.set_text(f"STM32 {config.SERIAL_PORT}")
            self.source_badge.props("color=positive")
        else:
            self.source_badge.set_text("simulated sensors")
            self.source_badge.props("color=grey-8")
        serial = services.serial_sensor
        if serial is None:
            info = "Simulated sensor stream. Set PLANT_SERIAL_PORT to read the STM32 board."
        elif serial.connected:
            info = f"Live from STM32 on {serial.port} ({', '.join(sorted(serial.latest))})"
        else:
            info = f"STM32 on {serial.port}: {serial.error or 'waiting for data'} (showing simulated values)"
        self.sensor_info.set_text(info)
        self._refresh_sensor_chart()
        self._refresh_movement()

    def _refresh_sensor_chart(self):
        opts = self.sensor_chart.options
        if self._imported:
            name, values = self._imported
            step = max(1, len(values) // 400)
            vals = values[::step]
            opts["xAxis"]["data"] = list(range(0, len(values), step))
            opts["series"][0]["data"] = [round(v, 1) for v in vals]
            opts["series"][1]["data"] = []
            opts["series"][2]["data"] = []
            self.import_stats.set_text(f"{name}: avg {sum(values) / len(values):.0f} · max {max(values):.0f} · "
                                       f"min {min(values):.0f} lux ({len(values):,} values)")
            self.back_live.set_visibility(True)
        else:
            key = (len(self.sim.readings), self.sim.readings[-1].time if self.sim.readings else None)
            if getattr(self, "_chart_key", None) == key:
                return
            self._chart_key = key
            rs = self.sim.readings[-120:]
            opts["xAxis"]["data"] = [r.time for r in rs]
            opts["series"][0]["data"] = [round(r.lux, 1) for r in rs]
            opts["series"][1]["data"] = [round(r.temp, 2) for r in rs]
            opts["series"][2]["data"] = [round(r.moisture, 1) for r in rs]
            self.import_stats.set_text("")
            self.back_live.set_visibility(False)
        self.sensor_chart.update()

    def _refresh_compare(self):
        sim = self.sim
        sp = sim.species
        names, light, temp, moist, reports = [], [], [], [], []
        for p in sim.state.positions:
            rep = plant_model.evaluate_position((p.x, p.y, p.z + 0.25), sp, sim.day_of_year, sim.state.cloud, sim.lamp_hours)
            names.append(p.name)
            light.append(round(rep.light_score))
            temp.append(round(rep.temp_score))
            moist.append(round(rep.moisture_score))
            reports.append(rep)
        o = self.compare_chart.options
        o["xAxis"]["data"] = names
        o["series"][0]["data"], o["series"][1]["data"], o["series"][2]["data"] = light, temp, moist
        self.compare_chart.update()
        if reports:
            best = max(range(len(reports)), key=lambda i: reports[i].overall)
            r = reports[best]
            self.compare_best.set_text(f"Best for {sp.name}: {names[best]} ({r.overall:.0f}/100)")
            self.compare_detail.set_text(
                f"{fmt_lux(r.profile.mean_day_lux)} lux avg · {r.profile.direct_hours:.1f} h sun · "
                f"{r.mean_temp:.1f} °C · water every ~{r.hours_per_watering / 24:.1f} days")
        else:
            self.compare_best.set_text("Save positions to compare them")
            self.compare_detail.set_text("")

    def _refresh_positions(self):
        s = self.sim.state
        self.pos_radio.options = {i: p.name for i, p in enumerate(s.positions)}
        self.pos_radio.value = s.active_position if self._at_active() else None
        self.pos_radio.update()
        self.pos_now.set_text(f"Now: {room.surface_name(s.x, s.y)} at ({s.x:.2f}, {s.y:.2f}) m")

    def _at_active(self) -> bool:
        s = self.sim.state
        if not (0 <= s.active_position < len(s.positions)):
            return False
        p = s.positions[s.active_position]
        return abs(p.x - s.x) < 0.02 and abs(p.y - s.y) < 0.02

    def _refresh_movement(self):
        last = self.sim.last_moved
        if last is None:
            self.move_last.set_text("No movement since start")
        else:
            s = self.sim.state
            self.move_last.set_text(f"Last moved {last:%H:%M:%S} to the {room.surface_name(s.x, s.y)}")
        entries = services.movement_log[:5]
        key = tuple(entries)
        if getattr(self, "_log_key", None) == key:
            return
        self._log_key = key
        self.move_log.clear()
        with self.move_log:
            if not entries:
                ui.label("Events appear here when the plant is moved").classes("pm-sub")
            for ts, text in entries:
                with ui.row().classes("items-start gap-2 no-wrap"):
                    ui.icon("open_with", color=t.GREEN).classes("text-base mt-0.5")
                    ui.label(f"{ts} · {text}").classes("text-xs")

    def _photo_text(self) -> str:
        s = self.sim.state
        if not s.health_label:
            return "No photo checked yet"
        return f"{s.health_label} ({s.health_confidence:.0f}% confidence)"

    def _render_prediction(self):
        p = self.sim.state.prediction
        self.g_result.clear()
        with self.g_result:
            if not p:
                ui.label("Uses light hours, temperature and watering at the current position").classes("pm-sub")
                self.g_preview.set_visibility(False)
                return
            pct = p["guess"] / p["height"] * 100 if p["height"] else 0
            with ui.row().classes("items-baseline gap-2 no-wrap"):
                ui.label(f"{p['guess']:+.2f} cm").classes("text-xl font-semibold").style(f"color:{t.GREEN}")
                ui.label(f"({pct:+.0f}%) in {p['days']:.0f} days").classes("pm-sub")
            ui.label(f"Predicted colour: {p['color']}").classes("text-sm")
            ui.label(f"Model input: {p['direct']:.1f} h sun, {p['indirect']:.1f} h daylight, {p['temp']:.1f} °C") \
                .classes("pm-sub")
            self.g_preview.set_visibility(True)

    # ================================================================== handlers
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

    @staticmethod
    def _compass(azimuth: float) -> str:
        deg = (180 + math.degrees(azimuth)) % 360  # azimuth from south, west positive -> compass bearing
        names = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
        return names[int((deg + 22.5) // 45) % 8]
