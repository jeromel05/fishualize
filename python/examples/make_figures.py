"""Render the figures used in python/README.md.

    python examples/make_figures.py            # writes figures/*.png

Needs an internet connection the first time, for the fish silhouettes.
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

import fishualize as fz  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "figures"
OUT.mkdir(exist_ok=True)


def swatches():
    fig, axs = plt.subplots(2, 1, figsize=(6, 2.2), layout="constrained")
    fz.fishualize(ax=axs[0], title=True)
    fz.fishualize("Hypsypops_rubicundus", n=8, end=0.9, ax=axs[1], title=True)
    fig.savefig(OUT / "swatches.png", dpi=120)
    plt.close(fig)


def examples():
    rng = np.random.default_rng(42)
    fig, axs = plt.subplots(2, 2, figsize=(10, 7.5), layout="constrained")

    # Continuous colormap by name.
    ax = axs[0, 0]
    x, y = np.meshgrid(np.linspace(-3, 3, 300), np.linspace(-3, 3, 300))
    z = np.exp(-(x**2 + y**2) / 2) + 0.6 * np.exp(-((x - 1.5) ** 2 + (y + 1) ** 2))
    im = ax.imshow(z, cmap="fish.Ostracion_whitleyi_r", origin="lower", extent=(-3, 3, -3, 3))
    fig.colorbar(im, ax=ax, shrink=0.8)
    ax.set_title('imshow(..., cmap="fish.Ostracion_whitleyi_r")', fontsize=9, family="monospace")

    # Scatter with a continuous colour scale.
    ax = axs[0, 1]
    xs = rng.normal(size=300)
    ys = xs + rng.normal(scale=0.6, size=300)
    sc = ax.scatter(xs, ys, c=ys - xs, cmap=fz.fish_cmap("Hypsypops_rubicundus", direction=-1), s=25)
    fig.colorbar(sc, ax=ax, shrink=0.8)
    ax.set_title('fish_cmap("Hypsypops_rubicundus", direction=-1)', fontsize=9, family="monospace")

    # Discrete colours for categories, plus a silhouette in axes coordinates.
    ax = axs[1, 0]
    cats = ["Fair", "Good", "Very good", "Premium", "Ideal"]
    ax.bar(cats, [1610, 4906, 12082, 13791, 21551], color=fz.fish(5, option="Naso_lituratus"))
    ax.set_ylim(0, 25000)
    fz.add_fishape("Acanthuridae", "Naso_unicornis", 0.02, 0.35, 0.72, 0.98, scaled=True, ax=ax,
                   fill=fz.fish(5, option="Naso_lituratus")[2])
    ax.set_title('bar(..., color=fish(5, option="Naso_lituratus"))', fontsize=9, family="monospace")

    # Colour cycle for lines, plus a silhouette in data coordinates.
    ax = axs[1, 1]
    ax.set_prop_cycle(fz.fish_cycler("Coris_gaimard", n=4))
    t = np.linspace(0, 10, 200)
    for k in range(4):
        ax.plot(t, np.sin(t + k) + 0.3 * k, lw=2.5, label=f"series {k + 1}")
    ax.legend(loc="lower left", fontsize=8)
    ax.set_ylim(-1.5, 3.5)
    fz.add_fishape("Labridae", "Coris_gaimard", 6.5, 10, 2.0, 3.4, ax=ax, alpha=0.35,
                   fill=fz.fish(4, option="Coris_gaimard")[1], flip=True)
    ax.set_title('set_prop_cycle(fish_cycler("Coris_gaimard", n=4))', fontsize=9, family="monospace")

    fig.savefig(OUT / "examples.png", dpi=110)
    plt.close(fig)


def gallery(ncols=5):
    names = fz.fish_palettes()
    nrows = -(-len(names) // ncols)
    fig, axs = plt.subplots(nrows, ncols, figsize=(3 * ncols, 0.42 * nrows), layout="constrained")
    for ax in axs.flat:
        ax.set_axis_off()
    strip = np.linspace(0, 1, 256)[None, :]
    for ax, name in zip(axs.T.flat, names):
        ax.imshow(strip, cmap=f"fish.{name}", aspect="auto")
        ax.set_title(name, fontsize=7.5, pad=2, loc="left")
    fig.savefig(OUT / "palettes.png", dpi=90)
    plt.close(fig)


if __name__ == "__main__":
    swatches()
    examples()
    gallery()
    print(f"figures written to {OUT}")
