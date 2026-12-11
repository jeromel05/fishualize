"""Fish colour palettes, colormaps and colour cycles."""

from __future__ import annotations

import csv
import difflib
from importlib.resources import files
from types import MappingProxyType
from typing import Mapping

import matplotlib as mpl
import numpy as np
from matplotlib import cycler
from matplotlib.colors import ListedColormap, to_rgb

from ._color import interpolate_lab, to_hex

__all__ = [
    "DEFAULT_OPTION",
    "CMAP_PREFIX",
    "fishcolors",
    "fish_palettes",
    "fish",
    "fish_cmap",
    "fish_cycler",
]

DEFAULT_OPTION = "Centropyge_loricula"
#: Registered colormaps are named ``CMAP_PREFIX + option``, e.g. ``fish.Coris_gaimard``.
CMAP_PREFIX = "fish."


def _load_fishcolors() -> Mapping[str, tuple[str, ...]]:
    palettes: dict[str, list[str]] = {}
    text = files("fishualize").joinpath("data/fishcolors.csv").read_text(encoding="utf-8")
    for row in csv.DictReader(text.splitlines()):
        palettes.setdefault(row["option"], []).append(row["hex"].lower())
    return MappingProxyType({k: tuple(v) for k, v in palettes.items()})


#: The anchor colours of every palette: ``{option: (hex, hex, ...)}``.
#: The Python counterpart of the R dataset ``fishcolors``.
fishcolors: Mapping[str, tuple[str, ...]] = _load_fishcolors()


def fish_palettes() -> list[str]:
    """Names of all available palettes, sorted alphabetically."""
    return sorted(fishcolors)


def _check_option(option: str) -> str:
    if not isinstance(option, str):
        raise TypeError(f"option must be a species name (str), not {type(option).__name__}")
    if option.startswith(CMAP_PREFIX):  # accept "fish.Coris_gaimard" too
        option = option[len(CMAP_PREFIX):]
    if option not in fishcolors:
        hint = difflib.get_close_matches(option, list(fishcolors), n=3)
        msg = f"Unknown, or possibly misspelled fish species: {option!r}."
        if hint:
            msg += f" Did you mean {', '.join(map(repr, hint))}?"
        raise ValueError(msg)
    return option


def fish(
    n: int,
    alpha: float = 1.0,
    begin: float = 0.0,
    end: float = 1.0,
    direction: int = 1,
    option: str = DEFAULT_OPTION,
) -> list[str]:
    """Return ``n`` colours equally spaced along a fish palette.

    The palette's anchor colours are joined by a smooth spline in CIELAB space,
    as in the R package, so ``fish(5)`` gives back the five anchor colours.

    Parameters
    ----------
    n
        Number of colours (``>= 0``).
    alpha
        Opacity in [0, 1]. Colours are ``#rrggbbaa`` when ``alpha < 1``.
    begin, end
        Part of the palette to use, each in [0, 1].
    direction
        ``1`` for the palette's order, ``-1`` to reverse it.
    option
        Fish species, e.g. ``"Coris_gaimard"``. See :func:`fish_palettes`.

    Returns
    -------
    list of str
        Hex colour codes, usable anywhere matplotlib accepts a colour.

    Examples
    --------
    >>> fish(3, option="Ostracion_cubicus")
    ['#0e1326', '#99732b', '#f7ed4c']
    """
    option = _check_option(option)
    if isinstance(n, bool) or not isinstance(n, (int, np.integer)) or n < 0:
        raise ValueError("n must be a non-negative integer")
    if not (0 <= begin <= 1 and 0 <= end <= 1):
        raise ValueError("begin and end must be in [0, 1]")
    if direction not in (1, -1):
        raise ValueError("direction must be 1 or -1")
    if not 0 <= alpha <= 1:
        raise ValueError("alpha must be in [0, 1]")
    if direction == -1:
        begin, end = end, begin
    if n == 0:
        return []
    anchors = np.array([to_rgb(h) for h in fishcolors[option]])
    rgb = interpolate_lab(anchors, np.linspace(begin, end, n))
    return to_hex(rgb, alpha)


def fish_cmap(
    option: str = DEFAULT_OPTION,
    n: int = 256,
    *,
    alpha: float = 1.0,
    begin: float = 0.0,
    end: float = 1.0,
    direction: int = 1,
    name: str | None = None,
) -> ListedColormap:
    """Build a matplotlib colormap from a fish palette.

    With the default ``n=256`` the colormap is effectively continuous (like R's
    ``scale_fill_fish()``). A small ``n`` gives a discrete colormap with ``n``
    distinct colours (like ``scale_fill_fish_d()``).

    Every palette is also registered by name on import, so
    ``cmap="fish.Coris_gaimard"`` (or ``"fish.Coris_gaimard_r"``) works too.
    """
    option = _check_option(option)
    if isinstance(n, bool) or not isinstance(n, (int, np.integer)) or n < 1:
        raise ValueError("n must be a positive integer")
    colors = fish(n, alpha=alpha, begin=begin, end=end, direction=direction, option=option)
    return ListedColormap(colors, name=name or f"{CMAP_PREFIX}{option}")


def fish_cycler(option: str = DEFAULT_OPTION, n: int = 5, **kwargs):
    """A colour cycle of ``n`` fish colours, for discrete data.

    Use it with ``ax.set_prop_cycle(fish_cycler(...))`` or
    ``plt.rcParams["axes.prop_cycle"] = fish_cycler(...)``. Extra keyword
    arguments (``alpha``, ``begin``, ``end``, ``direction``) go to :func:`fish`.
    """
    return cycler(color=fish(n, option=option, **kwargs))


def _register_colormaps() -> None:
    registry = mpl.colormaps
    for option in fishcolors:
        cmap = fish_cmap(option)
        for cm in (cmap, cmap.reversed()):
            if cm.name not in registry:
                registry.register(cm)
