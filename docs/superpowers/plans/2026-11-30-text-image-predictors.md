# Text-image predictors Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add two measured, sortable leaderboard columns (stripe peak, 1/f residual) from rendered text images, validated against Wilkins et al. 2020 Table 1, without moving any existing score.

**Architecture:** A new importable module `scripts/text_image.py` holds rendering and the two algorithms. `font-metrics.py` writes `record["text_image"]` (full runs, and an `--text-image-only` mode that augments existing records). `scripts/validate-text-image.py` replicates the paper on installed Table 1 fonts and writes `docs/text-image-validation.json`. `font-report.py` reads both and renders columns, a view and method text.

**Tech Stack:** Python 3.12, numpy 2.3.4, scipy 1.17 (stats only, in validation), Pillow/FreeType, pytest.

**Spec:** docs/superpowers/specs/2026-11-30-text-image-predictors-design.md

## Global Constraints

- No existing score, band, rank order or existing `data-v` value may change.
- Never "eye strain" or "fatigue" in labels or prose; say "predicted reading speed" / "predicted comfort (preference)", "image statistics", "not calibrated for code".
- FFT model is column E (isotropic, CSF-weighted); labelled "column E variant" wherever shown.
- Terminal geometry: 26 device px/em (13 px @2x), 220 ppi (8.661 px/mm), 60 cm -> ppd 90.71. Paper geometry: 10 pt = 20.0 px/em at 5.67 px/mm, page 1162 x 1616 px, margins 2.54 cm (144 px), line pitch 1.15 x default line height.
- Crop L = 512 central square; FFT on resize to N = 256 (nearest); f = ppd_render * radius(k) / L; mask 4 <= radius <= 128.
- Gates: AC rho > 0.894 (class baseline); residual rho >= 0.618. Failing -> columns ship marked "not replicated", view hidden.
- Tables via `table()`; columns via `board_columns`; views via `BOARD_VIEWS`; no CSS class reusing palette-report names.
- Commits only when the user asks (repo practice); tasks end with a diff check instead.

## Review Focus

1. A face whose rendered page is shorter or narrower than 512 px (huge line height, very narrow advance) -> render more lines/columns, never pad; test with a tall line-height synthetic.
2. A font missing glyphs for the sample (symbol fonts, CJK-only) -> measure returns an error entry like other `_safe` measures, report shows a dash; test with a font lacking ASCII.
3. Monospace AC first peak landing on the cell advance -> `cell_pitch` flag true; test with Menlo.
4. Stale validation (algorithm changed after validating) -> report shows "not checked"; test by mismatching version.
5. Sorting tiny residuals (~1e-12) -> data-v keeps 6 significant digits and existing columns' data-v unchanged; test on sort_attr.

---

### Task 1: Algorithms (AC first peak, 1/f residual)

**Files:** Create `scripts/text_image.py`; Test `tests/test_text_image.py`

**Interfaces — Produces:**
- `mannos_sakrison(f: np.ndarray) -> np.ndarray` = 2.6(0.0192+0.114f)exp(-(0.114f)^1.1)
- `ac_first_peak(img: np.ndarray) -> tuple[float | None, int | None]` (height, lag px). Horizontal corr2 coefficient of img vs img shifted by dx for dx = 1..W/2 on the overlap; first local maximum after lag 0.
- `fft_residual(img: np.ndarray, ppd_render: float, weighted: bool = True) -> float` per Global Constraints; weights normalised to 1 at peak; closed-form weighted LS for gain.
- `central_crop(img, side=512) -> np.ndarray`; raises ValueError if img smaller.
- `ALGORITHM_VERSION: str` = sha256 (12 hex) of the source of the functions above.

- [ ] Step 1: tests: `test_stripes_peak_at_period` (square wave period 8 on 512x512 -> lag 8, height > 0.95); `test_noise_no_strong_peak` (white noise -> height < 0.2 or None); `test_one_over_f_beats_grating` (synthetic 1/f noise residual < single sinusoid grating residual); `test_csf_weights_3cpd_over_12cpd` (grating at 3 cpd residual > same contrast at 12 cpd, weighted; ppd 90.71); `test_crop_too_small_raises`.
- [ ] Step 2: run `python3 -m pytest tests/test_text_image.py -q` -> fails (module missing).
- [ ] Step 3: implement.
- [ ] Step 4: tests pass.

### Task 2: Page rendering and per-face measurement

**Files:** Modify `scripts/text_image.py`; Create `scripts/text-image-samples/{code.txt,trollope.txt,eliot.txt}`; Test `tests/test_text_image.py`

**Interfaces — Produces:**
- `render_page(path: str, index: int, px_per_em: float, line_pitch_px: float, text: str, width_px: int, height_px: int, margin_px: int, proportional: bool) -> np.ndarray` float coverage in [0,1], 1 = ink (black on white inverted is fine as long as consistent: store ink=1). Proportional wraps by `getlength` at word boundaries; monospace takes lines verbatim, truncated to 80 columns. Text is repeated until the page is full.
- `TERMINAL = Geometry(px_per_em=26.0, ppd=90.71)`, `PAPER = Geometry(px_per_em=20.0, ppd=5.67*600*tan(1deg))`.
- `measure_text_image(path: str, index: int, line_height_em: float, advance_em: float) -> dict` -> {"version", "code": {"ac_peak","ac_lag_px","ac_lag_em","residual","residual_unweighted"}, "prose": {...same}, "cell_pitch": bool (code ac_lag within ±10% of advance px)}. Code page: width = 80*advance + 2*margin, height >= 640, margin 32 px.

- [ ] Step 1: samples: code.txt = a frozen 80-col-safe excerpt of scripts/font-report.py (≈60 lines); trollope.txt / eliot.txt = opening paragraphs of Project Gutenberg texts (public domain), ~2,500 chars each, ASCII-normalised.
- [ ] Step 2: tests: `test_render_menlo_has_ink` (ink mean between 0.03 and 0.3); `test_measure_menlo_fields` (all keys present, values finite); `test_menlo_cell_pitch_flag` (flag is a bool and lag_em recorded); `test_tall_line_height_still_512` (line_height_em=3.0 renders >= 512 rows).
- [ ] Step 3: implement; Step 4: tests pass; record per-face wall time (target < 0.15 s).

### Task 3: font-metrics.py integration

**Files:** Modify `scripts/font-metrics.py` (measure_face, main)

- `measure_face` adds `record["text_image"] = _safe("text_image", ...)` using the record's own `vertical.default_line_height_em` and `advance_em`.
- New flag `--text-image-only`: load `--out`, add/replace only `text_image` per record by (path, index), write back; face set unchanged; prints count and errors.
- [ ] Run on a copy: `python3 scripts/font-metrics.py --text-image-only --out <copy>`; check face count equal and every other key byte-identical (json compare minus text_image). Then run on `docs/font-metrics.json`.

### Task 4: Replication script

**Files:** Create `scripts/validate-text-image.py`

- Table 1 data for the 11 installed fonts (values from spec); font lookup by family name via the same directory walk as font-metrics (record file path + sha256; Regular face).
- Renders trollope and eliot at PAPER geometry (proportional except Andale Mono), both hinted (FreeType default) and "unhinted" (render at 8x px_per_em, box-downsample by 8).
- Output `docs/text-image-validation.json`: {"version": ALGORITHM_VERSION, "fft_model": "E (isotropic, CSF-weighted)", "fonts": [{name, file, sha256, ac:{trollope,eliot,mean}, residual:{...}}], "rho": {"ac": , "residual": , "ac_unhinted": , "residual_unhinted": }, "per_passage": {...}, "loo": {"ac": [min,max], "residual": [min,max]}, "baseline_ac": 0.894, "gates": {"ac": bool, "residual": bool}}.
- [ ] Run; print rho and gates; inspect a rendered page image by eye (save PNG to scratchpad).

### Task 5: Report

**Files:** Modify `scripts/font-report.py`, `scripts/font-report-meta.json`

- `Family.text_image -> dict` passthrough from representative.
- `sort_attr`: numbers formatted `format(float(value), ".6g")`. Verify every existing data-v unchanged (old/new HTML diff of data-v attributes, excluding new columns).
- Columns `stripe` ("stripe<br>peak", value code.ac_peak, cell 3 dp + " · cell pitch" flag span) and `residual` ("1/f<br>residual", code.residual, cell 3 sig. digits ×1e^k shown in header unit), group `image`, first="up"; header gets " (not replicated)" when gate false or validation stale/missing ("not checked").
- `COLUMN_GROUPS` += ("image", "text-image statistics"); add `.g-image` to CSS line ~943 and 'image' to JS lists ~1050, ~1111.
- `BOARD_VIEWS` += View("comfort", "Predicted comfort", "residual", "up", {}, ["image"]) only when residual gate passes and validation current.
- Method: one method point (algorithms, geometry, column E variant, gamma choice, replication rho vs baseline, redundancy table: Spearman of each measure vs axis scores density, aperture, rhythm, weights, monoline over ranked designs) built with `table()`; sources += Wilkins 2020, Penacchio & Wilkins 2015, Mannos & Sakrison 1974.
- Per-font details: code & prose values and their difference.
- [ ] Regenerate; invariance check (bands, every family score dict, both rank orders identical vs pre-change); browser: sort both directions, group toggle, `#board?view=comfort` reload.

### Task 6: Docs and final review

**Files:** README.md, AGENTS.md, .planning/STATE-text-image.md
- README: paragraph on the predictors, replication command, caveat. AGENTS: re-run chain `font-metrics.py ... && validate-text-image.py && font-report.py` and `--text-image-only`.
- [ ] Scan changed files for TODO/skip; fresh reviewer (Codex) over the diff; fix accepted findings.
