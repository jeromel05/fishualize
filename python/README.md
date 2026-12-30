# fishualize for Python

Colour palettes and silhouettes based on fish species, for matplotlib.

This is a Python port of the R package
[fishualize](https://github.com/nschiett/fishualize) by Nina M. D.
Schiettekatte, Simon J. Brandl and Jordan M. Casey. It ships the same 175
palettes and produces the same colours as `fishualize::fish()` in R.

![Examples](figures/examples.png)

## Installation

```bash
pip install "git+https://github.com/jeromel05/fishualize@python-port#subdirectory=python"
```

It needs only NumPy and matplotlib.

## Quick start

```python
import matplotlib.pyplot as plt
import fishualize as fz

# 1. Every palette is a registered colormap: "fish.<Species>" (and "_r" to reverse)
plt.imshow(data, cmap="fish.Ostracion_cubicus")

# 2. A list of n hex colours, usable anywhere matplotlib (or seaborn) takes colours
fz.fish(5, option="Naso_lituratus")
# ['#27253b', '#626175', '#90b3fa', '#e9ef6f', '#ff9100']

# 3. A customised colormap: part of a palette, reversed, or with n discrete colours
cmap = fz.fish_cmap("Hypsypops_rubicundus", begin=0.2, end=0.9, direction=-1)
cmap5 = fz.fish_cmap("Coris_gaimard", n=5)

# 4. A colour cycle for lines and other categorical plots
ax.set_prop_cycle(fz.fish_cycler("Coris_gaimard", n=4))

# 5. Look at a palette, or list them all
fz.fishualize("Zanclus_cornutus", n=8)
fz.fish_palettes()
```

![Swatches](figures/swatches.png)

### Fish silhouettes

`add_fishape()` draws a silhouette from the
[fishape](https://github.com/simonjbrandl/fishape) collection, recoloured.
Images are downloaded on first use and cached.

```python
# in data coordinates
fz.add_fishape("Acanthuridae", "Naso_unicornis", xmin=2, xmax=6, ymin=1, ymax=3,
               fill=fz.fish(5, option="Naso_lituratus")[2], alpha=0.8)

# in axes fractions (0 to 1); no need to pass xlim/ylim as in R
fz.add_fishape("Pomacanthidae", "Centropyge_loricula", 0.7, 1, 0.7, 1, scaled=True)

fz.fishapes()   # list the available (family, option) pairs
```

The silhouette keeps its proportions inside the box (`keep_aspect=False`
stretches it). `flip=True` makes the fish face the other way. It does not
change the axis limits. Without an internet connection the function warns
and returns `None`, so the rest of the figure still renders.

## From R to Python

| R | Python |
|---|---|
| `fish(n, alpha, begin, end, direction, option)` | `fish(n, alpha, begin, end, direction, option)` (same arguments) |
| `fish_palettes()` | `fish_palettes()` |
| `fishcolors` dataset | `fishcolors` (dict: option → anchor hex codes) |
| `fishualize(option, n, ...)` | `fishualize(option, n, ax=None, ...)` |
| `scale_fill_fish()`, `scale_colour_fish()` | `cmap="fish.<Species>"` or `cmap=fish_cmap(...)` |
| `scale_fill_fish_d()`, `scale_colour_fish_d()` | `color=fish(n, ...)`, `fish_cycler(...)` or `fish_cmap(..., n=k)` |
| `fish_pal(...)` | `functools.partial(fish, option=...)` |
| `fishapes()` | `fishapes()` |
| `add_fishape(family, option, xmin, ...)` | `add_fishape(family, option, xmin, ..., ax=None)` |

## All palettes

![All palettes](figures/palettes.png)

## How the colours are made

Each palette has five anchor colours (`data/fishcolors.csv`, shared with the
R package). `fish(n)` places a cubic spline through them in CIELAB space,
which is closer to how we see colour than RGB, and samples it at `n` equally
spaced points. The spline is the Forsythe–Malcolm–Moler (FMM) spline that R's
`colorRamp(space = "Lab", interpolate = "spline")` uses, so the output matches
the R package (checked against the swatches in the R README). Out-of-gamut
colours are clipped, as in R.

## Development

```bash
cd python
pip install -e ".[test]"
pytest -m "not network"          # offline tests
pytest                           # also downloads one silhouette
python examples/make_figures.py  # regenerate figures/*.png
```

`src/fishualize/data/fishcolors.csv` is a copy of the R package's
`data/fishcolors.csv`. When a palette is added there, copy the file over; a
test fails if the two differ.

## Licence and credits

GPL-2, like the R package. Palettes by Nina M. D. Schiettekatte, Simon J.
Brandl and Jordan M. Casey. Python port by Jérôme Lüscher. Silhouettes from
[simonjbrandl/fishape](https://github.com/simonjbrandl/fishape); they are
fetched at run time, not bundled.
