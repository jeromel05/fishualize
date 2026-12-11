"""Colour palettes and silhouettes based on fish species, for matplotlib.

A Python port of the R package fishualize by Nina M. D. Schiettekatte,
Simon J. Brandl and Jordan M. Casey (https://github.com/nschiett/fishualize).
Python port by Jérôme Lüscher.

Importing the package registers every palette as a matplotlib colormap named
``"fish.<Species>"`` (plus a reversed ``"fish.<Species>_r"``)::

    import fishualize
    plt.imshow(data, cmap="fish.Ostracion_cubicus")
"""

from .palettes import (
    CMAP_PREFIX,
    DEFAULT_OPTION,
    fish,
    fish_cmap,
    fish_cycler,
    fish_palettes,
    fishcolors,
)
from .plotting import fishualize
from .shapes import Fishape, add_fishape, fishapes, get_fishape

__version__ = "0.1.0"

__all__ = [
    "CMAP_PREFIX",
    "DEFAULT_OPTION",
    "Fishape",
    "add_fishape",
    "fish",
    "fish_cmap",
    "fish_cycler",
    "fish_palettes",
    "fishapes",
    "fishcolors",
    "fishualize",
    "get_fishape",
]

from .palettes import _register_colormaps

_register_colormaps()
del _register_colormaps
