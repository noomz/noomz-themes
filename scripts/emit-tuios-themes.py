#!/usr/bin/env python3
"""Emit themes/tuios/<slug>.json from pi.dev vars, reusing the kitty ANSI mapping.

Skips palettes that tuios already ships as a built-in theme.
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'themes' / 'tuios'

spec = importlib.util.spec_from_file_location('kitty', ROOT / 'scripts' / 'emit-kitty-themes.py')
kitty = importlib.util.module_from_spec(spec)
spec.loader.exec_module(kitty)
spec = importlib.util.spec_from_file_location('sonokai', ROOT / 'scripts' / 'emit-sonokai-upstream.py')
sonokai = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sonokai)
SONOKAI = sonokai.palettes()

# Repo slug -> tuios built-in with the same upstream palette.
BUILT_INS = {
    'ayu-light': 'ayu_light', 'ayu-mirage': 'ayu_mirage',
    'catppuccin-frappe': 'catppuccin_frappe', 'catppuccin-latte': 'catppuccin_latte',
    'catppuccin-macchiato': 'catppuccin_macchiato', 'catppuccin-mocha': 'catppuccin_mocha',
    'gruvbox-dark': 'gruvbox_dark', 'gruvbox-light': 'gruvbox_light',
    'kanagawa-wave': 'kanagawa',
    'noomz-rose-pine': 'rose_pine', 'noomz-rose-pine-moon': 'rose_pine_moon',
    'noomz-rose-pine-dawn': 'rose_pine_dawn',
    'tokyo-night-day': 'tokyonight_day', 'tokyo-night-storm': 'tokyonight_storm',
    'primer-dark': 'primer',
}

# Repo slug -> tuios id, where the slug is already a built-in id for another palette.
RENAMES = {'kanagawa': 'kanagawa-lotus'}

SLOTS = ['black', 'red', 'green', 'yellow', 'blue', 'purple', 'cyan', 'white']


def render(slug, theme):
    a = sonokai.kitty_colors(SONOKAI[slug]) if slug in SONOKAI else kitty.ansi(theme)
    v, c = theme['vars'], theme['colors']
    ref = lambda key: v.get(c[key], c[key]).lower()
    out = {
        'id': slug,
        'display_name': slug,
        'dark': kitty.pr.rel_lum(kitty.pr.hex2rgb(a['background'])) < 0.5,
        'fg': a['foreground'], 'bg': a['background'], 'cursor': a['cursor'],
    }
    for i, name in enumerate(SLOTS):
        out[name] = a[f'color{i}']
    for i, name in enumerate(SLOTS):
        out[f'bright_{name}'] = a[f'color{i + 8}']
    out['chrome'] = {
        'accent': ref('accent'), 'success': ref('success'),
        'warning': ref('warning'), 'error': ref('error'), 'info': ref('mdLink'),
    }
    return json.dumps(out, indent=2) + '\n'


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    wrote = skipped = 0
    for path in sorted((ROOT / 'themes' / 'pi.dev').glob('*.json')):
        slug = path.stem
        if slug in BUILT_INS:
            print(f'skip (tuios has {BUILT_INS[slug]}) {slug}')
            skipped += 1
            continue
        tid = RENAMES.get(slug, slug)
        (OUT / f'{tid}.json').write_text(render(tid, json.loads(path.read_text())))
        wrote += 1
        print(f'wrote {tid}')
    print(f'done wrote={wrote} skipped={skipped}')


if __name__ == '__main__':
    main()
