from pathlib import Path

import numpy as np
import pytest

from compression import (
    cumulative_sums,
    inverse_cumulative_sums,
    map_errors,
    merge_channels,
    predict_errors,
    prepare_image,
    reconstruct_from_errors,
    restore_image,
    split_channels,
    unmap_errors,
)

ROOT = Path(__file__).resolve().parents[1]
PHOTOS = sorted(
    [p for p in (ROOT / "ui" / "test_photos").glob("*") if p.is_file()]
    + [p for p in (ROOT / "Calibrachoa").glob("*") if p.is_file()]
)


def test_med_predictor_cases():
    # a=10 (levo), b=20 (zgoraj), c (zgoraj levo)
    for c, expected in [(25, 10), (5, 20), (15, 15)]:
        img = np.array([[c, 20], [10, 0]], dtype=np.uint8)
        errors = predict_errors(img)
        assert 0 - errors[3] == expected


def test_edges():
    img = np.array([[7, 9, 4], [3, 0, 0]], dtype=np.uint8)
    errors = predict_errors(img)
    assert errors[0] == 7
    assert errors[1] == 9 - 7
    assert errors[2] == 4 - 9
    assert errors[3] == 3 - 7


def test_mapping_examples():
    errors = np.array([5, 0, 1, -1, 2, -2, -10])
    mapped = map_errors(errors)
    assert mapped.tolist() == [5, 0, 2, 1, 4, 3, 19]
    assert unmap_errors(mapped).tolist() == errors.tolist()


def test_cumulative_sums_nondecreasing():
    mapped = np.array([3, 0, 4, 1, 0, 7])
    sums = cumulative_sums(mapped)
    assert sums.tolist() == [3, 3, 7, 8, 8, 15]
    assert np.all(np.diff(sums) >= 0)
    assert inverse_cumulative_sums(sums).tolist() == mapped.tolist()


@pytest.mark.parametrize("shape", [(1, 1), (1, 17), (13, 1), (31, 47)])
def test_predictor_roundtrip_random(shape):
    rng = np.random.default_rng(0)
    img = rng.integers(0, 256, size=shape, dtype=np.uint8)
    errors = predict_errors(img)
    rec = reconstruct_from_errors(errors, shape[1], shape[0])
    assert np.array_equal(rec, img)


@pytest.mark.parametrize("mode", ["rgb", "decorr"])
def test_color_roundtrip(mode):
    rng = np.random.default_rng(1)
    img = rng.integers(0, 256, size=(9, 11, 3), dtype=np.uint8)
    assert np.array_equal(merge_channels(split_channels(img, mode), mode), img)


@pytest.mark.parametrize("mode", ["rgb", "decorr"])
def test_full_roundtrip_random(mode):
    rng = np.random.default_rng(2)
    img = rng.integers(0, 256, size=(24, 37, 3), dtype=np.uint8)
    prep = prepare_image(img, mode)
    for ch in prep.channels:
        assert ch.first >= 0
        assert np.all(np.diff(ch.sums) >= 0)
        assert ch.count == 24 * 37
    assert np.array_equal(restore_image(prep), img)


def test_gray_roundtrip():
    img = np.tile(np.arange(64, dtype=np.uint8), (20, 1))
    prep = prepare_image(img)
    assert prep.mode == "gray"
    assert np.array_equal(restore_image(prep), img)


@pytest.mark.skipif(not PHOTOS, reason="ni testnih fotografij")
@pytest.mark.parametrize("path", PHOTOS[:2], ids=lambda p: p.name)
def test_plant_photo_roundtrip(path):
    from PIL import Image

    img = np.asarray(Image.open(path).convert("RGB"))[:200, :200]
    prep = prepare_image(img, "decorr")
    assert np.array_equal(restore_image(prep), img)
