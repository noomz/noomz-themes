import math
import os
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import text_image as ti  # noqa: E402

PPD = 90.71


def grating(cpd, ppd=PPD, side=512, noise=0.02, seed=0):
    x = np.arange(side)
    wave = 0.5 + 0.4 * np.sin(2 * math.pi * x * cpd / ppd)
    rng = np.random.default_rng(seed)
    return np.tile(wave, (side, 1)) + noise * rng.standard_normal((side, side))


def one_over_f(side=512, seed=0):
    rng = np.random.default_rng(seed)
    k = np.fft.fftfreq(side) * side
    radius = np.hypot(*np.meshgrid(k, k))
    radius[0, 0] = 1
    spectrum = (1 / radius) * np.exp(2j * math.pi * rng.random((side, side)))
    img = np.real(np.fft.ifft2(spectrum))
    return (img - img.min()) / (img.max() - img.min())


def test_mannos_sakrison_matches_paper_ratio():
    # Penacchio & Wilkins 2015: with 3 cpd weighted 1.0, 1 cpd weighs 0.46.
    ratio = ti.mannos_sakrison(np.array([1.0]))[0] / ti.mannos_sakrison(np.array([3.0]))[0]
    assert ratio == pytest.approx(0.46, abs=0.01)


def test_stripes_peak_at_period():
    x = np.arange(512)
    img = np.tile(((x // 4) % 2).astype(float), (512, 1))
    height, lag = ti.ac_first_peak(img)
    assert lag == 8
    assert height > 0.95


def test_noise_has_no_strong_peak():
    img = np.random.default_rng(1).random((512, 512))
    height, _lag = ti.ac_first_peak(img)
    assert height is None or height < 0.2


def test_one_over_f_departs_less_than_grating():
    assert ti.fft_residual(one_over_f(), PPD) < ti.fft_residual(grating(3), PPD)


def test_csf_weighting_lifts_3cpd_over_1cpd():
    weighted = ti.fft_residual(grating(3), PPD) / ti.fft_residual(grating(1), PPD)
    unweighted = (ti.fft_residual(grating(3), PPD, weighted=False)
                  / ti.fft_residual(grating(1), PPD, weighted=False))
    assert weighted > unweighted


def test_crop_too_small_raises():
    with pytest.raises(ValueError):
        ti.central_crop(np.zeros((300, 900)))


MENLO = "/System/Library/Fonts/Menlo.ttc"
SAMPLES = os.path.join(os.path.dirname(__file__), "..", "scripts", "text-image-samples")


def test_samples_are_frozen_ascii():
    for name in ("code.txt", "trollope.txt", "eliot.txt"):
        text = open(os.path.join(SAMPLES, name)).read()
        assert text.isascii() and len(text) > 2000


def test_render_menlo_has_ink():
    text = open(os.path.join(SAMPLES, "code.txt")).read()
    page = ti.render_page(MENLO, 0, 26.0, 26.0 * 1.2, text, 1300, 700, 32, wrap=False)
    assert page.shape == (700, 1300)
    assert 0.03 < page.mean() < 0.3


def test_measure_menlo_fields():
    out = ti.measure_text_image(MENLO, 0, line_height_em=1.164, advance_em=0.602)
    assert out["version"] == ti.ALGORITHM_VERSION
    for sample in ("code", "prose"):
        values = out[sample]
        assert set(values) == {"ac_peak", "ac_lag_px", "ac_lag_em", "residual", "residual_unweighted"}
        assert all(v is None or math.isfinite(v) for v in values.values())
    assert isinstance(out["cell_pitch"], bool)


def test_tall_line_height_still_fills_crop():
    out = ti.measure_text_image(MENLO, 0, line_height_em=3.0, advance_em=0.602)
    assert out["code"]["residual"] > 0


def test_missing_glyphs_raise():
    with pytest.raises(ValueError):
        ti.measure_text_image("/System/Library/Fonts/Supplemental/Webdings.ttf", 0, 1.2, 0.6)


def test_wrapped_monospace_prose_has_no_gaps():
    # Regression: prose in a monospace font was cut at 80 columns with blank lines between.
    text = open(os.path.join(SAMPLES, "trollope.txt")).read()
    page = ti.render_page(MENLO, 0, 20.0, 23.0, text, 1162, 1616, 144, wrap=True)
    body = page[144:144 + 23 * 50]
    rows_with_ink = body.reshape(50, 23, 1162).max(axis=(1, 2)) > 0.5
    assert rows_with_ink.mean() > 0.95


def test_version_hashes_whole_module_and_samples():
    import hashlib
    digest = hashlib.sha256(open(ti.__file__, "rb").read())
    for name in ("code", "trollope", "eliot"):
        digest.update(open(os.path.join(SAMPLES, f"{name}.txt"), "rb").read())
    assert ti.ALGORITHM_VERSION == digest.hexdigest()[:12]


def test_long_period_peak_is_found():
    x = np.arange(512)
    img = np.tile(((x // 100) % 2).astype(float), (512, 1))
    height, lag = ti.ac_first_peak(img)
    assert lag == 200 and height > 0.95


def test_constant_image_has_no_peak():
    assert ti.ac_first_peak(np.full((512, 512), 0.03)) == (None, None)


def test_blank_crop_residual_raises():
    with pytest.raises(ValueError):
        ti.fft_residual(np.zeros((512, 512)), PPD)


@pytest.mark.parametrize("pitch", [-10.0, 3.0, 200.0])
def test_bad_line_pitch_raises(pitch):
    with pytest.raises(ValueError):
        ti.render_page(MENLO, 0, 26.0, pitch, "abc", 600, 600, 32, wrap=True)


def test_central_crop_is_centred():
    img = np.zeros((600, 700))
    img[300, 350] = 1
    crop = ti.central_crop(img)
    assert crop.shape == (512, 512) and crop[256, 256] == 1
