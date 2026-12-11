import io
import json
import urllib.error

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pytest  # noqa: E402

from fishualize import shapes  # noqa: E402


def _png(rgba):
    buf = io.BytesIO()
    plt.imsave(buf, rgba, format="png")
    return buf.getvalue()


def _fake_fish(body=0.0, background_alpha=0.0):
    """A 20x40 image: an opaque rectangle of grey level `body` on a transparent background."""
    img = np.zeros((20, 40, 4))
    img[..., :3] = 1.0
    img[..., 3] = background_alpha
    img[5:15, 5:35, :3] = body
    img[5:15, 5:35, 3] = 1.0
    return img


LISTING = [
    {"name": "Pomacanthidae_Centropyge.loricula.png"},
    {"name": "Acanthuridae_Naso.unicornis.png"},
    {"name": "Acanthuridae_Naso.lituratus.png"},
    {"name": ".DS_Store"},
]


@pytest.fixture
def offline(monkeypatch, tmp_path):
    """Serve a fake listing and image instead of GitHub; record requested URLs."""
    calls = []

    def fake_get(url):
        calls.append(url)
        if url == shapes._LISTING_URL:
            return json.dumps(LISTING).encode()
        name = url.rsplit("/", 1)[-1]
        if name in {e["name"] for e in LISTING}:
            return _png(_fake_fish())
        raise urllib.error.HTTPError(url, 404, "Not Found", {}, None)

    monkeypatch.setenv("FISHUALIZE_CACHE_DIR", str(tmp_path))
    monkeypatch.setattr(shapes, "_get", fake_get)
    shapes._listing.cache_clear()
    yield calls
    shapes._listing.cache_clear()


def test_fishapes(offline):
    got = shapes.fishapes()
    assert shapes.Fishape("Acanthuridae", "Naso_unicornis") in got
    assert len(got) == 3


def test_get_fishape_caches(offline, tmp_path):
    mask = shapes.get_fishape("Acanthuridae", "Naso_unicornis")
    assert mask.shape == (20, 40)
    assert mask[10, 20] == pytest.approx(1) and mask[0, 0] == pytest.approx(0)
    assert (tmp_path / "Acanthuridae_Naso.unicornis.png").exists()
    n = len(offline)
    shapes.get_fishape("Acanthuridae", "Naso_unicornis")
    assert len(offline) == n  # served from the cache


def test_corrupt_cache_is_refetched(offline, tmp_path):
    (tmp_path / "Acanthuridae_Naso.unicornis.png").write_bytes(b"not a png")
    mask = shapes.get_fishape("Acanthuridae", "Naso_unicornis")
    assert mask.shape == (20, 40)
    assert offline[-1].endswith("Acanthuridae_Naso.unicornis.png")
    shapes.get_fishape("Acanthuridae", "Naso_unicornis")  # now valid in cache
    assert len(offline) == 1


def test_option_none_picks_first_of_family(offline):
    shapes.get_fishape("Acanthuridae", None)
    assert offline[-1].endswith("Acanthuridae_Naso.lituratus.png")


def test_unknown_names(offline):
    with pytest.raises(ValueError, match="Naso_unicornis"):
        shapes.get_fishape("Acanthuridae", "Naso_unicorn")
    with pytest.raises(ValueError, match="Acanthuridae"):
        shapes.get_fishape("Acanthuridea", "Naso_unicornis")
    with pytest.raises(ValueError, match="Invalid"):
        shapes.get_fishape("../etc", "passwd")


@pytest.mark.parametrize(
    "img",
    [
        _fake_fish(body=0.0),  # black fish, transparent background
        _fake_fish(body=1.0),  # white fish, transparent background
        _fake_fish(body=0.0, background_alpha=1.0)[..., 0],  # greyscale, no alpha
    ],
)
def test_silhouette_mask_variants(img):
    mask = shapes._silhouette_mask(img)
    assert mask[10, 20] == pytest.approx(1)
    assert mask[0, 0] == pytest.approx(0)


def test_add_fishape_draws(offline):
    fig, ax = plt.subplots()
    ax.plot([0, 10], [0, 5])
    lims = ax.get_xlim(), ax.get_ylim()
    img = shapes.add_fishape("Acanthuridae", "Naso_unicornis", 2, 6, 1, 3, fill="#ff0000", alpha=0.5)
    fig.canvas.draw()
    assert (ax.get_xlim(), ax.get_ylim()) == lims  # limits untouched
    rgba = img.get_array()
    assert np.allclose(rgba[10, 20], [1, 0, 0, 0.5])
    # aspect kept: box is 4x2 data units; image is 2:1, so it fills the width
    ext = img.get_window_extent()
    assert ext.width / ext.height == pytest.approx(2, rel=0.02)

    scaled = shapes.add_fishape("Acanthuridae", "Naso_unicornis", 0, 0.3, 0.7, 1, scaled=True, flip=True)
    full = shapes.add_fishape("Acanthuridae", "Naso_unicornis", keep_aspect=False, ax=ax, origin="lower")
    fig.canvas.draw()
    assert np.allclose(scaled.get_array()[..., 3], img.get_array()[:, ::-1, 3] * 2)
    assert full.get_window_extent().bounds == pytest.approx(ax.bbox.bounds)
    plt.close(fig)


def test_add_fishape_scaled_bounds():
    with pytest.raises(ValueError, match="scaled"):
        shapes.add_fishape(xmin=-1, scaled=True)


def test_add_fishape_offline_warns(monkeypatch, tmp_path):
    def no_network(url):
        raise urllib.error.URLError("no network")

    monkeypatch.setenv("FISHUALIZE_CACHE_DIR", str(tmp_path))
    monkeypatch.setattr(shapes, "_get", no_network)
    fig, ax = plt.subplots()
    with pytest.warns(UserWarning, match="Could not download"):
        assert shapes.add_fishape(ax=ax) is None
    plt.close(fig)


@pytest.mark.network
def test_real_download(tmp_path, monkeypatch):
    monkeypatch.setenv("FISHUALIZE_CACHE_DIR", str(tmp_path))
    shapes._listing.cache_clear()
    available = shapes.fishapes()
    assert len(available) > 150
    assert shapes.Fishape("Pomacanthidae", "Centropyge_loricula") in available
    mask = shapes.get_fishape()
    assert mask.ndim == 2 and mask.max() > 0.99
