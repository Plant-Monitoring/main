"""Dashboard refresh loop: recomputes lighting and updates every panel and the 3D scene."""

from __future__ import annotations

import math
import time

from nicegui import ui

from .. import config, services
from ..core import lighting, plant_model, room
from ..core.state import RESERVOIR_CAPACITY_L
from . import theme as t
from .fmt import fmt_hour, fmt_lux


class RefreshMixin:
    """Mixin for Dashboard (see dashboard.py)."""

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
