"""Species requirements, room climate, soil moisture and position scoring."""

from __future__ import annotations

import math
from dataclasses import dataclass

from . import lighting, room

try:
    from database.plants import df_plants
except Exception:  # pandas missing or database not importable
    df_plants = None

GROWTH_COLORS = ["green", "yellow", "brown", "pale", "black"]

_FALLBACK = {"name": "Calibrachoa", "water": 6, "sunlight": 9, "temperature": 21}


@dataclass(frozen=True)
class Species:
    name: str
    water: int  # 1..10
    sunlight: int  # 1..10
    temperature: float  # °C ideal
    form: str  # "broad", "upright", "arching", "bushy"

    @property
    def lux_range(self) -> tuple[float, float]:
        lo = 250.0 * 1.5 ** (self.sunlight - 1)
        return lo, lo * 4.0

    @property
    def temp_range(self) -> tuple[float, float]:
        return self.temperature - 3.0, self.temperature + 3.0

    @property
    def moisture_range(self) -> tuple[float, float]:
        lo = 18.0 + 4.5 * self.water
        return lo, min(lo + 25.0, 95.0)


_UPRIGHT = ("snake", "aloe", "zz", "yucca", "dracaena", "bird of paradise", "sansevieria")
_ARCHING = ("spider", "fern", "palm", "string of", "tradescantia", "ivy", "pothos", "hoya", "chives")
_BUSHY = ("calibrachoa", "basil", "mint", "thyme", "rosemary", "lavender", "sage", "parsley",
          "marigold", "geranium", "pansy", "primrose", "begonia", "african violet", "lemon balm",
          "succulent", "jade", "cactus", "peperomia")


def _form(name: str) -> str:
    n = name.lower()
    for keys, form in ((_UPRIGHT, "upright"), (_ARCHING, "arching"), (_BUSHY, "bushy")):
        if any(k in n for k in keys):
            return form
    return "broad"


def species_names() -> list[str]:
    names = [_FALLBACK["name"]]
    if df_plants is not None:
        names += sorted(n for n in df_plants["name"].tolist() if n != _FALLBACK["name"])
    return names


def get_species(name: str) -> Species:
    if df_plants is not None:
        rows = df_plants[df_plants["name"] == name]
        if len(rows):
            r = rows.iloc[0]
            return Species(name, int(r["water"]), int(r["sunlight"]), float(r["temperature"]), _form(name))
    f = _FALLBACK if name == _FALLBACK["name"] else {**_FALLBACK, "name": name}
    return Species(f["name"], f["water"], f["sunlight"], f["temperature"], _form(f["name"]))


def heating_on(day_of_year: int) -> bool:
    return day_of_year >= 288 or day_of_year <= 105


def room_temperature(p: tuple[float, float, float], hour: float, day_of_year: int, in_sun: bool,
                     base: float = 21.0) -> float:
    t = base + 1.2 * math.sin(2 * math.pi * (hour - 9.0) / 24.0)
    if in_sun:
        t += 2.5
    near_window = p[0] < room.WALL_X_IN + 0.6 and room.WINDOW_Y[0] - 0.3 <= p[1] <= room.WINDOW_Y[1] + 0.3
    if near_window:
        t -= 1.5 if heating_on(day_of_year) and not (6 <= hour <= 18) else 0.5
        if heating_on(day_of_year) and p[2] < room.SILL_TOP + 0.05:
            t += 1.8  # radiator below the window
    return t


def drying_rate(lux: float, temp_c: float) -> float:
    """Soil moisture loss in percentage points per hour."""
    return 0.25 + 0.000035 * lux + 0.02 * max(temp_c - 18.0, 0.0)


def range_score(value: float, lo: float, hi: float, log: bool = False, falloff: float = 1.0) -> float:
    if lo <= value <= hi:
        return 100.0
    if log:
        value = max(value, 1.0)
        dist = math.log(lo / value) if value < lo else math.log(value / hi)
    else:
        dist = (lo - value) if value < lo else (value - hi)
    return max(0.0, 100.0 * math.exp(-dist / falloff))


@dataclass(frozen=True)
class PositionReport:
    profile: lighting.DayProfile
    mean_temp: float
    min_temp: float
    max_temp: float
    hours_per_watering: float
    light_score: float
    temp_score: float
    moisture_score: float

    @property
    def overall(self) -> float:
        return 0.5 * self.light_score + 0.3 * self.temp_score + 0.2 * self.moisture_score


def evaluate_position(p: tuple[float, float, float], species: Species, day_of_year: int, cloud: float,
                      lamp_hours: tuple[float, float] | None = None) -> PositionReport:
    prof = lighting.day_profile(p, day_of_year, cloud, lamp_hours, step=0.5)
    temps = [room_temperature(p, h, day_of_year, s) for h, s in zip(prof.hours, prof.in_sun)]
    mean_t = sum(temps) / len(temps)
    mean_lux = prof.lux_hours / 24.0
    rate = drying_rate(mean_lux, mean_t)
    m_lo, m_hi = species.moisture_range
    hours = (m_hi - m_lo) / rate
    ideal_hours = 24.0 * (3.0 + (10 - species.water) * 0.6)
    lo, hi = species.lux_range
    return PositionReport(
        profile=prof,
        mean_temp=mean_t,
        min_temp=min(temps),
        max_temp=max(temps),
        hours_per_watering=hours,
        light_score=range_score(prof.mean_day_lux, lo, hi, log=True, falloff=0.9),
        temp_score=range_score(mean_t, *species.temp_range, falloff=3.0),
        moisture_score=range_score(hours, 0.6 * ideal_hours, 1.6 * ideal_hours, log=True, falloff=0.7),
    )


def condition_score(lux: float, temp: float, moisture: float, species: Species) -> float:
    lo, hi = species.lux_range
    light = range_score(lux, lo * 0.5, hi * 2.0, log=True, falloff=1.2) if lux > 30 else 100.0
    t = range_score(temp, *species.temp_range, falloff=3.0)
    m = range_score(moisture, *species.moisture_range, falloff=8.0)
    return 0.35 * light + 0.25 * t + 0.4 * m


def growth_request(report: PositionReport, days: float, initial_height_cm: float,
                   times_watered_per_week: float, color_before: str) -> dict:
    """Payload for the existing FastAPI `/growth` endpoint."""
    return {
        "days_passed": float(days),
        "avg_direct_light": round(report.profile.direct_hours, 2),
        "avg_indirect_light": round(report.profile.indirect_hours, 2),
        "avg_nighttime": round(report.profile.night_hours, 2),
        "avg_temp": round(report.mean_temp, 2),
        "min_temp": round(report.min_temp, 2),
        "max_temp": round(report.max_temp, 2),
        "times_watered": round(times_watered_per_week * days / 7.0, 1),
        "initial_height": float(initial_height_cm),
        "color_before": [1 if c == color_before else 0 for c in GROWTH_COLORS],
    }
