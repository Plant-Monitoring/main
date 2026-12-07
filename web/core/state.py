"""Application state: plant placement, simulated clock, soil/reservoir and persistence."""

from __future__ import annotations

import datetime as dt
import json
import random
from dataclasses import asdict, dataclass, field
from pathlib import Path

from . import lighting, plant_model, room

RESERVOIR_CAPACITY_L = 2.0
WATERING_DOSE_L = 0.2
MOISTURE_PER_DOSE = 25.0
RESERVOIR_WARNING = 0.2


@dataclass
class SavedPosition:
    name: str
    x: float
    y: float
    z: float


@dataclass
class Reading:
    time: str
    lux: float
    temp: float
    moisture: float
    source: str


@dataclass
class PlantState:
    species: str = "Calibrachoa"
    x: float = room.TABLE_CENTER[0]
    y: float = room.TABLE_CENTER[1]
    z: float = room.TABLE_TOP
    height_cm: float = 18.0
    color: str = "green"
    moisture: float = 62.0
    reservoir_l: float = 1.4
    auto_water: bool = True
    lamp_on: bool = False
    cloud: float = 0.2
    sim_hour: float = 14.5
    sim_day: int = 0  # 0 = today
    live_clock: bool = False
    speed: float = 0.0  # simulated hours per real second, 0 = paused
    positions: list[SavedPosition] = field(default_factory=lambda: [
        SavedPosition("Table", room.TABLE_CENTER[0], room.TABLE_CENTER[1], room.TABLE_TOP),
        SavedPosition("Windowsill", room.WALL_X_IN + 0.13, 0.3, room.SILL_TOP),
        SavedPosition("Floor corner", 1.6, 1.4, 0.0),
    ])
    active_position: int = 0
    health_label: str | None = None
    health_confidence: float | None = None
    prediction: dict | None = None


class Simulation:
    def __init__(self, data_dir: Path):
        self.path = data_dir / "web_state.json"
        self.state = self._load()
        self.readings: list[Reading] = []
        self.sensor_override: dict[str, float] = {}
        self.sensor_source = "simulated"
        self.watering_until = 0.0
        self.last_moved: dt.datetime | None = None
        self._rng = random.Random(7)

    def _load(self) -> PlantState:
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            raw["positions"] = [SavedPosition(**p) for p in raw.get("positions", [])]
            known = PlantState.__dataclass_fields__
            return PlantState(**{k: v for k, v in raw.items() if k in known})
        except Exception:
            return PlantState()

    def save(self) -> None:
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(json.dumps(asdict(self.state), indent=2), encoding="utf-8")
        except OSError as ex:
            print(f"[web] could not save state: {ex}")

    @property
    def species(self) -> plant_model.Species:
        return plant_model.get_species(self.state.species)

    @property
    def date(self) -> dt.date:
        return dt.date.today() + dt.timedelta(days=self.state.sim_day)

    @property
    def day_of_year(self) -> int:
        return self.date.timetuple().tm_yday

    @property
    def hour(self) -> float:
        if self.state.live_clock:
            now = dt.datetime.now()
            return now.hour + now.minute / 60 + now.second / 3600
        return self.state.sim_hour

    @property
    def sensor_point(self) -> tuple[float, float, float]:
        s = self.state
        return (s.x, s.y, s.z + 0.25)

    @property
    def lamp_hours(self) -> tuple[float, float] | None:
        return (17.0, 22.0) if self.state.lamp_on else None

    def sun(self) -> lighting.Sun:
        return lighting.sun_position(self.day_of_year, self.hour)

    def light(self, point: tuple[float, float, float] | None = None) -> lighting.LightAtPoint:
        sun = self.sun()
        sky = lighting.sky_illuminance(sun, self.state.cloud)
        lamp = self.state.lamp_on and (self.hour >= 17 or self.hour < 6)
        return lighting.light_at(point or self.sensor_point, sun, sky, lamp)

    def current(self) -> dict[str, float]:
        """Current lux / temperature / moisture: real sensor values win over the model."""
        light = self.light()
        temp = plant_model.room_temperature(self.sensor_point, self.hour, self.day_of_year, light.in_sun)
        values = {"lux": light.total, "temp": temp, "moisture": self.state.moisture}
        values.update(self.sensor_override)
        return values

    def move_plant(self, x: float, y: float) -> tuple[float, float, float]:
        x, y, z = room.snap_to_room(x, y)
        s = self.state
        moved = abs(s.x - x) > 1e-3 or abs(s.y - y) > 1e-3
        s.x, s.y, s.z = x, y, z
        if moved:
            self.last_moved = dt.datetime.now()
        self.save()
        return x, y, z

    def water(self) -> bool:
        s = self.state
        if s.reservoir_l < WATERING_DOSE_L * 0.5:
            return False
        dose = min(WATERING_DOSE_L, s.reservoir_l)
        s.reservoir_l -= dose
        s.moisture = min(100.0, s.moisture + MOISTURE_PER_DOSE * dose / WATERING_DOSE_L)
        self.save()
        return True

    def refill(self) -> None:
        self.state.reservoir_l = RESERVOIR_CAPACITY_L
        self.save()

    @property
    def reservoir_fraction(self) -> float:
        return self.state.reservoir_l / RESERVOIR_CAPACITY_L

    @property
    def reservoir_low(self) -> bool:
        return self.reservoir_fraction < RESERVOIR_WARNING

    def advance(self, real_seconds: float) -> bool:
        """Advance simulated time; returns True if automatic watering was triggered."""
        s = self.state
        hours = s.speed * real_seconds if not s.live_clock else real_seconds / 3600.0
        if hours <= 0:
            return False
        if not s.live_clock:
            total = s.sim_hour + hours
            s.sim_day += int(total // 24)
            s.sim_hour = total % 24
        cur = self.current()
        if "moisture" not in self.sensor_override:
            s.moisture = max(0.0, s.moisture - plant_model.drying_rate(cur["lux"], cur["temp"]) * hours)
        lo, _ = self.species.moisture_range
        if s.auto_water and s.moisture < lo and "moisture" not in self.sensor_override:
            return self.water()
        return False

    def record(self) -> Reading:
        cur = self.current()
        noisy = self.sensor_source == "simulated"
        r = Reading(
            time=f"{int(self.hour):02d}:{int(self.hour % 1 * 60):02d}",
            lux=cur["lux"] * (1 + self._rng.uniform(-0.03, 0.03) if noisy else 1),
            temp=cur["temp"] + (self._rng.uniform(-0.15, 0.15) if noisy else 0),
            moisture=cur["moisture"],
            source=self.sensor_source,
        )
        self.readings.append(r)
        del self.readings[:-240]
        return r
