#!/usr/bin/env python3
"""Emit kitty and Herdr Sonokai themes from sainnhe's palettes, unrepaired.

The pi.dev ports lift accents and grey to 4.5:1 against tinted diff panels; those
land in themes/{kitty,herdr}/sonokai*-wcag.*. These files keep upstream values so
the terminal matches nvim: dim grey for secondary text, mid-tone accents.
ANSI mapping follows sonokai's own terminal colours (colors/sonokai.vim).
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('kitty', ROOT / 'scripts' / 'emit-kitty-themes.py')
kitty = importlib.util.module_from_spec(spec)
spec.loader.exec_module(kitty)


def kitty_colors(p):
    ansi = [p['red'], p['green'], p['yellow'], p['blue'], p['purple'], p['orange']]
    colors = dict(
        background=p['bg0'], foreground=p['fg'], cursor=p['orange'],
        selection_background=p['bg3'], selection_foreground=p['fg'], url_color=p['blue'],
        color0=p['black'], color7=p['fg'], color8=p['grey'], color15=p['fg'],
        active_tab_foreground=p['bg0'], active_tab_background=p['red'],
        inactive_tab_foreground=p['fg'], inactive_tab_background=p['bg1'],
    )
    for i, hx in enumerate(ansi, 1):
        colors[f'color{i}'] = colors[f'color{i + 8}'] = hx
    return colors


def herdr_toml(p):
    roles = dict(
        accent=p['red'], panel_bg=p['bg0'], sidebar_bg=p['bg0'], active_row_bg=p['bg1'],
        selection_bg=p['bg3'], surface0=p['bg1'], surface1=p['grey_dim'], surface_dim=p['bg1'],
        overlay0=p['grey'], overlay1=p['grey'], text=p['fg'], subtext0=p['grey'],
        green=p['green'], yellow=p['yellow'], red=p['red'], blue=p['blue'],
        mauve=p['purple'], teal=p['filled_blue'], peach=p['orange'],
    )
    return '[theme.custom]\n' + ''.join(f'{k} = "{v}"\n' for k, v in roles.items())


def palettes():
    data = json.loads((ROOT / 'scripts' / 'sonokai-palettes.json').read_text())
    return {('sonokai' if style == 'default' else f'sonokai-{style}'): p for style, p in data.items()}


def main():
    for slug, p in palettes().items():
        (ROOT / 'themes' / 'kitty' / f'{slug}.conf').write_text(kitty.render(slug, kitty_colors(p)))
        (ROOT / 'themes' / 'herdr' / f'{slug}.toml').write_text(herdr_toml(p))
        print(f'wrote {slug}')


if __name__ == '__main__':
    main()
