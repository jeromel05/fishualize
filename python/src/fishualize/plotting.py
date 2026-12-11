"""Quick look at a palette."""

from __future__ import annotations

import numpy as np
from matplotlib.colors import ListedColormap

from .palettes import DEFAULT_OPTION, _check_option, fish

__all__ = ["fishualize"]


def fishualize(option: str = DEFAULT_OPTION, n: int = 5, ax=None, *, title: bool = False, **kwargs):
    """Draw ``n`` colours of a fish palette as a strip of swatches.

    Parameters
    ----------
    option
        Fish species, see :func:`fishualize.fish_palettes`.
    n
        Number of colours to show.
    ax
        Axes to draw on; defaults to the current axes.
    title
        Put the species name above the swatches.
    **kwargs
        ``alpha``, ``begin``, ``end`` or ``direction``, passed to :func:`fishualize.fish`.

    Returns
    -------
    matplotlib.axes.Axes
    """
    import matplotlib.pyplot as plt

    if n < 1:
        raise ValueError("n must be at least 1")
    option = _check_option(option)
    ax = ax if ax is not None else plt.gca()
    colors = fish(n, option=option, **kwargs)
    ax.imshow(
        np.arange(n)[None, :],
        cmap=ListedColormap(colors),
        vmin=-0.5,
        vmax=n - 0.5,
        aspect="auto",
        interpolation="nearest",
    )
    ax.set_axis_off()
    if title:
        ax.set_title(option.replace("_", " "), fontstyle="italic")
    return ax
