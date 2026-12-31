# fishualize for Python

[![Tests](https://github.com/jeromel05/fishualize/actions/workflows/python.yml/badge.svg?branch=python-port)](https://github.com/jeromel05/fishualize/actions/workflows/python.yml)

**Colour your matplotlib plots like a fish.** 175 colour palettes, each based on a fish species, plus fish silhouettes to put on your figures.

This is a Python port of the R package [fishualize](https://github.com/nschiett/fishualize) by Nina M. D. Schiettekatte, Simon J. Brandl and Jordan M. Casey. The palettes are theirs, and `fish()` gives the same colours here as in R.

![Four example plots: a heat map, a scatter plot, a bar chart and a line chart, each in the colours of one fish species, two of them with a fish silhouette](python/figures/examples.png)

## Install

```bash
pip install "git+https://github.com/jeromel05/fishualize@python-port#subdirectory=python"
```

It needs Python 3.10 or newer, and installs only NumPy and matplotlib. The port is not on PyPI: `pip install fishualize` gets a different, older package.

## Try it

```python
import matplotlib.pyplot as plt
import numpy as np
import fishualize as fz

fig, (left, right) = plt.subplots(1, 2, figsize=(9, 3.5))

# Every palette is a matplotlib colormap: "fish.<Species>", with "_r" to reverse it
left.imshow(np.random.rand(20, 20), cmap="fish.Ostracion_cubicus")

# Or take a few colours from a palette, for bars, lines or categories
colours = fz.fish(5, option="Naso_lituratus")
right.bar(["A", "B", "C", "D", "E"], [2, 5, 12, 14, 21], color=colours)

# Add the fish itself (downloaded the first time you use it)
fz.add_fishape("Acanthuridae", "Naso_unicornis", 0.05, 0.45, 0.65, 0.95,
               scaled=True, ax=right, fill=colours[2])

plt.show()
```

The [Python guide](python/README.md) covers the rest: discrete colormaps, colour cycles, silhouettes, and a table that translates each R function to Python.

## Pick a fish

`fz.fish_palettes()` lists all the names, and `fz.fishualize("Zanclus_cornutus")` shows one palette.

![All 175 palettes, each with the name of its species](python/figures/palettes.png)

Not every palette suits every plot. For values that run from low to high, choose one that goes steadily from dark to light, such as `Ostracion_whitleyi`. The palettes with many hues work better for categories.

## What is in this repository

| Folder | Contents |
|---|---|
| [`python/`](python) | The Python package, with its tests and examples |
| Everything else | The original R package; see [its README](README-R.md) |

For the R package, go to [nschiett/fishualize](https://github.com/nschiett/fishualize) or its [website](https://nschiett.github.io/fishualize/).

## Credits and licence

- **Palettes and R package:** Nina M. D. Schiettekatte, Simon J. Brandl and Jordan M. Casey
- **Silhouettes:** [fishape](https://github.com/simonjbrandl/fishape), downloaded when you use them
- **Python port:** Jérôme Lüscher

[GPL-2](python/LICENSE), like the R package.
