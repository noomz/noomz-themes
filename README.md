# noomz-themes

High-contrast themes for agent CLIs.

Currently included for Claude Code, pi.dev, Hermes Agent, and kitty:

- `modus-operandi`
- `modus-operandi-tinted` (uses canonical `modus-operandi-tinted` palette values from https://protesilaos.com/emacs/modus-themes-colors)
- `kanagawa` (Kanagawa Lotus-inspired light adaptation)
- `kanagawa-wave` (Kanagawa Wave-inspired dark adaptation)
- `tokyo-night-day` (TokyoNight Day-inspired adaptation)
- `tokyo-night-storm` (dark blue Storm palette)
- `ayu-light` and `ayu-mirage` (light and dark Ayu adaptations)
- Sonokai: `sonokai` (Default), `sonokai-shusia`, `sonokai-andromeda`, `sonokai-atlantis`, `sonokai-maia`, and `sonokai-espresso` (all five clients). In Claude Code, pi, kitty, Herdr and tuios these keep sainnhe's upstream colours, as nvim shows them; the contrast-repaired ports ship there as `sonokai*-wcag`. Hermes keeps the repaired colours under the plain slugs.
- `everforest-light` (Everforest Light Medium; failing roles lightness-repaired to 4.5:1 on `bg0`)
- `everforest-dark` (Everforest Dark Medium; grey1 `#939f97` lifted to 4.5:1 on `bg0`)
- `gruvbox-light` (Gruvbox light; gray, green, yellow, aqua lifted to 4.5:1 on `bg0`)
- `gruvbox-dark` (Gruvbox dark; gray `#9a8c7e` and red `#fb5440` lifted to 4.5:1 on `#282828`)
- `flexoki-light` (Flexoki light; yellow, green, cyan lifted to 4.5:1 on paper)
- `flexoki-dark` (Flexoki dark; red and blue lifted to 4.5:1 on base-950)
- `primer-light` (GitHub Primer light ANSI; blueBright and magentaBright lifted to 4.5:1 on canvas)
- `primer-dark` (GitHub Primer dark ANSI; gray `#757d89` lifted to 4.5:1 on canvas)
- `catppuccin-latte` (Catppuccin Latte; failing accents lightness-repaired to 4.5:1 on base)
- `catppuccin-frappe` (Catppuccin Frappé dark palette)
- `catppuccin-macchiato` (Catppuccin Macchiato dark palette)
- `catppuccin-mocha` (Catppuccin Mocha dark palette)
- `noomz-rose-pine` (Rosé Pine main dark palette)
- `noomz-rose-pine-moon` (Rosé Pine Moon dark palette)
- `noomz-rose-pine-dawn` (Rosé Pine Dawn light palette)
- `noomz-rose-pine-dawn-contrast` (higher-contrast Rosé Pine Dawn adaptation)

The palettes keep readability high while darkening low-contrast text where needed, especially collapsed-output hints, file/link paths, dim metadata, neutral borders, and selection surfaces.

Dark Catppuccin flavors keep the upstream accents. Dim and comment text uses the first of Overlay 2, Subtext 0, or Subtext 1 that reaches 4.5:1 on the base color, which is Overlay 2 in Frappé, Macchiato, and Mocha. Latte keeps Subtext 1 for dim text; accents that fail 4.5:1 on base are lightness-repaired (hue and saturation stay).

Other repaired ports use the same 0.004-step HLS lightness move as `docs/palette-report.html`. Faded/neutral ramps that were not a failing body, dim, or accent role stay upstream.

For a warm dark theme, try `sonokai-espresso`; for pink accents on plum, try `sonokai-shusia`. Install with `bash scripts/install.sh`, then use `/theme sonokai-espresso` in Claude Code or `/skin sonokai-espresso` in Hermes. In pi, kitty, and the patched Herdr picker, select the same slug.

Palette sources:

- Sonokai: [sainnhe’s six upstream palettes](https://github.com/sainnhe/sonokai/blob/b023c5280b16fe2366f5e779d8d2756b3e5ee9c3/autoload/sonokai.vim) ([MIT license](licenses/sonokai.txt)). The ports keep upstream backgrounds; only the `-wcag` ports and Hermes adjust foreground lightness.

- Modus: https://protesilaos.com/emacs/modus-themes-colors
- Kanagawa/Kawakawa adaptation: https://github.com/rebelot/kanagawa.nvim
- Tokyo Night: https://github.com/folke/tokyonight.nvim ([Storm palette by Folke Lemaitre](https://github.com/folke/tokyonight.nvim/blob/cdc07ac78467a233fd62c493de29a17e0cf2b2b6/extras/kitty/tokyonight_storm.conf))
- Ayu: [upstream Light and Mirage palettes](https://github.com/ayu-theme/ayu-colors/tree/c6e86054896ef10c69ba899dc11fdad0e004d4d3/themes). These ports adapt the upstream hue seeds and adjust foreground lightness for contrast.
- Everforest Light Medium: https://github.com/sainnhe/everforest/blob/master/palette.md
- Gruvbox: https://github.com/morhetz/gruvbox
- Flexoki: https://stephango.com/flexoki
- Catppuccin: https://github.com/catppuccin/palette
- GitHub Primer: https://github.com/primer/primitives
- Rosé Pine: https://rosepinetheme.com/

## Install

Run the installer to copy all supported themes into local agent config directories:

```sh
bash scripts/install.sh
```

Claude themes are copied to `~/.claude/themes/` and to every existing CCS profile under `~/.ccs/instances/*/themes/`.

### Claude Code

```sh
mkdir -p ~/.claude/themes
cp themes/claude/*.json ~/.claude/themes/
```

Then select one inside Claude Code:

```text
/theme modus-operandi
/theme modus-operandi-tinted
/theme kanagawa
/theme kanagawa-wave
/theme tokyo-night-day
/theme tokyo-night-storm
/theme ayu-light
/theme ayu-mirage
/theme everforest-light
/theme everforest-dark
/theme gruvbox-light
/theme gruvbox-dark
/theme flexoki-light
/theme flexoki-dark
/theme primer-light
/theme primer-dark
/theme catppuccin-latte
/theme catppuccin-frappe
/theme catppuccin-macchiato
/theme catppuccin-mocha
/theme noomz-rose-pine
/theme noomz-rose-pine-moon
/theme noomz-rose-pine-dawn
/theme noomz-rose-pine-dawn-contrast
```

### pi.dev

Preferred custom theme location:

```sh
mkdir -p ~/.pi/agent/themes
cp themes/pi.dev/*.json ~/.pi/agent/themes/
```

Then set `theme` to one theme slug in `~/.pi/agent/settings.json`, for example `modus-operandi`, `kanagawa`, `kanagawa-wave`, `tokyo-night-day`, `tokyo-night-storm`, `ayu-light`, `ayu-mirage`, `everforest-light`, `everforest-dark`, `gruvbox-light`, `gruvbox-dark`, `flexoki-light`, `flexoki-dark`, `primer-light`, `primer-dark`, `catppuccin-latte`, `catppuccin-frappe`, `catppuccin-macchiato`, `catppuccin-mocha`, `noomz-rose-pine`, `noomz-rose-pine-moon`, `noomz-rose-pine-dawn`, or `noomz-rose-pine-dawn-contrast`.

### Hermes Agent

```sh
mkdir -p ~/.hermes/skins
cp themes/hermes/*.yaml ~/.hermes/skins/
```

Then select one inside Hermes:

```text
/skin modus-operandi
/skin modus-operandi-tinted
/skin kanagawa
/skin kanagawa-wave
/skin tokyo-night-day
/skin tokyo-night-storm
/skin ayu-light
/skin ayu-mirage
/skin everforest-light
/skin everforest-dark
/skin gruvbox-light
/skin gruvbox-dark
/skin flexoki-light
/skin flexoki-dark
/skin primer-light
/skin primer-dark
/skin catppuccin-latte
/skin catppuccin-frappe
/skin catppuccin-macchiato
/skin catppuccin-mocha
/skin noomz-rose-pine
/skin noomz-rose-pine-moon
/skin noomz-rose-pine-dawn
/skin noomz-rose-pine-dawn-contrast
```

To make it the default, set:

```sh
hermes config set display.skin modus-operandi
```

### Herdr

Run `bash scripts/install.sh --herdr-only` to copy the TOML presets to
`${XDG_CONFIG_HOME:-$HOME/.config}/herdr/themes/` without changing the active theme.
The full installer also copies them. On the noomz fork with file-theme support,
reopen Settings → Theme and scroll past the built-ins to preview or apply a preset.
Stock Herdr 0.9.5 reads custom colors inline, not from a theme directory. To apply one later, merge the preset’s `[theme.custom]`
keys into that table in your Herdr config; do not add a second table of the same name.

Regenerate the presets with `python3 scripts/emit-herdr-themes.py`, then `python3 scripts/emit-sonokai-upstream.py` for the upstream Sonokai kitty and Herdr themes. The generator
skips palettes Herdr already ships: Catppuccin Latte and Mocha, both Gruvbox
variants, Kanagawa Lotus and Wave, Rosé Pine and Dawn, and Tokyo Night Day.
Rosé Pine Moon and the higher-contrast Dawn remain separate presets.

### kitty

Preferred custom theme location:

```sh
mkdir -p ~/.config/kitty/themes
cp themes/kitty/*.conf ~/.config/kitty/themes/
```

Then pick one with kitty's theme kitten:

```sh
kitty +kitten themes primer-dark
```

Gruvbox Dark and Light and Ayu Light and Mirage are omitted from the kitty ports. The kitty-themes catalog already ships them.

### tuios

Run `bash scripts/install.sh --tuios-only` to copy the JSON themes into tuios's themes
directory (`~/Library/Application Support/tuios/themes/` on macOS, or
`$XDG_CONFIG_HOME/tuios/themes/` when that is set). The full installer also copies them.
Running clients pick them up at once. Then pick one with `Ctrl+P` → Theme picker, or set it:

```toml
[appearance]
theme = "sonokai-espresso"
```

Regenerate them with `python3 scripts/emit-tuios-themes.py`. The ANSI slots use the same
mapping as the kitty ports; `chrome` takes the accent and status colours from the pi theme.
The generator skips palettes tuios already ships: Ayu Light and Mirage, all four Catppuccin
flavours, both Gruvbox variants, Kanagawa Wave, Rosé Pine, Moon and Dawn, Tokyo Night Day
and Storm, and Primer dark. Kanagawa Lotus is `kanagawa-lotus`, because tuios's
`kanagawa` is Wave.

## Claude Code validation

Claude Code custom themes use the documented `name`, `base`, and `overrides` contract. Unknown override tokens are silently ignored by Claude Code, so this repo includes a validator to catch schema mistakes, invalid color syntax, and accidental undocumented tokens.

Validate the repo themes:

```sh
python3 scripts/validate-claude-theme.py themes/claude/*.json
```

Validate the active installed Claude Code copies:

```sh
python3 scripts/validate-claude-theme.py ~/.claude/themes/modus-operandi*.json
```

Validate all known active copies, including CCS-managed instances:

```sh
python3 scripts/validate-claude-theme.py \
  ~/.claude/themes/modus-operandi*.json \
  ~/.ccs/instances/work/themes/modus-operandi*.json \
  ~/.ccs/instances/personal/themes/modus-operandi*.json \
  themes/claude/*.json
```

For CI-like checks, fail on undocumented tokens too:

```sh
python3 scripts/validate-claude-theme.py --strict-tokens themes/claude/*.json
```

The active Claude Code preference should select the custom theme slug:

```sh
python3 - <<'PY'
import json, pathlib
print(json.loads(pathlib.Path('~/.claude/settings.json').expanduser().read_text()).get('theme'))
PY
```

Expected output:

```text
custom:modus-operandi
```

If CCS manages separate Claude instances, also confirm the intended theme slug in `~/.ccs/config.yaml` if that config is used by the instance.

### Runtime smoke testing

Claude Code reloads theme file edits from `~/.claude/themes/`. For disputed UI areas, temporarily set a known token to an obvious value, save the file, confirm the running Claude Code session changes, then revert it.

Useful token probes:

- collapsed hints: `inactive`, `subtle`
- picker/autocomplete/selection: `suggestion`
- input shell mode: `bashBorder`
- permission prompts: `permission`
- plan mode: `planMode`
- fullscreen message panels: `userMessageBackground`, `bashMessageBackgroundColor`, `messageActionsBackground`

Claude Code does not control the terminal application's canvas/background. These theme files can change message blocks, text colors, borders, selections, and related Claude UI tokens, but the full terminal page background comes from the terminal emulator profile (or from Claude internals not exposed as documented theme tokens). If the whole terminal background is too bright, adjust the terminal emulator profile instead, or use an ANSI-based Claude theme base such as `light-ansi` together with the terminal ANSI palette and background color.

Recommended terminal profile background colors:

| Theme | Terminal background |
| --- | --- |
| `modus-operandi` | `#fcf7ed` |
| `modus-operandi-tinted` | `#fbf7f0` |
| `kanagawa` | `#f2ecbc` |
| `kanagawa-wave` | `#1f1f28` |
| `tokyo-night-day` | `#e1e2e7` |
| `tokyo-night-storm` | `#24283b` |
| `ayu-light` | `#fcfcfc` |
| `ayu-mirage` | `#242936` |
| `everforest-light` | `#fdf6e3` |
| `catppuccin-latte` | `#eff1f5` |
| `catppuccin-frappe` | `#303446` |
| `catppuccin-macchiato` | `#24273a` |
| `catppuccin-mocha` | `#1e1e2e` |
| `noomz-rose-pine` | `#191724` |
| `noomz-rose-pine-moon` | `#232136` |
| `noomz-rose-pine-dawn` | `#faf4ed` |
| `noomz-rose-pine-dawn-contrast` | `#faf4ed` |

If using cmux or another terminal wrapper, identify the host terminal profile before changing colors; do not kill production cmux processes just to force a reload.

## Files

```text
themes/
  claude/*.json
  pi.dev/*.json
  hermes/*.yaml
  tuios/*.json
scripts/
  install.sh
  emit-tuios-themes.py
  validate-claude-theme.py
  palette-report.py
  fetch-recent-fonts.py
  font-metrics.py
  font-report.py
  font-report-meta.json
docs/
  palette-report.html
  font-report.html
```

## Palette evaluation

`scripts/palette-report.py` measures every palette on WCAG 2.1 and APCA 0.1.9 (body text, dim text, worst accent, accent coverage, Oklab colour and accent separation, glare/halation headroom, and the lightness cost of repairing a failing accent). Both standards gate the accent terms — an accent counts toward coverage only if it clears 4.5:1 *and* APCA's Lc 60 content floor — then writes a self-contained report with per-mode leaderboards under two weightings (contrast-first and long-session), spider graphs, and a simulated terminal pane per palette (eight canonical ANSI roles drawn from the palette, plus a derived bright row):

```sh
python3 scripts/palette-report.py   # -> docs/palette-report.html
```

Open the HTML directly (`file://`); it has no external references. Hexes in the report are canonical upstream values, not the local ports, so the report stays valid when a port drifts.

## Typeface evaluation

`scripts/font-metrics.py` measures every monospaced font installed on the machine — outlines via fontTools, rasterisation via FreeType through Pillow — and writes `docs/font-metrics.json`. `scripts/font-report.py` turns that into `docs/font-report.html`:

```sh
python3 scripts/font-metrics.py        # -> docs/font-metrics.json (~3 min, ~580 faces)
python3 scripts/font-report.py         # -> docs/font-report.html
```

What is measured: x-height and cap-height from the outlines, cell advance and columns per screen, ink density of a screenful of text at 13&nbsp;px, stroke contrast from a rasterised `o`, the symmetric-difference distance of 34 confusable glyph pairs at design size and at 13&nbsp;px, the disambiguating cues on `0`, `1`, `l` and `I` (marked zero, flag, base, arm, foot, serifs), rule-glyph continuity across cell edges, icon and block coverage, weight ladder with the stem width of every installed weight, hinting and outline format.

The inventory walks the standard font directories and keeps a face when its printable ASCII
advances are all equal, rather than asking fontconfig for `spacing=100` — fontconfig reports
Monaco's spacing as dual, so a fontconfig-only inventory drops a font the terminal's picker
still offers. `docs/font-inventory.json` records what was scanned, kept and skipped, and the
report reconciles that against the list the terminal's font picker shows.

The report uses the evidence honestly: no study ranks typefaces by eye strain, so it ranks properties the literature does support (x-height and aperture, weight, spacing, cell geometry) and labels every axis with its evidence status. The polarity weight recommendation is marked as convention, because no weight × polarity trial exists.

The report also generates **ready-to-copy config** for the terminals installed here — kitty,
Ghostty, wezterm, Alacritty and iTerm2 — one block per font, with the point size, cell-width
and line-height adjustments derived from the measurements, and a copy button per block. Syntax
is checked against the installed versions, which matters: kitty 0.49 removed
`adjust_line_height` in favour of `modify_font cell_height`. Cover the top twelve fonts by
default; `--config-fonts 0` emits a block for every ranked font.

The leaderboard sorts on any column and filters by where the font is installed, licence, release year, zero style, ligatures, real italic, variable axes, a weight in the dark-mode band, built-in Nerd icons, and Cyrillic or Greek coverage. Three hidden column groups add the eight axis scores, glyph coverage, and licence and faces. Named views such as *Small screen*, *Hex and IDs* and *New and free* set a sort and filters together, and the URL keeps the state, so `font-report.html#board?view=hex` opens that view. The post-2019, polarity and ambiguity tables sort on any column too. Licence comes from each font file's licence text (name ID 13 and 14), then the catalogue, then whether macOS ships the file.

The terminal preview shows every ranked font in the same session, with the palettes that won the palette report, read from `themes/claude/modus-operandi.json` and `themes/claude/catppuccin-mocha.json`. Installed fonts only display on machines that have them, and uninstalled test fonts load from `docs/fonts/`, so that directory must be published beside the report. A preview that cannot get its font says so in its caption. The metrics do not depend on either. `docs/font-metrics.json` is generated data — it is not tracked in git.

### Testing fonts you have not installed

The report also tests every [programmingfonts.org](https://www.programmingfonts.org/) font with a release year after 2019. Nothing is installed: files go to the gitignored `.cache/recent-fonts/`, which only the measurement reads, and the catalogue's webfonts go to the gitignored `docs/fonts/` for the previews.

```sh
uv run scripts/fetch-recent-fonts.py                      # -> .cache/recent-fonts, docs/fonts, docs/recent-fonts.json
python3 scripts/font-metrics.py --extra-fonts .cache/recent-fonts
python3 scripts/font-report.py
```

A fresh clone has the report but not the fonts, so run `uv run scripts/fetch-recent-fonts.py --webfonts-only` to get the previews. It works from the tracked manifest and measures nothing. Each file comes from the catalogue commit the manifest records (or, for a hand-added font, from its repository's pinned commit), and a file already in `docs/fonts` is kept only while its git blob hash matches that commit and it parses as a WOFF2 font. Files over 2.5 MiB are left out so the published site fits artifact-host's 32 MiB limit, so publish the reports and `fonts/` rather than all of `docs/`, whose JSON would push it over.

The Homebrew cask supplies the full release where one exists, and the catalogue's webfont is the fallback. Commercial fonts are listed but not downloaded.

Only fonts whose licence allows it are served beside the report. `WITHHELD` in `scripts/fetch-recent-fonts.py` lists the 8 that are measured but not served, each with its reason: no redistribution grant, a modified copy where the grant covers only copies, or a subset or unverifiable build that keeps a Reserved Font Name. The fetch writes `docs/fonts/LICENSES.txt` with every served font's copyright line and licence, plus the full OFL and MIT texts from `scripts/licences/`. It stops with an error if a served file has no copyright line or an unrecognised licence. Then the font needs a `NOTICE` entry, read from its upstream licence file, or a `WITHHELD` entry. `docs/recent-fonts.json` records the catalogue commit and the outcome for every selected font.

A font the catalogue does not list yet goes in `EXTRA_FONTS` in `scripts/fetch-recent-fonts.py`: its upstream GitHub repository, pinned to a commit, with path patterns for the TrueType files to measure and the WOFF2 files to preview. Every file must match that commit's git blob hash. `uv run scripts/fetch-recent-fonts.py --extras-only` refetches just those rows into the existing manifest and leaves the catalogue rows alone; then re-run the two font scripts. A full fetch includes them too, and skips one once the catalogue lists it. Varcoda Mono 1.7.0 and OpenMono 1.002 (normal width, plus OpenMono Nerd, measured but not served) are tested this way. An entry without `webfonts` is measured only.

A variable file measures at its default instance only, so a family installed only as variable files would show one weight. `font-metrics.py` writes each named instance of such a family to the gitignored `.cache/variable-instances/` and measures those too, the way `fetch-recent-fonts.py` already does for downloads.

Test fonts are read on the installed fonts' scale, so adding one cannot change an installed font's score. Webfonts stop at four faces, so `docs/recent-fonts-control.json` records how far that moves a score. To rebuild it:

```sh
uv run scripts/fetch-recent-fonts.py --prefer webfont --cache "$DIR/cache" --manifest "$DIR/recent-fonts.json"
python3 scripts/font-metrics.py --extra-fonts "$DIR/cache" --out "$DIR/font-metrics.json" --inventory "$DIR/font-inventory.json"
python3 scripts/font-report.py --write-control "$DIR"
```

### Text-image statistics

Two leaderboard columns, in the *text-image statistics* group, are measured on a rendered page instead of on glyphs. `scripts/text_image.py` sets 80 columns of code and a prose passage at 13 px on a 2x display, at the font's own line height, and analyses the central 512 px square:

- **Stripe peak**: the first peak of the horizontal autocorrelation (Wilkins, Smith & Penacchio 2020, *Vision* 4(1):18). It is higher when vertical strokes repeat more evenly, and in their prose studies such text was read more slowly.
- **1/f residual**: how far the contrast-sensitivity-weighted Fourier spectrum departs from the 1/f cone of natural scenes (Penacchio & Wilkins 2015, *Vision Research* 108:1-7, the circular-cone variant, Table 1 column E). In their studies a larger departure went with more discomfort and with less-preferred text settings.

Both were calibrated on prose read by students, not on code. Neither measures eye strain, and neither feeds a ranking. `scripts/validate-text-image.py` renders the paper's Table 1 fonts that ship with macOS the way the paper set them and checks the rank order against its values. It writes `docs/text-image-validation.json`. A column whose check fails, or was run for another algorithm version, is marked in its header, and its named view is withheld. On this machine the stripe peak replicates (rho 0.929 against a 0.894 class-only baseline) and the 1/f residual does not (rho -0.518).

To add the columns to existing measurements without re-measuring anything else:

```sh
python3 scripts/font-metrics.py --text-image-only
python3 scripts/validate-text-image.py
python3 scripts/font-report.py
python3 -m pytest tests/test_text_image.py
```

A full `font-metrics.py` run measures them too, on upright faces only, because the report reads each family's upright representative. The prose samples come from Wikisource (*The Small House at Allington* and *Middlemarch*, chapter 1) and are frozen in `scripts/text-image-samples/`, with the code sample. The algorithm version hashes the code and the samples, so changing either marks the replication as not checked until it is re-run.

## License

MIT
