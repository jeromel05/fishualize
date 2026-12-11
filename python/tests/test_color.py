import numpy as np
import pytest

from fishualize._color import fmm_spline, lab_to_srgb, srgb_to_lab, to_hex


def test_lab_roundtrip():
    rgb = np.random.default_rng(0).random((500, 3))
    assert np.allclose(lab_to_srgb(srgb_to_lab(rgb)), rgb, atol=1e-10)


def test_lab_reference_values():
    # White, black and pure sRGB red (standard D65 values).
    lab = srgb_to_lab(np.array([[1, 1, 1], [0, 0, 0], [1, 0, 0]], dtype=float))
    assert np.allclose(lab[0], [100, 0, 0], atol=1e-6)
    assert np.allclose(lab[1], [0, 0, 0], atol=1e-6)
    assert np.allclose(lab[2], [53.24, 80.09, 67.20], atol=0.02)


def test_lab_to_srgb_clips_out_of_gamut():
    rgb = lab_to_srgb(np.array([[50, 200, -200], [120, 0, 0]], dtype=float))
    assert rgb.min() >= 0 and rgb.max() <= 1


@pytest.mark.parametrize("x", [np.linspace(0, 1, 5), np.array([0, 0.1, 0.5, 0.6, 1.0, 1.7])])
def test_fmm_reproduces_cubics(x):
    def cubic(t):
        return 2 - 3 * t + 0.5 * t**2 + 4 * t**3

    spline = fmm_spline(x, cubic(x))
    u = np.linspace(x[0], x[-1], 101)
    assert np.allclose(spline(u), cubic(u))


def test_fmm_interpolates_and_handles_columns():
    x = np.linspace(0, 1, 5)
    y = np.random.default_rng(1).random((5, 3))
    spline = fmm_spline(x, y)
    assert np.allclose(spline(x), y)
    assert spline(np.array([0.3, 0.7])).shape == (2, 3)
    for k in range(3):
        assert np.allclose(fmm_spline(x, y[:, k])(0.3), spline(0.3)[k])


def test_fmm_few_points():
    assert np.allclose(fmm_spline([0, 1], [1, 3])([0, 0.25, 1]), [1, 1.5, 3])
    three = fmm_spline([0, 0.5, 1], [0, 1, 0])
    assert np.allclose(three([0, 0.5, 1]), [0, 1, 0])


def test_to_hex_rounds_half_up():
    assert to_hex(np.array([[0.5 / 255, 1.5 / 255, 1.0]])) == ["#0102ff"]
    assert to_hex(np.array([[0, 0, 0]]), alpha=0.5) == ["#00000080"]
