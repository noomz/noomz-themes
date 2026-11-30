"""Text-image statistics that published studies tie to reading speed and comfort.

Two measures, each taken from a rendered page of text, never from outlines:

- **Stripe peak**: the first peak of the horizontal autocorrelation of the page. Wilkins,
  Smith & Penacchio (2020, Vision 4(1):18) found that text whose vertical strokes repeat more
  regularly, which raises this peak, is read more slowly.
- **1/f residual**: how far the page's 2D Fourier amplitude spectrum departs from the 1/f
  cone of natural scenes, weighted by the Mannos & Sakrison (1974) contrast sensitivity
  function. Penacchio & Wilkins (2015, Vision Research 108:1-7) found that this departure
  predicts discomfort ratings for images; Wilkins et al. (2020) found it predicts the text
  settings readers prefer. This is their circular cone with CSF weighting, Table 1 column E.
  The paper's final model (column F) swaps the cone for a template averaged from 350 photos of
  the Barcelona calibrated image database, which is not used here.

Neither number measures eye strain. Both were calibrated on prose, not code.
"""

from __future__ import annotations

import hashlib
import math
import os
from typing import Any, NamedTuple

import numpy as np
from PIL import Image, ImageDraw, ImageFont

CROP = 512       # central square analysed, as in Wilkins et al. (2020)
FFT_SIDE = 256   # Penacchio & Wilkins (2015) resize the crop to 256 x 256
LOW_CUT = 4      # "excluded spatial frequencies in the first four frequencies, including DC"
FLOOR = 1e-10    # amplitude floor, relative to the largest, so empty bins have a finite log


def mannos_sakrison(f: np.ndarray) -> np.ndarray:
    """Contrast sensitivity at f cycles per degree (Mannos & Sakrison 1974)."""
    f = np.asarray(f, dtype=float)
    return 2.6 * (0.0192 + 0.114 * f) * np.exp(-(0.114 * f) ** 1.1)


_CSF_PEAK = float(mannos_sakrison(np.linspace(0.01, 60, 60000)).max())


def central_crop(img: np.ndarray, side: int = CROP) -> np.ndarray:
    rows, cols = img.shape
    if rows < side or cols < side:
        raise ValueError(f"page {cols}x{rows} px is smaller than the {side} px crop")
    top, left = (rows - side) // 2, (cols - side) // 2
    return img[top:top + side, left:left + side]


def ac_first_peak(img: np.ndarray) -> tuple[float | None, int | None]:
    """Height and lag of the first local maximum of the horizontal autocorrelation.

    Each lag's value is the correlation coefficient between the image and itself shifted
    sideways by that many pixels, over the overlapping columns: Matlab's corr2 per lag,
    which is how Wilkins et al. (2020) computed it.
    """
    img = np.asarray(img, dtype=float)
    img = img - img.mean()   # centred, so the moment sums below do not cancel
    rows, cols = img.shape
    max_lag = cols // 2 - 1
    col_sum = np.concatenate([[0.0], np.cumsum(img.sum(axis=0))])
    col_sq = np.concatenate([[0.0], np.cumsum((img ** 2).sum(axis=0))])
    spectrum = np.fft.rfft(img, n=2 * cols, axis=1)
    products = np.fft.irfft(spectrum * np.conj(spectrum), n=2 * cols, axis=1).sum(axis=0)
    r = np.full(max_lag + 2, np.nan)
    for lag in range(max_lag + 2):
        n = rows * (cols - lag)
        s_a = col_sum[cols - lag]
        s_b = col_sum[cols] - col_sum[lag]
        q_a = col_sq[cols - lag]
        q_b = col_sq[cols] - col_sq[lag]
        var_a, var_b = n * q_a - s_a ** 2, n * q_b - s_b ** 2
        denominator = var_a * var_b
        if var_a > 1e-9 * n * n and var_b > 1e-9 * n * n and denominator > 0:
            r[lag] = (n * products[lag] - s_a * s_b) / math.sqrt(denominator)
    for lag in range(1, max_lag + 1):
        if r[lag - 1] < r[lag] >= r[lag + 1]:
            return round(float(r[lag]), 4), lag
    return None, None


def fft_residual(img: np.ndarray, ppd_render: float, weighted: bool = True) -> float:
    """Sum of squared (CSF-weighted) residuals after fitting a slope -1 cone.

    `img` is the L x L central crop at render resolution, `ppd_render` its pixels per
    degree. The crop is resized to 256 x 256 by nearest neighbour, so bin (kx, ky) sits at
    ppd_render * |k| / L cycles per degree. Only the cone's gain is fitted.
    """
    img = np.asarray(img, dtype=float)
    side = img.shape[0]
    pick = ((np.arange(FFT_SIDE) + 0.5) * side / FFT_SIDE).astype(int)
    small = img[np.ix_(pick, pick)]
    if small.std() == 0:
        raise ValueError("blank crop: no spectrum to fit")
    small = (small - small.mean()) * np.outer(np.hanning(FFT_SIDE), np.hanning(FFT_SIDE))
    amplitude = np.abs(np.fft.fft2(small)) / FFT_SIDE ** 2
    amplitude = np.maximum(amplitude, amplitude.max() * FLOOR)
    k = np.fft.fftfreq(FFT_SIDE) * FFT_SIDE
    radius = np.hypot(*np.meshgrid(k, k))
    keep = (radius >= LOW_CUT) & (radius <= FFT_SIDE // 2)
    flat = np.log10(amplitude[keep]) + np.log10(radius[keep])   # log A minus the cone's shape
    weight = (mannos_sakrison(ppd_render * radius[keep] / side) / _CSF_PEAK
              if weighted else np.ones_like(flat))
    gain = float((weight ** 2 * flat).sum() / (weight ** 2).sum())
    return float(((weight * (flat - gain)) ** 2).sum())


class Geometry(NamedTuple):
    px_per_em: float
    ppd: float        # device pixels per degree of visual angle


def _ppd(px_per_mm: float, distance_mm: float = 600.0) -> float:
    return px_per_mm * distance_mm * math.tan(math.radians(1))


# 13 px text on a 2x (220 ppi) display, 60 cm away: what a terminal body text occupies.
TERMINAL = Geometry(px_per_em=26.0, ppd=_ppd(220 / 25.4))
# Wilkins et al. (2020): 10 pt text saved at 5.67 px/mm; Penacchio & Wilkins viewed at ~60 cm.
PAPER = Geometry(px_per_em=10 / 72 * 25.4 * 5.67, ppd=_ppd(5.67))
SAMPLE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "text-image-samples")
CODE_COLUMNS = 80


def sample(name: str) -> str:
    with open(os.path.join(SAMPLE_DIR, f"{name}.txt")) as handle:
        return handle.read()


def _wrap(font: ImageFont.FreeTypeFont, text: str, width: float) -> list[str]:
    lines = []
    for paragraph in text.split("\n\n"):
        line = ""
        for word in paragraph.split():
            candidate = f"{line} {word}" if line else word
            if line and font.getlength(candidate) > width:
                lines.append(line)
                line = word
            else:
                line = candidate
        lines.append(line)
    return lines


def wrap_lines(path: str, index: int, px_per_em: float, text: str, width_px: float) -> str:
    """`text` wrapped at `width_px` in this font and size, one output line per page line."""
    font = ImageFont.truetype(path, size=max(1, round(px_per_em)), index=index)
    return "\n".join(_wrap(font, text, width_px))


def render_page(path: str, index: int, px_per_em: float, line_pitch_px: float, text: str,
                width_px: int, height_px: int, margin_px: int, wrap: bool,
                columns: int | None = CODE_COLUMNS) -> np.ndarray:
    """Ink coverage in [0, 1] (1 = full ink) of a page of `text`, repeated to fill it.

    With `wrap` (prose) words wrap at the page width by measured advance, in any font,
    monospace included. Without it lines keep their own breaks, cut at `columns` (code: 80;
    None keeps them whole, for text wrapped beforehand with `wrap_lines`). Rendering is FreeType through Pillow with the font's own hinting.
    """
    if not (0.5 * px_per_em <= line_pitch_px <= 4 * px_per_em):
        raise ValueError(f"line pitch {line_pitch_px:.1f} px is outside 0.5-4 em")
    missing = sorted(ch for ch in set(text) if ch.strip() and not _has_glyph(path, index, ch))
    if missing:
        raise ValueError(f"font lacks {len(missing)} sample characters: {''.join(missing[:10])!r}")
    font = ImageFont.truetype(path, size=max(1, round(px_per_em)), index=index)
    if wrap:
        lines = _wrap(font, text, width_px - 2 * margin_px)
    else:
        lines = [line[:columns] if columns else line for line in text.splitlines()]
    rows = max(1, int((height_px - 2 * margin_px) // line_pitch_px))
    page = Image.new("L", (width_px, height_px), 0)
    draw = ImageDraw.Draw(page)
    for row in range(rows):
        draw.text((margin_px, margin_px + row * line_pitch_px), lines[row % len(lines)],
                  font=font, fill=255)
    return np.asarray(page, dtype=float) / 255.0


_GLYPH_CACHE: dict[tuple[str, int], set[int]] = {}


def _has_glyph(path: str, index: int, ch: str) -> bool:
    key = (path, index)
    if key not in _GLYPH_CACHE:
        from fontTools.ttLib import TTFont
        font = TTFont(path, lazy=True, fontNumber=index if path.lower().endswith((".ttc", ".otc")) else -1)
        _GLYPH_CACHE[key] = set(font.getBestCmap() or {})
        font.close()
    return ord(ch) in _GLYPH_CACHE[key]


def _measures(page: np.ndarray, geometry: Geometry, advance_px: float) -> dict[str, Any]:
    crop = central_crop(page)
    peak, lag = ac_first_peak(crop)
    return {
        "ac_peak": peak,
        "ac_lag_px": lag,
        "ac_lag_em": round(lag / geometry.px_per_em, 4) if lag else None,
        "residual": round(fft_residual(crop, geometry.ppd), 4),
        "residual_unweighted": round(fft_residual(crop, geometry.ppd, weighted=False), 4),
    }


def measure_text_image(path: str, index: int, line_height_em: float, advance_em: float,
                       geometry: Geometry = TERMINAL) -> dict[str, Any]:
    """Both measures on a code page and a prose page at terminal geometry.

    The pages are tall and wide enough for the 512 px crop whatever the line height.
    `cell_pitch` is true when the code page's stripe peak sits within 10% of the cell
    advance, which is the monospace grid repeating rather than a letterform property.
    """
    pitch = line_height_em * geometry.px_per_em
    advance_px = advance_em * geometry.px_per_em
    width = max(int(CODE_COLUMNS * advance_px) + 64, CROP + 64)
    height = max(int(40 * pitch) + 64, CROP + 64)
    out: dict[str, Any] = {"version": ALGORITHM_VERSION}
    for name, text, wrap in (("code", sample("code"), False), ("prose", sample("trollope"), True)):
        page = render_page(path, index, geometry.px_per_em, pitch, text, width, height, 32, wrap)
        out[name] = _measures(page, geometry, advance_px)
    lag = out["code"]["ac_lag_px"]
    out["cell_pitch"] = bool(lag and abs(lag - advance_px) <= 0.1 * advance_px)
    return out


def _fingerprint() -> str:
    """This whole module, constants included, plus the samples it renders."""
    digest = hashlib.sha256(open(os.path.abspath(__file__), "rb").read())
    for name in ("code", "trollope", "eliot"):
        digest.update(open(os.path.join(SAMPLE_DIR, f"{name}.txt"), "rb").read())
    return digest.hexdigest()[:12]


ALGORITHM_VERSION = _fingerprint()
