# Text-image predictors of reading speed and comfort (design)

Date: 2026-11-30. Status: draft after builder check and Codex review, awaiting approval. Repo: noomz-themes, branch font-scenario-matrix.

## Intent

The user asked whether eye strain can be calculated from a font alone. It cannot: eye strain is
measured in people (questionnaires such as CVS-Q; blink, accommodation and CFF are unvalidated
proxies). The closest computable thing is two published image algorithms that predict, from a
rendered page of text, **reading speed** and **visual comfort (preference)**, each validated
against people:

- Wilkins, Smith & Penacchio (2020), *Vision* 4(1):18, doi:10.3390/vision4010018.
- Penacchio & Wilkins (2015), *Vision Research* 108:1–7, doi:10.1016/j.visres.2014.12.013.

The user chose to add them to the font report as **two separate, sortable leaderboard columns that
do not feed any ranking** (option A of three; see Approaches).

## Goals

1. Measure, for every measured face, two numbers from a rendered text image:
   - **AC peak** — height of the first peak (after lag 0) of the horizontal autocorrelation of the
     text image. Higher = more stripe-like letter strokes = predicted slower reading (Wilkins 2020).
   - **1/f residual** — sum of squared residuals after fitting a slope −1 cone to the 2D log
     amplitude spectrum, contrast-sensitivity weighted (Penacchio & Wilkins 2015). Higher =
     further from natural-image statistics = predicted less comfortable.
2. Show both as sortable leaderboard columns, with a named view that sorts by the 1/f residual.
3. **Replicate before trusting**: run both algorithms on the paper's fonts installed here and
   compare against the paper's Table 1. Print the agreement in the report.
4. Report how far the new measures merely repeat existing axes (rank correlation with density,
   x-height/aperture, rhythm, weight).

## Non-goals

- Changing any score, composite, rank, scale band or existing column. The long-session and
  density-first rankings must be byte-identical in their numbers before and after.
- A human study (questionnaire / blink tracking). Separate, possible later.
- Tuning the algorithms. Both are used as published, with declared viewing geometry.

## Anti-goals (failure even if it runs)

- Any wording that says or implies a font reduces **eye strain** or fatigue. Labels are
  "predicted reading speed" and "predicted comfort (preference)", each citing its paper.
  AGENTS.md's rule against eye-strain claims stays as it is.
- Showing the columns while the replication check fails silently. If it fails, the report says so
  next to the columns.
- Numbers that depend on the machine's display or on a hand-edited value.

## Constraints

- Pipeline stays: `font-metrics.py` measures -> `docs/font-metrics.json` -> `font-report.py`
  renders. Never hand-edit report numbers (AGENTS.md).
- Tables through `font-report.py`'s `table()` helper; columns through `board_columns` (`Column`),
  views through `BOARD_VIEWS`. No new class names that clash with the palette report's CSS.
- Dependencies: numpy 2.3.4 is installed; add it to font-metrics.py (Pillow + fontTools already).
- Full metrics run is ~3.5 min for 1219 faces today; the new measure must not more than double it.
- Installed-set note: a full metrics rerun now also picks up Arundina Sans Mono Scaled, newly
  installed, which moves 69 scores. That is outside this change; see "Open, user's call".

## Approaches considered

| | Approach | Trade-off |
|---|---|---|
| **A (chosen)** | Two separate sortable columns + a view; no effect on ranking | Ranking stays honest; measures are visible and checkable first |
| B | New axis in the long-session composite | Moves every rank on day one with a guessed weight; method untested on monospace |
| C | A third composite ranking ("predicted comfort") | More prominent, but a ranking from one unreplicated study |

Chosen by the user: **A, sortable**.

## Method (as published, with this repo's declared choices)

### Shared rendering

- **Text samples:** two fixed ASCII samples, so the paper's two-passage reliability check can be
  repeated: (1) an English prose passage (public-domain; e.g. the Trollope passage's opening),
  (2) a code passage (a fixed excerpt of Python from this repo, committed as a constant so it never
  drifts). Stored in `scripts/text-image-samples/` or as constants — builder's call.
- **Render:** black text on white, grey-level, the font's **default line height** (same source as
  the rhythm axis), no letter-spacing change, ragged right, wrapped at a fixed column count
  (monospace: 80 columns).
- **Geometry (declared, recorded in `font-report-meta.json` as `text_image_geometry`):**
  - *Terminal geometry* (used for the columns): 13 px logical font size (the report's INK_PX) on a
    2x display = 26 device px per em; 220 ppi (8.66 px/mm); viewing distance 60 cm.
    -> pixels per degree = 8.66 * 600 * tan(1 deg) ≈ 90.7.
  - *Paper geometry* (used only for replication): 10 pt text, 1.15 line spacing, saved at
    5.67 px/mm, 60 cm (Penacchio & Wilkins' viewing distance), page 20.5 cm wide.
- Gamma: rendered grey levels are linear coverage; treat as luminance (no display gamma), and say
  so in the method note.

### AC peak (Wilkins et al. 2020)

- Take a central 512×512 crop of the rendered page.
- Horizontal autocorrelation: for each lag dx, the 2D correlation coefficient (corr2) between the
  crop and itself shifted by dx, as the paper did with Matlab corr2 iterated over lags.
- Value = height of the first local maximum after lag 0. Store the lag (px and em) too.
- Report per face: mean of the two samples, and their absolute difference (reliability).

### 1/f residual (Penacchio & Wilkins 2015, section 2.2)

- Central square crop resized to 256×256 (nearest neighbour, as published).
- Hanning window; 2D FFT; amplitude spectrum; exclude the first four frequencies including DC.
- Weight by the Mannos & Sakrison (1974) CSF: S(f) = 2.6 (0.0192 + 0.114 f) e^(-(0.114 f)^1.1),
  f in cycles/degree, mapped as in "Fixes after the Codex review", item 2 (which supersedes this
  subsection where they differ).
- Fit a circular cone with fixed slope −1 in log–log coordinates centred on DC; only the gain is
  free (closed form least squares is fine; the paper used fminsearch).
- Value = sum of squared (weighted) residuals. Store both weighted and unweighted.
- Report per face: mean of the two samples and their difference.

### Replication check (goal 3)

- New script `scripts/validate-text-image.py`: renders the prose sample in the 11 Table 1 fonts
  installed here (Andale Mono, Arial, Athelas, Ayuthaya, Baskerville, Charter, Gill Sans,
  Helvetica, Microsoft Sans Serif, Times, Verdana) at paper geometry, computes both measures, and
  writes `docs/text-image-validation.json` with per-font values, the paper's values, and Spearman
  rho for each measure.
- Paper's Table 1 values for those 11 fonts are committed as data in the script, with the citation.
  (AC peak / residuals×10^12: Andale 0.196/3.92, Arial 0.395/5.10, Athelas 0.423/3.40,
  Ayuthaya 0.283/4.62, Baskerville 0.434/4.40, Charter 0.426/3.70, Gill Sans 0.403/4.74,
  Helvetica 0.403/3.74, MS Sans Serif 0.408/3.76, Times 0.445/5.03, Verdana 0.387/4.20.)
- Pass bar (declared now, before seeing results; **superseded by Codex-review item 3: AC must beat
  the 0.894 class baseline, residual ρ ≥ 0.618**): originally Spearman rho ≥ 0.7 for AC peak. For the residual
  the absolute scale depends on the paper's unpublished image pipeline, so only rank agreement is
  checked, bar rho ≥ 0.5. Whatever the outcome, the report prints rho next to the columns. Below
  the bar (user's decision, 2026-11-30): the columns **still ship and stay sortable**, the column
  header is marked "not replicated", and the "Predicted comfort" view is not offered. The `image`
  column group is off by default either way, like the other optional groups; the view turns it on.
- Note: the paper used Microsoft Word on macOS 10.11; our renderer is FreeType. Disagreement can come
  from rendering, not the method; the note says so.

### Redundancy check (goal 4)

- Spearman rho of each new measure against existing axis scores (density, aperture, rhythm,
  weights, monoline) across ranked designs, printed under the columns.

## Report changes

- `board_columns`: two `Column`s, key `ac_peak` and `fft_residual`, group `image` (new, toggleable
  in the existing column-group controls, label "text-image predictors"), `first="up"` (lower is
  predicted better), cell shows 3 significant digits, `data-v` raw value.
- `BOARD_VIEWS`: `View("comfort", "Predicted comfort", "fft_residual", "up", {}, ["image"])`.
- Method section: one `method_points` entry describing both algorithms, geometry, gamma choice and
  the replication result; `sources` gets Wilkins 2020, Penacchio & Wilkins 2015, Mannos &
  Sakrison 1974. Wording: "predicted", "preference", never "eye strain".
- Per-font details: the two values with the sample difference.

## Docs

README font-report section: one paragraph on the two predictors, the replication script, and the
"not eye strain" caveat. AGENTS.md: the new validation command in the font re-run instructions.

## Verification

- Ranking invariance: every family's existing scores identical before/after (same comparison
  script as the Varcoda change).
- Replication JSON produced; rho printed; header state matches the bar.
- Two-sample reliability: report median |difference| per measure.
- Browser: columns sort both ways, view link `#board?view=comfort` works, group toggle works.
- Runtime of a full metrics run recorded before/after.

## Fixes after the Codex review (2026-11-30)

Codex reviewed this design against both papers and the code; each finding below was checked
against the source before it was accepted.

1. **Model variant.** Wilkins 2020 §6.2.1 analysed text "using the final algorithm of [25]", and
   Penacchio & Wilkins 2015 names "the final model (Table 1, column F)": CSF-weighted **and**
   anisotropic, using a template averaged from the amplitude spectra of 350 images of the
   Barcelona calibrated database (Parraga, Baldrich & Vanrell 2010). The variant used here is
   recorded in `text_image_geometry.fft_model` and printed in the method note; see "Model variant"
   below for which one ships.
2. **Exact FFT specification** (replaces the looser text in "1/f residual"):
   - Input: the rendered page as linear coverage in [0, 1] (1 = paper white). Crop a central
     L×L square, **L = 512 px** for both geometries; resize to N = 256 (nearest neighbour).
   - Pixels per degree after resizing: ppd_256 = ppd_render × N / L. Radial frequency of FFT bin
     (kx, ky), integer indices in [−128, 127]: f = ppd_render × sqrt(kx² + ky²) / L cycles/deg.
   - Subtract the mean, multiply by a 2D separable Hann window, FFT, amplitude |F| / N².
   - Mask: keep bins with radial index 4 ≤ sqrt(kx² + ky²) ≤ 128 ("excluded … the first four
     frequencies, including DC"); corners beyond 128 dropped, so the mask is circular.
   - Model surface in log10: M(k) = g − log10(radius(k)) (isotropic, slope −1), or g + T(k) for the
     anisotropic template T. Gain g is the only free parameter.
   - Objective (declared interpretation of "fit to the weighted amplitude spectrum by keeping its
     shape unchanged"): residual r(k) = w(k) · (log10|F(k)| − M(k)), w = Mannos–Sakrison S(f)
     normalised to 1 at its peak; g by weighted least squares in closed form; value = Σ r².
     The unweighted value (w ≡ 1) is stored too.
3. **Replication made harder to pass by accident.**
   - Freeze inputs: both passages committed as text; page 20.5 × 28.5 cm at 5.67 px/mm
     (1162 × 1616 px); 2.54 cm margins (Word default, declared assumption); "interlinear spacing of
     1.15" read as 1.15 × the font's line height (declared; the paper says "points"). Each font's
     file path and sha256 recorded in the validation JSON.
   - Report per passage, the two-passage mean, and leave-one-font-out ρ range.
   - **Baseline:** a three-class guess (monospace < sans < serif) already scores ρ = 0.894 on the
     paper's AC values for these 11 fonts. Gate for AC: ρ above that baseline (> 0.894). Gate for the
     residual: ρ ≥ 0.618 (one-sided p < 0.025 for n = 11), up from 0.5 (p ≈ 0.06).
   - **Numerical tests on synthetic images** (unit-level, before any font): vertical square-wave
     stripes of period p → AC first-peak lag = p and height ≈ 1; 1/f noise → near-minimal residual;
     a single-frequency grating → large residual; a grating at 3 cpd outweighs the same grating at
     12 cpd once CSF-weighted.
4. **Existing scores cannot move.** The new fields are added to existing records, not by a full
   rerun: `font-metrics.py --text-image-only` loads `docs/font-metrics.json`, measures the new
   fields for each record's (path, index), writes them back, and adds or drops no face. Check: bands,
   every family's score dict, and both ordered rank lists identical before/after.
5. **Leaderboard integration.**
   - `sort_attr` keeps 6 significant digits (`format(value, ".6g")`) instead of rounding to 6
     decimals, which turns 3.40e-12 into 0.0. Existing columns' values are unchanged by this (check
     every `data-v` before/after).
   - The new `image` group is added to the CSS rule at font-report.py:943 and the JS group lists at
     :1050 and :1111; toggling, the `comfort` view and reloading `#board?view=comfort` are tested in a
     browser.
6. **What the numbers can be read as for code.**
   - Column headers: "stripe peak" and "1/f residual", group "text-image statistics". Tooltip and
     method note: "predicted reading speed / comfort in prose studies (Wilkins 2020); not calibrated
     for code".
   - The columns show the **code** sample (the report is about terminals); the prose value and the
     prose–code difference are in the per-font details, as a content-sensitivity number.
   - Monospace cells repeat every advance width, so the AC first peak can sit at the cell pitch
     rather than the stroke spacing. Store the peak lag; when it is within ±10% of the advance,
     flag the cell ("cell pitch") so it is not read as a letterform property.

## Model variant (user's decision, 2026-11-30)

Ship **column E**: the isotropic cone with Mannos–Sakrison weighting. `fft_model` = "E (isotropic,
CSF-weighted)". It is labelled as the column E variant in the method note, the column tooltip and
the validation JSON. Because Wilkins 2020 used column F, Table 1 agreement for the residual is
**exploratory**: the gate still sets the "not replicated" marking, but the note says the published
values came from a different variant. Column F is added later only if the 350-image Barcelona
template can be obtained (the database page at cvc.uab.es returned 404 on 2026-11-30). The paper
reports E and F explaining "around 28%" of the variance together, and anisotropy alone giving a
"marginal improvement" (19% vs 17.5% without weighting).

## As built (2026-11-30): where the implementation departs from this design

- **CSF test:** Mannos–Sakrison peaks near 8 cpd, so "3 cpd outweighs 12 cpd" was wrong. The test
  checks the paper's own figure instead: 1 cpd weighs 0.46 of 3 cpd.
- **Samples:** Project Gutenberg was down; both prose passages come from Wikisource (chapter 1 of
  each novel), ASCII-normalised and frozen. The code sample is 64 lines of fetch-recent-fonts.py.
- **sort_attr unchanged.** Measured residuals are around 3,000, not 1e-12, so the rounding that
  Codex flagged cannot collapse them. The two new columns still emit their own 6-significant-digit
  sort keys; every existing column's `data-v` is unchanged (checked).
- **Second view:** the stripe peak replicated, so a "Predicted reading speed" view (`#board?view=stripes`)
  is offered under the same rule as the comfort view. The comfort view is withheld.
- **Faces measured:** upright faces, plus italics whose family has no upright face in the same
  folder (655 of 1,215); the report reads only each family's upright representative.
- **Unhinted run** is an 8x oversampled render averaged down, with line breaks fixed at 1x;
  Pillow exposes no switch to turn FreeType hinting off.
- **Staleness:** the measurement fingerprint hashes all of text_image.py and the samples; the
  validation also records a fingerprint of validate-text-image.py, and the report requires both.
- **Result:** stripe peak rho 0.929 (oversampled 0.920) vs class baseline 0.894: replicated.
  1/f residual rho -0.518 (oversampled -0.345) vs bar 0.618: not replicated. A rendering bug
  (Andale Mono prose cut at 80 columns) was found and fixed before this result; the gates were
  not changed.

## Calls made after the builder check (author's calls, check them)

1. **Validation has its own render path.** The 10 non-monospace Table 1 fonts are never in
   font-metrics.json (it keeps only monospaced faces). `validate-text-image.py` renders them itself,
   wrapping proportional text by measured advance to the paper's 20.5 cm page minus 2.5 cm margins.
   Both scripts share the two measurement functions (import from font-metrics.py, or a small shared
   module), not the page renderer.
2. **Paper geometry in FreeType terms:** 10 pt = 10/72 in = 3.528 mm -> 20.0 px at 5.67 px/mm;
   line pitch = default line height x 1.15. Prose passages: the opening paragraphs of Trollope's
   *The Small House at Allington* and Eliot's *Middlemarch* (public domain; the paper's exact excerpt
   is unknown, and it reports content has little effect). Rasteriser: the existing renderer's
   settings (Pillow/FreeType grayscale, the font's own hinting), same as every other measure here.
   Sensitivity check: also run the validation with hinting off and print both rho values.
3. **Validation is a pipeline step, and staleness is detected.** Both scripts record
   `algorithm_version` (sha256 of the two measurement functions' source). The report shows the
   replication result only when the validation JSON's version equals the metrics' version; a missing
   or stale file is shown as "not checked". AGENTS.md's re-run command becomes:
   `font-metrics.py ... && validate-text-image.py && font-report.py`.
4. **Redundancy check** is per ranked design, using the representative face's value (the same face
   the report already scores), against the family's axis scores; printed as one short HTML table in
   the method section, not saved separately.
5. **Runtime** limit is soft: measure each face once per sample, record wall time before/after in
   the STATE file. If over 2x, measure only each family's representative-candidate faces (upright,
   weight 400 nearest) and say so.
6. **Ranking-invariance check** is a scratch script (the Varcoda one was not committed): build
   families from old and new metrics through font-report.py's own functions and compare every
   score dict per family; must report 0 moved.

## Left to the builder

File layout of samples; whether AC uses FFT-based or direct correlation (must equal corr2 per lag);
exact crop when a page is smaller than 512 px (render a taller page instead of padding).

## Open, user's call (not part of this change)

- Whether to include the newly installed Arundina Sans Mono Scaled (full rerun moves 69 scores).
- Whether a passing replication later earns these measures a place in a ranking (option B or C).
