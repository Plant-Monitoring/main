import math

import numpy as np
import pytest

from web.core import lighting, plant_model, room
from web.core.sensors import parse_light_file, parse_line
from web.core.state import Simulation
from web.scene import plant_geometry

SUMMER, WINTER = 172, 355


def test_noon_sun_is_south_and_higher_in_summer():
    s = lighting.sun_position(SUMMER, 12.0)
    w = lighting.sun_position(WINTER, 12.0)
    assert abs(s.azimuth) < 1e-6
    assert math.degrees(s.elevation) == pytest.approx(90 - room_lat() + 23.44, abs=0.5)
    assert math.degrees(w.elevation) == pytest.approx(90 - room_lat() - 23.44, abs=0.5)


def room_lat():
    return lighting.LATITUDE_DEG


def test_morning_sun_is_east_and_night_is_dark():
    morning = lighting.sun_position(SUMMER, 8.0)
    assert morning.azimuth < 0
    night = lighting.sun_position(SUMMER, 0.0)
    sky = lighting.sky_illuminance(night)
    assert not night.up and sky.direct_normal == 0 and sky.diffuse_horizontal == 0


def test_windowsill_gets_more_light_than_far_corner():
    sun = lighting.sun_position(WINTER, 12.0)
    sky = lighting.sky_illuminance(sun, 0.0)
    sill = lighting.light_at((room.WALL_X_IN + 0.15, 0.3, room.SILL_TOP + 0.25), sun, sky)
    corner = lighting.light_at((2.0, -1.7, 0.25), sun, sky)
    assert sill.in_sun
    assert not corner.in_sun
    assert sill.total > 20 * corner.total


def test_overcast_removes_direct_sun():
    sun = lighting.sun_position(WINTER, 12.0)
    sky = lighting.sky_illuminance(sun, 1.0)
    assert sky.direct_normal == 0
    assert lighting.light_at((room.WALL_X_IN + 0.15, 0.3, 1.1), sun, sky).direct == 0


def test_beam_patch_lies_inside_room():
    beam = lighting.beam_geometry(lighting.sun_position(WINTER, 12.0))
    assert beam is not None
    _, patch = beam
    for x, y in patch:
        assert room.WALL_X_IN - 1e-6 <= x <= room.ROOM_X[1] + 1e-6
        assert room.ROOM_Y[0] - 1e-6 <= y <= room.BACK_Y_IN + 1e-6


def test_day_profile_hours_add_up():
    p = lighting.day_profile((room.WALL_X_IN + 0.15, 0.3, 1.1), WINTER)
    assert p.direct_hours + p.indirect_hours + p.night_hours == pytest.approx(24.0)
    assert p.direct_hours > 0


def test_support_heights_and_snapping():
    assert room.support_height(*room.TABLE_CENTER) == room.TABLE_TOP
    assert room.support_height(room.WALL_X_IN + 0.1, 0.3) == room.SILL_TOP
    assert room.support_height(1.5, -1.0) == 0.0
    x, y, z = room.snap_to_room(-10, 10)
    assert (x, y) == (room.PLANT_LIMIT_X[0], room.PLANT_LIMIT_Y[1])


def test_drag_constraints_only_use_coordinate_letters():
    expr = room.drag_constraints()
    letters = {c for c in expr if c.isalpha()}
    assert letters <= {"x", "y", "z"}


def test_species_scores_prefer_light_for_sun_lovers():
    sp = plant_model.get_species("Cactus")
    sill = plant_model.evaluate_position((room.WALL_X_IN + 0.15, 0.3, 1.1), sp, SUMMER, 0.1)
    corner = plant_model.evaluate_position((2.0, -1.7, 0.25), sp, SUMMER, 0.1)
    assert sill.light_score > corner.light_score


def test_growth_request_matches_api_schema():
    sp = plant_model.get_species("Monstera")
    rep = plant_model.evaluate_position((-0.9, 0.3, 0.7), sp, WINTER, 0.3)
    payload = plant_model.growth_request(rep, 14, 20, 2, "yellow")
    assert set(payload) == {"days_passed", "avg_direct_light", "avg_indirect_light", "avg_nighttime", "avg_temp",
                            "min_temp", "max_temp", "times_watered", "initial_height", "color_before"}
    assert payload["color_before"] == [0, 1, 0, 0, 0]


def test_simulation_drying_and_watering(tmp_path):
    sim = Simulation(tmp_path)
    sim.state.auto_water = False
    sim.state.speed = 1.0
    before = sim.state.moisture
    sim.advance(5)
    assert sim.state.moisture < before
    res = sim.state.reservoir_l
    assert sim.water()
    assert sim.state.reservoir_l < res
    sim.save()
    assert Simulation(tmp_path).state.reservoir_l == pytest.approx(sim.state.reservoir_l)


def test_auto_watering_triggers_below_range(tmp_path):
    sim = Simulation(tmp_path)
    sim.state.speed = 1.0
    sim.state.moisture = sim.species.moisture_range[0] - 1
    assert sim.advance(1)


def test_parse_sensor_lines():
    assert parse_line("lux=812.5, temp=22.1, moisture=64") == {"lux": 812.5, "temp": 22.1, "moisture": 64.0}
    assert parse_line("812.5,22.1") == {"lux": 812.5, "temp": 22.1}
    assert parse_line("") == {}


def test_parse_light_files(tmp_path):
    arr = np.array([100, 200, np.nan, 300], dtype=np.float32)
    assert parse_light_file("x.bin", arr.tobytes()) == [100, 200, 300]
    path = tmp_path / "x.npz"
    np.savez(path, a=np.array([1.0, 2.0]), b=np.array([[3.0]]))
    assert parse_light_file("x.npz", path.read_bytes()) == [1.0, 2.0, 3.0]
    with pytest.raises(ValueError):
        parse_light_file("x.txt", b"1")


@pytest.mark.parametrize("name", ["Calibrachoa", "Snake plant", "Spider plant", "Monstera"])
def test_plant_geometry_is_valid(name):
    geo = plant_geometry.build(name, plant_model.get_species(name).form)
    n = len(geo.leaf_vertices)
    assert n > 0 and geo.leaf_faces
    assert all(0 <= i < n for f in geo.leaf_faces for i in f)
    m = len(geo.flower_vertices)
    assert all(0 <= i < m for f in geo.flower_faces for i in f)
