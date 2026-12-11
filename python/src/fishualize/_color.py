"""Colour maths: sRGB <-> CIELAB and the FMM cubic spline.

Together these reproduce R's
``grDevices::colorRamp(colors, space = "Lab", interpolate = "spline")``,
which is what the R package uses to stretch five anchor colours into a
palette of any length. Only NumPy is needed.
"""

from __future__ import annotations

import numpy as np

# --- sRGB (IEC 61966-2-1) and CIELAB, as in R's grDevices::convertColor -------

#: Chromaticities (x, y) of the sRGB primaries and the D65 white point.
_PRIMARIES = np.array([[0.64, 0.33], [0.30, 0.60], [0.15, 0.06]])
_D65 = np.array([0.3127, 0.3290])


def _xy_to_xyz(xy: np.ndarray) -> np.ndarray:
    x, y = xy[..., 0], xy[..., 1]
    return np.stack([x / y, np.ones_like(x), (1 - x - y) / y], axis=-1)


_WHITE = _xy_to_xyz(_D65)
# Linear-RGB -> XYZ matrix derived from the primaries, scaled so that
# RGB (1, 1, 1) maps onto the white point.
_P = _xy_to_xyz(_PRIMARIES).T
_RGB2XYZ = _P * np.linalg.solve(_P, _WHITE)
_XYZ2RGB = np.linalg.inv(_RGB2XYZ)

# Exact CIE constants.
_EPS = 216 / 24389
_KAPPA = 24389 / 27


def srgb_to_lab(rgb: np.ndarray) -> np.ndarray:
    """Convert sRGB values in [0, 1] (shape ``(..., 3)``) to CIELAB (D65)."""
    rgb = np.asarray(rgb, dtype=float)
    lin = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    xyz = lin @ _RGB2XYZ.T / _WHITE
    f = np.where(xyz > _EPS, np.cbrt(xyz), (_KAPPA * xyz + 16) / 116)
    return np.stack(
        [116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])],
        axis=-1,
    )


def lab_to_srgb(lab: np.ndarray) -> np.ndarray:
    """Convert CIELAB (D65) to sRGB, clipping out-of-gamut values to [0, 1]."""
    lab = np.asarray(lab, dtype=float)
    L, a, b = lab[..., 0], lab[..., 1], lab[..., 2]
    yr = np.where(L < _KAPPA * _EPS, L / _KAPPA, ((L + 16) / 116) ** 3)
    fy = np.where(yr <= _EPS, (_KAPPA * yr + 16) / 116, (L + 16) / 116)
    fx, fz = a / 500 + fy, fy - b / 200
    xr = np.where(fx**3 <= _EPS, (116 * fx - 16) / _KAPPA, fx**3)
    zr = np.where(fz**3 <= _EPS, (116 * fz - 16) / _KAPPA, fz**3)
    lin = (np.stack([xr, yr, zr], axis=-1) * _WHITE) @ _XYZ2RGB.T
    with np.errstate(invalid="ignore"):  # negative values take the linear branch
        rgb = np.where(lin <= 0.0031308, 12.92 * lin, 1.055 * lin ** (1 / 2.4) - 0.055)
    return np.clip(rgb, 0.0, 1.0)


# --- Forsythe, Malcolm & Moler cubic spline (R: stats::splinefun "fmm") ------


def fmm_spline(x: np.ndarray, y: np.ndarray):
    """Fit an FMM cubic spline through ``(x, y)``; return an evaluator.

    The FMM spline fits an exact cubic through the first four and the last four
    points to fix the end conditions, so it reproduces any cubic exactly. This
    is R's default ``splinefun`` method; SciPy has no equivalent end condition.

    ``y`` may have shape ``(n,)`` or ``(n, k)`` to fit ``k`` curves at once.
    """
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    squeeze = y.ndim == 1
    if squeeze:
        y = y[:, None]
    n = len(x)
    if n < 2:
        raise ValueError("need at least two points")
    if np.any(np.diff(x) <= 0):
        raise ValueError("x must be strictly increasing")

    h = np.diff(x)
    if n == 2:  # straight line
        b = np.repeat((y[1:] - y[:1]) / h[0], 2, axis=0)
        c = np.zeros_like(y)
        d = np.zeros_like(y)
    else:
        # Tridiagonal system for the second-derivative-like coefficients `s`.
        diag = np.empty(n)
        s = np.zeros_like(y)
        s[1] = (y[1] - y[0]) / h[0]
        for i in range(1, n - 1):
            diag[i] = 2 * (h[i - 1] + h[i])
            s[i + 1] = (y[i + 1] - y[i]) / h[i]
            s[i] = s[i + 1] - s[i]
        # End conditions: third derivatives from divided differences.
        diag[0], diag[-1] = -h[0], -h[-1]
        s[0] = s[-1] = 0.0
        if n > 3:
            s0 = s[2] / (x[3] - x[1]) - s[1] / (x[2] - x[0])
            sn = s[-2] / (x[-1] - x[-3]) - s[-3] / (x[-2] - x[-4])
            s[0] = s0 * h[0] ** 2 / (x[3] - x[0])
            s[-1] = -sn * h[-1] ** 2 / (x[-1] - x[-4])
        # Forward elimination and back substitution.
        for i in range(1, n):
            t = h[i - 1] / diag[i - 1]
            diag[i] -= t * h[i - 1]
            s[i] -= t * s[i - 1]
        s[-1] /= diag[-1]
        for i in range(n - 2, -1, -1):
            s[i] = (s[i] - h[i] * s[i + 1]) / diag[i]
        # Polynomial coefficients on each interval.
        hc = h[:, None]
        b = np.empty_like(y)
        b[:-1] = np.diff(y, axis=0) / hc - hc * (s[1:] + 2 * s[:-1])
        b[-1] = (y[-1] - y[-2]) / h[-1] + h[-1] * (s[-2] + 2 * s[-1])
        d = np.empty_like(y)
        d[:-1] = np.diff(s, axis=0) / hc
        d[-1] = d[-2]
        c = 3 * s

    def evaluate(u):
        u = np.asarray(u, dtype=float)
        i = np.clip(np.searchsorted(x, u, side="right") - 1, 0, n - 1)
        dx = (u - x[i])[..., None]
        out = y[i] + dx * (b[i] + dx * (c[i] + dx * d[i]))
        return out[..., 0] if squeeze else out

    return evaluate


# --- Public helpers -----------------------------------------------------------


def interpolate_lab(anchors_rgb: np.ndarray, positions: np.ndarray) -> np.ndarray:
    """Sample a spline through ``anchors_rgb`` (equally spaced on [0, 1]) in Lab.

    Returns sRGB values in [0, 1] with shape ``(len(positions), 3)``.
    """
    anchors_rgb = np.asarray(anchors_rgb, dtype=float)
    lab = srgb_to_lab(anchors_rgb)
    if len(lab) == 1:
        out = np.repeat(lab, len(positions), axis=0)
    else:
        spline = fmm_spline(np.linspace(0, 1, len(lab)), lab)
        out = spline(positions)
    return lab_to_srgb(out)


def to_hex(rgb: np.ndarray, alpha: float = 1.0) -> list[str]:
    """Format sRGB rows as ``#rrggbb`` (or ``#rrggbbaa`` when ``alpha < 1``).

    Rounds half up, like R's ``rgb()``.
    """
    rgb = np.asarray(rgb, dtype=float)
    ints = np.floor(255 * rgb + 0.5).astype(int)
    if alpha < 1:
        a = int(np.floor(255 * alpha + 0.5))
        return [f"#{r:02x}{g:02x}{b:02x}{a:02x}" for r, g, b in ints]
    return [f"#{r:02x}{g:02x}{b:02x}" for r, g, b in ints]
