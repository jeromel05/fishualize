from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib as mpl  # noqa: E402
import numpy as np  # noqa: E402
import pytest  # noqa: E402
from matplotlib.colors import to_rgb, to_rgba  # noqa: E402

import fishualize as fz  # noqa: E402

REPO_CSV = Path(__file__).resolve().parents[2] / "data" / "fishcolors.csv"


def rgb255(colors):
    return np.array([np.array(to_rgb(c)) * 255 for c in colors])


def test_palette_list():
    names = fz.fish_palettes()
    assert len(names) == 175
    assert names == sorted(names)
    assert all(len(v) == 5 for v in fz.fishcolors.values())


@pytest.mark.skipif(not REPO_CSV.exists(), reason="not inside the R repository")
def test_bundled_csv_matches_r_package():
    bundled = Path(fz.__file__).parent / "data" / "fishcolors.csv"
    assert bundled.read_bytes() == REPO_CSV.read_bytes(), (
        "python/src/fishualize/data/fishcolors.csv is out of date: copy data/fishcolors.csv"
    )


@pytest.mark.parametrize("option", fz.fish_palettes())
def test_five_colours_are_the_anchors(option):
    got = rgb255(fz.fish(5, option=option))
    want = rgb255(fz.fishcolors[option])
    assert np.abs(got - want).max() <= 1


# Colours sampled from the swatches the R package rendered for its README
# (README_files/figure-markdown_github/tldr_vis-*.png).
R_REFERENCE = [
    (dict(n=5), ["#8f1d1e", "#ea3228", "#ffc737", "#3e52a1", "#000000"]),
    (
        dict(n=8, option="Hypsypops_rubicundus", end=0.9),
        ["#0c59fe", "#00bbff", "#37e1f5", "#d1df83", "#ffc300", "#ff9900", "#f96a0d", "#f33b1f"],
    ),
]


@pytest.mark.parametrize("kwargs, expected", R_REFERENCE)
def test_matches_r_output(kwargs, expected):
    assert np.abs(rgb255(fz.fish(**kwargs)) - rgb255(expected)).max() <= 1


def test_begin_end_direction():
    full = fz.fish(11, option="Coris_gaimard")
    assert fz.fish(11, option="Coris_gaimard", direction=-1) == full[::-1]
    assert fz.fish(6, option="Coris_gaimard", begin=0.5)[0] == full[5]
    assert fz.fish(6, option="Coris_gaimard", end=0.5)[-1] == full[5]
    assert fz.fish(1, option="Coris_gaimard", begin=0.3) == fz.fish(1, option="Coris_gaimard", begin=0.3, end=0.9)
    assert fz.fish(0) == []


def test_alpha():
    cols = fz.fish(3, alpha=0.5)
    assert all(len(c) == 9 for c in cols)
    assert to_rgba(cols[0])[3] == pytest.approx(128 / 255)
    assert all(len(c) == 7 for c in fz.fish(3))


@pytest.mark.parametrize(
    "kwargs, match",
    [
        (dict(option="Nemo"), "misspelled"),
        (dict(option="Coris_gaimar"), "Coris_gaimard"),
        (dict(begin=-0.1), r"\[0, 1\]"),
        (dict(end=1.1), r"\[0, 1\]"),
        (dict(direction=0), "direction"),
        (dict(alpha=2), "alpha"),
    ],
)
def test_errors(kwargs, match):
    with pytest.raises(ValueError, match=match):
        fz.fish(3, **kwargs)


@pytest.mark.parametrize("n", [-1, True, 2.5])
def test_bad_n(n):
    with pytest.raises(ValueError):
        fz.fish(n)


def test_option_must_be_str():
    with pytest.raises(TypeError, match="option"):
        fz.fish(3, option=None)


def test_fish_cmap_needs_colours():
    with pytest.raises(ValueError, match="positive"):
        fz.fish_cmap(n=0)


def test_cmap_registered():
    cmap = mpl.colormaps["fish.Ostracion_cubicus"]
    assert cmap.N == 256
    rev = mpl.colormaps["fish.Ostracion_cubicus_r"]
    assert np.allclose(cmap(0.0), rev(1.0))
    assert sum(name.startswith("fish.") for name in mpl.colormaps) == 2 * 175


def test_fish_cmap():
    cmap = fz.fish_cmap("Trimma_lantana", n=4, direction=-1)
    assert cmap.N == 4
    assert cmap.name == "fish.Trimma_lantana"
    assert [mpl.colors.to_hex(c) for c in cmap.colors] == fz.fish(4, option="Trimma_lantana", direction=-1)
    assert fz.fish_cmap("fish.Trimma_lantana").N == 256


def test_reimport_does_not_fail():
    import importlib

    importlib.reload(fz.palettes)
    fz.palettes._register_colormaps()


def test_cycler_and_plotting():
    import matplotlib.pyplot as plt

    fig, (ax1, ax2) = plt.subplots(2)
    ax1.set_prop_cycle(fz.fish_cycler("Coris_gaimard", n=3))
    lines = [ax1.plot([0, 1])[0] for _ in range(3)]
    assert [line.get_color() for line in lines] == fz.fish(3, option="Coris_gaimard")
    assert fz.fishualize("fish.Zanclus_cornutus", n=8, ax=ax2, title=True) is ax2
    assert ax2.get_title() == "Zanclus cornutus"
    ax1.imshow(np.random.rand(4, 4), cmap="fish.Zanclus_cornutus")
    fig.canvas.draw()
    plt.close(fig)
