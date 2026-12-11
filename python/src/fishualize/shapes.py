"""Fish silhouettes from https://github.com/simonjbrandl/fishape.

The images are not bundled. They are downloaded on first use and cached in
``$FISHUALIZE_CACHE_DIR`` (default: a ``fishualize`` folder inside
matplotlib's cache directory).
"""

from __future__ import annotations

import difflib
import functools
import io
import json
import os
import re
import urllib.error
import urllib.request
import warnings
from pathlib import Path
from typing import NamedTuple

import matplotlib as mpl
import matplotlib.image as mimage
import numpy as np
from matplotlib.colors import to_rgba
from matplotlib.transforms import Bbox

__all__ = ["Fishape", "fishapes", "add_fishape", "get_fishape", "cache_dir"]

_REPO = "simonjbrandl/fishape"
_LISTING_URL = f"https://api.github.com/repos/{_REPO}/contents/shapes"
_RAW_URL = f"https://raw.githubusercontent.com/{_REPO}/master/shapes/"
_TIMEOUT = 10
_HEADERS = {"User-Agent": "fishualize-python"}
_NAME = re.compile(r"[A-Za-z][A-Za-z0-9_.-]*")


class Fishape(NamedTuple):
    """One available silhouette."""

    family: str
    option: str


def cache_dir() -> Path:
    """Folder where downloaded silhouettes are kept."""
    env = os.environ.get("FISHUALIZE_CACHE_DIR")
    return Path(env) if env else Path(mpl.get_cachedir()) / "fishualize"


def _get(url: str) -> bytes:
    req = urllib.request.Request(url, headers=_HEADERS)
    with urllib.request.urlopen(req, timeout=_TIMEOUT) as resp:
        return resp.read()


@functools.lru_cache(maxsize=1)
def _listing() -> tuple[Fishape, ...]:
    entries = json.loads(_get(_LISTING_URL))
    shapes = []
    for entry in entries:
        stem, ext = os.path.splitext(entry["name"])
        if ext.lower() != ".png" or "_" not in stem:
            continue
        family, species = stem.split("_", 1)
        shapes.append(Fishape(family, species.replace(".", "_")))
    return tuple(sorted(shapes))


def fishapes() -> list[Fishape]:
    """List the available silhouettes as ``(family, option)`` pairs.

    Needs an internet connection (one GitHub API request per session).
    """
    return list(_listing())


def _filename(family: str, option: str) -> str:
    for value in (family, option):
        if not _NAME.fullmatch(value):
            raise ValueError(f"Invalid family or species name: {value!r}")
    return f"{family}_{option.replace('_', '.')}.png"


def _unknown_shape_error(family: str, option: str) -> ValueError:
    try:
        shapes = _listing()
    except (OSError, ValueError):  # no network, or a malformed API reply
        return ValueError(f"No silhouette found for {option!r} in family {family!r}.")
    families = sorted({s.family for s in shapes})
    if family not in families:
        hint = difflib.get_close_matches(family, families, n=3)
        msg = f"Family {family!r} is not available or misspelled."
    else:
        in_family = [s.option for s in shapes if s.family == family]
        hint = difflib.get_close_matches(option, in_family, n=3) or in_family[:5]
        msg = f"Species {option!r} is not available for family {family!r}."
    if hint:
        msg += f" Did you mean {', '.join(map(repr, hint))}?"
    return ValueError(msg)


def get_fishape(family: str = "Pomacanthidae", option: str | None = "Centropyge_loricula") -> np.ndarray:
    """Return a silhouette as an alpha mask (2-D float array in [0, 1]).

    ``1`` is fully inside the fish, ``0`` is background. With ``option=None``,
    the first species available for ``family`` is used.

    Raises ``ValueError`` for an unknown family or species, and ``OSError``
    (e.g. ``urllib.error.URLError``) when the image cannot be downloaded.
    """
    if option is None:
        matches = [s.option for s in _listing() if s.family == family]
        if not matches:
            raise _unknown_shape_error(family, "")
        option = matches[0]
    fname = _filename(family, option)
    path = cache_dir() / fname
    if path.exists():
        try:
            return _silhouette_mask(mimage.imread(path, format="png"))
        except Exception:  # corrupt cache entry (PIL may raise SyntaxError): fetch again
            path.unlink(missing_ok=True)
    try:
        data = _get(_RAW_URL + fname)
    except urllib.error.HTTPError as err:
        if err.code == 404:
            raise _unknown_shape_error(family, option) from None
        raise
    mask = _silhouette_mask(mimage.imread(io.BytesIO(data), format="png"))
    try:  # cache only images that decoded; caching is best-effort
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".part")
        tmp.write_bytes(data)
        tmp.replace(path)
    except OSError:
        pass
    return mask


def _silhouette_mask(img: np.ndarray) -> np.ndarray:
    """Turn a silhouette image into an alpha mask.

    Most fishape images are black fish on a transparent background, but a few
    are white fish with a grey outline, or greyscale without transparency. As
    in the R package, the most common opaque colour is taken to be the fish;
    each pixel is weighted by its opacity and its closeness to that colour,
    which keeps the antialiased edges. Images without transparency use the
    border colour as the background instead.
    """
    img = np.asarray(img, dtype=float)
    if img.ndim == 2:
        lum, alpha = img, np.ones_like(img)
    elif img.shape[-1] == 2:  # grey + alpha
        lum, alpha = img[..., 0], img[..., 1]
    else:
        lum = img[..., :3].mean(axis=-1)
        alpha = img[..., 3] if img.shape[-1] == 4 else np.ones(img.shape[:2])
    if alpha.min() > 0.99:
        # No transparency: the background is the colour along the border.
        border = np.concatenate([lum[0], lum[-1], lum[:, 0], lum[:, -1]])
        contrast = np.abs(lum - np.median(border))
        return np.clip(contrast / max(contrast.max(), 1e-12), 0, 1)
    opaque = alpha > 0.5
    if not opaque.any():
        return alpha
    levels, counts = np.unique(np.round(lum[opaque] * 255), return_counts=True)
    body = levels[np.argmax(counts)] / 255
    return alpha * np.clip(1 - np.abs(lum - body), 0, 1)


def add_fishape(
    family: str = "Pomacanthidae",
    option: str | None = "Centropyge_loricula",
    xmin: float | None = None,
    xmax: float | None = None,
    ymin: float | None = None,
    ymax: float | None = None,
    *,
    scaled: bool = False,
    fill="black",
    alpha: float = 1.0,
    ax=None,
    flip: bool = False,
    keep_aspect: bool = True,
    zorder: float = 0.5,
    **kwargs,
):
    """Add a fish silhouette to a plot.

    Parameters
    ----------
    family, option
        Family and species of the silhouette, see :func:`fishapes`. With
        ``option=None`` the family's first species is used.
    xmin, xmax, ymin, ymax
        Box to place the silhouette in. Data coordinates by default; axes
        fractions (0 to 1) when ``scaled=True``. A bound left as ``None`` is the
        edge of the axes, so by default the fish fills the whole panel.
    scaled
        Interpret the bounds as fractions of the axes rather than data values.
        Unlike in R, no ``xlim``/``ylim`` is needed.
    fill, alpha
        Colour and opacity of the silhouette.
    ax
        Axes to draw on; defaults to the current axes.
    flip
        Mirror the fish horizontally, to make it face the other way.
    keep_aspect
        Keep the image's proportions, centred in the box (as R does). Set to
        ``False`` to stretch the fish to fill the box.
    zorder
        Drawing order; the default puts the fish behind lines and markers.
    **kwargs
        Passed to :class:`matplotlib.image.BboxImage`, e.g. ``interpolation``.

    Returns
    -------
    matplotlib.image.BboxImage or None
        The silhouette, or ``None`` (with a warning) if it could not be
        downloaded, so a figure still renders offline.
    """
    import matplotlib.pyplot as plt

    ax = ax if ax is not None else plt.gca()
    for v in (xmin, xmax, ymin, ymax):
        if scaled and v is not None and not 0 <= v <= 1:
            raise ValueError("with scaled=True, xmin, xmax, ymin and ymax must lie in [0, 1]")
    try:
        mask = get_fishape(family, option)
    except (OSError, json.JSONDecodeError) as err:
        warnings.warn(f"Could not download fish silhouette: {err}", stacklevel=2)
        return None
    if flip:
        mask = mask[:, ::-1]
    rgba = np.empty(mask.shape + (4,))
    rgba[..., :3] = to_rgba(fill)[:3]
    rgba[..., 3] = mask * to_rgba(fill, alpha)[3]

    def window_extent(renderer=None):
        if scaled:
            lo = (0.0 if xmin is None else xmin, 0.0 if ymin is None else ymin)
            hi = (1.0 if xmax is None else xmax, 1.0 if ymax is None else ymax)
            trans = ax.transAxes
        else:
            (x0, x1), (y0, y1) = ax.get_xlim(), ax.get_ylim()
            lo = (x0 if xmin is None else xmin, y0 if ymin is None else ymin)
            hi = (x1 if xmax is None else xmax, y1 if ymax is None else ymax)
            trans = ax.transData
        (dx0, dy0), (dx1, dy1) = trans.transform([lo, hi])
        left, right = sorted((dx0, dx1))
        bottom, top = sorted((dy0, dy1))
        width, height = right - left, top - bottom
        if keep_aspect and width > 0 and height > 0:
            h_img, w_img = mask.shape
            s = min(width / w_img, height / h_img)
            left += (width - s * w_img) / 2
            bottom += (height - s * h_img) / 2
            width, height = s * w_img, s * h_img
        return Bbox.from_bounds(left, bottom, width, height)

    kwargs.setdefault("interpolation", "antialiased")
    kwargs.setdefault("origin", "upper")
    image = mimage.BboxImage(window_extent, zorder=zorder, **kwargs)
    image.set_data(rgba)
    ax.add_artist(image)
    return image
