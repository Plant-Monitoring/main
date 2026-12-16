"""Dashboard side panels (lighting, temperature, watering, ML, sensors ...)."""

from __future__ import annotations


from nicegui import ui

from ..core import plant_model
from . import theme as t


class PanelsMixin:
    """Mixin for Dashboard (see dashboard.py)."""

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
