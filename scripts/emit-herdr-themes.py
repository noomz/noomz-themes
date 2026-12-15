#!/usr/bin/env python3
"""Generate Herdr custom-color snippets for palettes absent from Herdr 0.9.5."""
import json
import re
from pathlib import Path

THEMES = Path(__file__).resolve().parents[1] / "themes"
# Repo slug -> equivalent built-in (including differently named variants).
BUILT_INS = {
    "catppuccin-latte": "catppuccin-latte", "catppuccin-mocha": "catppuccin",
    "gruvbox-dark": "gruvbox", "gruvbox-light": "gruvbox-light",
    "kanagawa": "kanagawa-lotus", "kanagawa-wave": "kanagawa",
    "noomz-rose-pine": "rose-pine", "noomz-rose-pine-dawn": "rose-pine-dawn",
    "tokyo-night-day": "tokyo-night-day",
}


def render(theme):
    v, c, e = theme["vars"], theme["colors"], theme["export"]
    roles = dict(accent=c["accent"], panel_bg=e["pageBg"], sidebar_bg=e["pageBg"],
                 active_row_bg=e["cardBg"], selection_bg=c["selectedBg"],
                 surface0=e["cardBg"], surface1=c["border"], surface_dim=e["cardBg"],
                 overlay0=c["dim"], overlay1=c["muted"], text=c["text"],
                 subtext0=c["muted"], green=c["success"], yellow=c["warning"],
                 red=c["error"], blue=c["mdLink"])
    for role, keys in {"mauve": ("mauve", "purple", "iris"),
                       "teal": ("teal", "cyan", "aqua", "foamDark1"),
                       "peach": ("peach", "orange", "rose")}.items():
        roles[role] = next(k for k in keys if k in v)
    lines = ["[theme.custom]"]
    for role, ref in roles.items():
        color = v.get(ref, ref)
        if not re.fullmatch(r"#[0-9a-fA-F]{6}", color):
            raise ValueError(f"{theme['name']}: invalid {role} color {color!r}")
        lines.append(f'{role} = "{color}"')
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    out = THEMES / "herdr"
    out.mkdir(exist_ok=True)
    for path in sorted((THEMES / "pi.dev").glob("*.json")):
        if path.stem not in BUILT_INS:
            # Upstream sonokai presets come from emit-sonokai-upstream.py.
            if path.stem.startswith("sonokai") and not path.stem.endswith("-wcag"):
                continue
            (out / path.with_suffix(".toml").name).write_text(render(json.loads(path.read_text())))
