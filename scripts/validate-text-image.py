#!/usr/bin/env python3
"""Check text_image.py against Wilkins, Smith & Penacchio (2020), Vision 4(1):18, Table 1.

Renders the two prose samples in the Table 1 fonts that ship with macOS, the way the paper set
them (10 pt, 1.15 line spacing, a 20.5 x 28.5 cm page saved at 5.67 px/mm), measures both
statistics on the central 512 px square, and compares their rank order with the paper's.

Writes docs/text-image-validation.json. The report reads it, and shows the replication result
only while its `version` matches the algorithm that measured the fonts.

The residual here is the circular-cone variant (Penacchio & Wilkins 2015, Table 1 column E).
The paper's Table 1 residuals came from the final model (column F), so agreement on that
column is exploratory.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys

import numpy as np
from fontTools.ttLib import TTFont
from PIL import Image, ImageFont
from scipy.stats import spearmanr

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import text_image as ti  # noqa: E402

SUPPLEMENTAL = "/System/Library/Fonts/Supplemental"
# (name, file, face index, Table 1 AC peak, Table 1 residual x 10^12, class)
TABLE1 = [
    ("Andale Mono", f"{SUPPLEMENTAL}/Andale Mono.ttf", 0, 0.196, 3.92, "mono"),
    ("Arial", f"{SUPPLEMENTAL}/Arial.ttf", 0, 0.395, 5.10, "sans"),
    ("Athelas", f"{SUPPLEMENTAL}/Athelas.ttc", 0, 0.423, 3.40, "serif"),
    ("Ayuthaya", f"{SUPPLEMENTAL}/Ayuthaya.ttf", 0, 0.283, 4.62, "sans"),
    ("Baskerville", f"{SUPPLEMENTAL}/Baskerville.ttc", 0, 0.434, 4.40, "serif"),
    ("Charter", f"{SUPPLEMENTAL}/Charter.ttc", 0, 0.426, 3.70, "serif"),
    ("Gill Sans", f"{SUPPLEMENTAL}/GillSans.ttc", 0, 0.403, 4.74, "sans"),
    ("Helvetica", "/System/Library/Fonts/Helvetica.ttc", 0, 0.403, 3.74, "sans"),
    ("Microsoft Sans Serif", f"{SUPPLEMENTAL}/Microsoft Sans Serif.ttf", 0, 0.408, 3.76, "sans"),
    ("Times", "/System/Library/Fonts/Times.ttc", 0, 0.445, 5.03, "serif"),
    ("Verdana", f"{SUPPLEMENTAL}/Verdana.ttf", 0, 0.387, 4.20, "sans"),
]
PAGE = (round(205 * 5.67), round(285 * 5.67))   # 1162 x 1616 px
MARGIN = round(25.4 * 5.67)                      # Word's default 2.54 cm margin, an assumption
LINE_SPACING = 1.15                              # read as Word's 1.15 multiple, an assumption
OVERSAMPLE = 8   # sensitivity run: render 8x larger, average down; line breaks fixed at 1x
PASSAGES = ("trollope", "eliot")
AC_GATE = None          # set below: the three-class baseline's rho
RESIDUAL_GATE = 0.618   # one-sided p < 0.025 for n = 11


def line_height_em(path: str, index: int) -> float:
    font = TTFont(path, lazy=True, fontNumber=index if path.lower().endswith(".ttc") else -1)
    hhea, upem = font["hhea"], font["head"].unitsPerEm
    value = (hhea.ascent - hhea.descent + hhea.lineGap) / upem
    font.close()
    return value


def page(path: str, index: int, text: str, scale: int) -> np.ndarray:
    px = ti.PAPER.px_per_em * scale
    pitch = line_height_em(path, index) * LINE_SPACING * px
    # Wrap at the paper's size so the oversampled page breaks lines in the same places.
    lines = ti.wrap_lines(path, index, ti.PAPER.px_per_em, text, PAGE[0] - 2 * MARGIN)
    big = ti.render_page(path, index, px, pitch, lines, PAGE[0] * scale, PAGE[1] * scale,
                         MARGIN * scale, wrap=False, columns=None)
    if scale == 1:
        return big
    image = Image.fromarray(np.uint8(np.round(big * 255))).reduce(scale)
    return np.asarray(image, dtype=float) / 255.0


def measure(path: str, index: int, scale: int) -> dict[str, dict[str, float]]:
    out: dict[str, dict[str, float]] = {"ac": {}, "residual": {}}
    for passage in PASSAGES:
        crop = ti.central_crop(page(path, index, ti.sample(passage), scale))
        out["ac"][passage] = ti.ac_first_peak(crop)[0]
        out["residual"][passage] = round(ti.fft_residual(crop, ti.PAPER.ppd), 4)
    for key in ("ac", "residual"):
        out[key]["mean"] = round(float(np.mean([out[key][p] for p in PASSAGES])), 4)
    return out


def rho(ours: list[float], paper: list[float]) -> float:
    """Full precision: the gates compare this value, and only display rounds it."""
    return float(spearmanr(ours, paper).statistic)


def leave_one_out(ours: list[float], paper: list[float]) -> list[float]:
    values = [rho(ours[:i] + ours[i + 1:], paper[:i] + paper[i + 1:]) for i in range(len(ours))]
    return [min(values), max(values)]


def protocol() -> str:
    """This script's own fingerprint; the report trusts a result only from the current one."""
    with open(os.path.abspath(__file__), "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()[:12]


def sha256(path: str) -> str:
    with open(path, "rb") as handle:
        return hashlib.sha256(handle.read()).hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="docs/text-image-validation.json")
    parser.add_argument("--pages", help="also save each hinted trollope page as PNG here")
    args = parser.parse_args()

    paper_ac = [row[3] for row in TABLE1]
    paper_residual = [row[4] for row in TABLE1]
    order = {"mono": 0, "sans": 1, "serif": 2}
    baseline = rho([order[row[5]] for row in TABLE1], paper_ac)

    fonts, results = [], {}
    for name, path, index, ac, residual, kind in TABLE1:
        hinted = measure(path, index, 1)
        oversampled = measure(path, index, OVERSAMPLE)
        fonts.append({"name": name, "file": path, "index": index, "sha256": sha256(path),
                      "class": kind, "paper": {"ac": ac, "residual_e12": residual},
                      "hinted": hinted, "oversampled": oversampled})
        if args.pages:
            os.makedirs(args.pages, exist_ok=True)
            image = page(path, index, ti.sample("trollope"), 1)
            Image.fromarray(np.uint8(255 - np.round(image * 255))).save(
                os.path.join(args.pages, f"{name.replace(' ', '-')}.png"))
        print(f"{name:<22} ac {hinted['ac']['mean']:.3f} (paper {ac:.3f})  "
              f"residual {hinted['residual']['mean']:.1f} (paper {residual:.2f})")

    for mode in ("hinted", "oversampled"):
        for key, paper in (("ac", paper_ac), ("residual", paper_residual)):
            ours = [font[mode][key]["mean"] for font in fonts]
            results[f"{key}_{mode}"] = rho(ours, paper)
            results[f"{key}_{mode}_loo"] = leave_one_out(ours, paper)
            for passage in PASSAGES:
                results[f"{key}_{mode}_{passage}"] = rho([f[mode][key][passage] for f in fonts], paper)
    gates = {"ac": results["ac_hinted"] > baseline,
             "residual": results["residual_hinted"] >= RESIDUAL_GATE}
    report = {
        "version": ti.ALGORITHM_VERSION,
        "protocol": protocol(),
        "fft_model": "E (isotropic, CSF-weighted)",
        "paper": "Wilkins, Smith & Penacchio (2020), Vision 4(1):18, Table 1",
        "geometry": {"page_px": PAGE, "margin_px": MARGIN, "px_per_em": round(ti.PAPER.px_per_em, 3),
                     "line_spacing": LINE_SPACING, "ppd": round(ti.PAPER.ppd, 2),
                     "oversample": OVERSAMPLE},
        "baseline_ac": baseline, "residual_gate": RESIDUAL_GATE,
        "rho": results, "gates": gates, "fonts": fonts,
    }
    with open(args.out, "w") as handle:
        json.dump(report, handle, indent=1, sort_keys=True)
        handle.write("\n")
    print(f"rho ac {results['ac_hinted']:.3f} (baseline {baseline:.3f}), residual "
          f"{results['residual_hinted']:.3f} (gate {RESIDUAL_GATE}); {OVERSAMPLE}x oversampled ac "
          f"{results['ac_oversampled']:.3f}, residual {results['residual_oversampled']:.3f}; gates {gates}")
    print(f"wrote {args.out}")


if __name__ == "__main__":
    main()
