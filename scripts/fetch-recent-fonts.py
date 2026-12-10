#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# dependencies = ["fonttools", "brotli"]
# ///
"""Download the programmingfonts.org fonts released after CUTOFF_YEAR for measuring.

EXTRA_FONTS adds fonts the catalogue does not list yet, from their upstream repository.

Nothing is installed. Files land in a gitignored cache that only font-metrics.py
reads, through --extra-fonts, so the terminal's font list stays as it was.

docs/recent-fonts.json gets one row per catalogue entry, including the ones not
tested, so the report can say what was left out and why.

The catalogue's webfonts also go in docs/fonts, for the report's previews.
--webfonts-only refreshes just those from the existing manifest.
--extras-only refetches the EXTRA_FONTS rows into the existing manifest, leaving the
catalogue rows and commit as they are.

Run with: uv run scripts/fetch-recent-fonts.py
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import tarfile
import tempfile
import time
import urllib.error
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from typing import Any

from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

CUTOFF_YEAR = 2019
SITE = "https://www.programmingfonts.org"
REPO = "https://github.com/braver/programmingfonts"
RAW = "https://raw.githubusercontent.com/braver/programmingfonts"
REPORT_DIR = "docs"
CATALOGUE_KEY = re.compile(r"[A-Za-z0-9][\w.-]*")
WEBFONT_URL = re.compile(
    re.escape(SITE) + r"/fonts/resources/([A-Za-z0-9][\w.-]*/[A-Za-z0-9][\w.-]*\.woff2)")
# artifact-host takes one 32 MiB tar per publish and every font comes to about 37 MiB.
# Only Cilantro Code Mono's two files pass this, and without them the site fits.
MAX_SERVED_BYTES = 5 * 2 ** 19

# Catalogue key -> Homebrew cask and, where one archive holds several catalogue
# entries or proportional siblings, a filename pattern selecting this entry.
# A cask ships the full upstream release. The catalogue's webfonts stop at four faces.
CASKS: dict[str, tuple[str, str | None]] = {
    "adwaita-mono": ("font-adwaita", r"AdwaitaMono"),
    "annotation-mono": ("font-annotation-mono", None),
    "aporetic-sans": ("font-aporetic", r"aporetic-sans-mono"),
    "aporetic-serif": ("font-aporetic", r"aporetic-serif-mono"),
    "atkinson-hyperlegible": ("font-atkinson-hyperlegible-mono", None),
    "azeret": ("font-azeret-mono", None),
    "chivo": ("font-chivo-mono", None),
    "commit-mono": ("font-commit-mono", None),
    "cozette": ("font-cozette", None),
    "departure-mono": ("font-departure-mono", None),
    "dm-mono": ("font-dm-mono", None),
    "fragment-mono": ("font-fragment-mono", None),
    "geist": ("font-geist-mono", None),
    "google-sans-code": ("font-google-sans-code", None),
    "intel-one-mono": ("font-intel-one-mono", None),
    "ioskeley": ("font-ioskeley-mono", None),
    "jetbrainsmono": ("font-jetbrains-mono", None),
    "julia-mono": ("font-juliamono", None),
    "maple": ("font-maple-mono", None),
    "martian-mono": ("font-martian-mono", r"MartianMono-Std"),
    "miracode": ("font-miracode", None),
    "mona-sans-mono": ("font-mona-sans", r"Mono"),
    "monaspace-argon": ("font-monaspace", r"Argon"),
    "monaspace-krypton": ("font-monaspace", r"Krypton"),
    "monaspace-neon": ("font-monaspace", r"Neon"),
    "monaspace-radon": ("font-monaspace", r"Radon"),
    "monaspace-xenon": ("font-monaspace", r"Xenon"),
    "monocraft": ("font-monocraft", None),
    "myna": ("font-myna", None),
    "nordwand-mono": ("font-nordwand-mono", None),
    "oxproto": ("font-0xproto", None),
    "paper": ("font-paper-mono", None),
    "psudo": ("font-psudofont-liga-mono", None),
    "reddit-sans": ("font-reddit-mono", None),
    "sono": ("font-sono", None),
    "twilio-sans-mono": ("font-twilio-sans-mono", None),
}

# Fonts the catalogue does not list yet, read from the upstream repository at a pinned
# commit. `fonts` and `webfonts` select files by repo path, and every file must match that
# commit's git blob hash. Bump `version` and `commit` together. An entry the catalogue
# starts listing is skipped with a note, so the catalogue row takes over.
EXTRA_FONTS: dict[str, dict[str, Any]] = {
    "varcoda-mono": {
        "name": "Varcoda Mono", "year": 2026, "license": "SIL OFL",
        "author": "The Varcoda Mono Project Authors",
        "website": "https://github.com/solomonabraham/Varcoda-Mono",
        "repo": "solomonabraham/Varcoda-Mono", "version": "1.7.0",
        "commit": "0cf7d3ecc8fd9b17c2b8c015f65a2af6d3572198",
        "fonts": r"fonts/ttf/[\w-]+\.ttf", "webfonts": r"fonts/webfonts/[\w-]+\.woff2",
    },
    # Normal width only: the release also ships four condensed widths, OpenMono Kinky and a Nerd build.
    "openmono": {
        "name": "OpenMono", "year": 2026, "license": "SIL OFL",
        "author": "Anomaly",
        "website": "https://openmono.com/",
        "repo": "anomalyco/openmono", "version": "1.001",
        "commit": "3eeaab3859c4bc7e4bb1a3502900fcdb6c6cffff",
        "fonts": r"fonts/OpenMono/ttf/OpenMono-(?:Thin|ExtraLight|Light|Regular|Medium|SemiBold|Bold"
                 r"|ExtraBold|Black)?(?:Italic)?\.ttf",
        "webfonts": r"fonts/OpenMono/woff2/OpenMono-(?:Regular|Italic|Bold|BoldItalic)\.woff2",
    },
    # Measured, not served: its webfonts are 1.2 MiB each, and its letters are OpenMono's.
    "openmono-nerd": {
        "name": "OpenMono Nerd", "year": 2026, "license": "SIL OFL",
        "author": "Anomaly",
        "website": "https://openmono.com/",
        "repo": "anomalyco/openmono", "version": "1.001",
        "commit": "3eeaab3859c4bc7e4bb1a3502900fcdb6c6cffff",
        "fonts": r"fonts/OpenMonoNerd/ttf/OpenMonoNerd-[A-Za-z]+\.ttf",
    },
}
WEBFONT_NAME = re.compile(r"[A-Za-z0-9][\w-]*\.woff2")

# Fonts whose catalogue webfont is not served beside the report, because its licence does not
# allow it. Checked 2026-11-30 against each file's embedded licence and the upstream licence;
# see .planning/STATE-font-licences.md. The fonts are still measured from the cached release.
WITHHELD: dict[str, str] = {
    "atkinson-hyperlegible": 'the file\'s licence grants use "without derivatives or alteration" '
                             "and no right to redistribute",
    "courier-ibm-dotted": "IBM's Courier grant covers copies, not modified versions, and this is modified",
    "courier-ibm-slashed": "IBM's Courier grant covers copies, not modified versions, and this is modified",
    "hack-ligatured": "relicenses OFL Fira Code glyphs under GPL-3.0, which the OFL does not allow",
    "intel-one-mono": "a subset (684 of 1,043 glyphs) that keeps the Reserved Font Name 'Intel'",
    "mona-sans-mono": "a pre-release build (768 glyphs; the release has 806) under the Reserved Font "
                      "Name 'Mona', which cannot be shown unmodified",
    "monofoki": "version 3.0 is no longer published upstream, so the file cannot be shown "
                "unmodified, and 'Monofoki' is a Reserved Font Name",
    "sligoil": "a rebuilt subset (457 of 891 glyphs) that keeps the Reserved Font Name 'Sligoil'",
}

# The licence notice's line for a served font whose file carries no copyright line, or whose
# upstream licence differs from the catalogue's label: (licence, copyright). Each line is read
# from the upstream licence file named after it.
_MONASPACE = ("OFL", 'Copyright (c) 2023, GitHub https://github.com/githubnext/monaspace, with Reserved '
              'Font Name "Monaspace", including subfamilies "Argon", "Neon", "Xenon", "Radon" and '
              '"Krypton"')  # githubnext/monaspace LICENSE
_TERMINUS = ("OFL", 'Copyright (C) 2020 Dimitar Toshkov Zhekov, with Reserved Font Name "Terminus '
             'Font"')  # consoleet-terminus-4.49.1/OFL.txt
NOTICE: dict[str, tuple[str, str]] = {
    "audio-link": ("public domain", 'llealloo; the font file states "Public Domain"'),
    "drafting": ("OFL", "Copyright 2021 The Drafting Mono Project Authors "
                        "(https://github.com/indestructible-type/Drafting)"),  # OFL.txt
    "geist": ("OFL", "Copyright (c) 2023 Vercel, in collaboration with basement.studio"),  # LICENSE.txt
    "miracode": ("OFL", "Copyright (c) 2022, Idrees Hassan (https://github.com/IdreesInc/Monocraft)"),
    "monaspace-argon": _MONASPACE, "monaspace-krypton": _MONASPACE, "monaspace-neon": _MONASPACE,
    "monaspace-radon": _MONASPACE, "monaspace-xenon": _MONASPACE,
    "monocraft": ("OFL", "Copyright (c) 2022, Idrees Hassan (https://github.com/IdreesInc/Monocraft)"),
    "nordwand-mono": ("MIT", "Copyright (c) 2026 Tanguy VIVIER"),  # tywr/Nordwand-Mono LICENSE.txt
    "oxproto": ("OFL", "Copyright (c) 2026, 0xType Project Authors (https://github.com/0xType)"),
    "serious-shanns": ("MIT", "Original work Copyright (c) 2018 Shannon Miwa; modified work Copyright "
                              "(c) 2019 dtinth; modified work Copyright (c) 2023-2024 Kyle Beechly"),
    "terminus-consoleet": _TERMINUS, "terminus-consoleet-smooth": _TERMINUS,
    "twilio-sans-mono": ("OFL", "© 2021, Sharp Type Co. (Sharp Type Corporation), with Reserved Font "
                                "Names Twilio Sans Mono and its styles"),  # LICENSE.txt
}
LICENCE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "licences")
LICENCE_TEXTS = {"OFL": ("SIL Open Font License 1.1", "OFL-1.1.txt"), "MIT": ("MIT License", "MIT.txt"),
                 "public domain": ("Public domain", None)}
NOTICE_FILE = "fonts/LICENSES.txt"

FONT_FILE = re.compile(r"\.(ttf|ttc|otf|otc)$", re.I)
TRUETYPE_FILE = re.compile(r"\.(ttf|ttc)$", re.I)
JUNK_PATH = re.compile(r"(^|/)(__MACOSX|\._|\.git/)", re.I)
FACE_RULE = re.compile(
    r'font-family:\s*"([^"]+)";\s*font-weight:\s*([^;]+);\s*font-style:\s*([^;]+);'
    r'\s*src:\s*url\("\./([^"]+)"\)')


def read_url(url: str, attempts: int = 3) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "noomz-themes font report"})
    for attempt in range(attempts - 1):
        try:
            with urllib.request.urlopen(request, timeout=120) as response:
                return response.read()
        except (urllib.error.URLError, TimeoutError):
            time.sleep(2 ** attempt)
    with urllib.request.urlopen(request, timeout=120) as response:
        return response.read()


def webfont_faces(stylesheet: str) -> dict[str, list[dict[str, str]]]:
    faces: dict[str, list[dict[str, str]]] = {}
    for key, weight, style, path in FACE_RULE.findall(stylesheet):
        faces.setdefault(key, []).append(
            {"weight": weight.strip(), "style": style.strip(), "url": f"{SITE}/fonts/{path}"})
    return faces


def fetch_cask_archive(token: str, version_cache: dict[str, tuple[str, str]]) -> tuple[str, str]:
    if token not in version_cache:
        env = {**os.environ, "HOMEBREW_NO_AUTO_UPDATE": "1", "HOMEBREW_NO_INSTALL_CLEANUP": "1"}
        subprocess.run(["brew", "fetch", "--cask", token], check=True, capture_output=True,
                       text=True, env=env)
        path = subprocess.run(["brew", "--cache", "--cask", token], check=True,
                              capture_output=True, text=True, env=env).stdout.strip()
        info = subprocess.run(["brew", "info", "--cask", "--json=v2", token], check=True,
                              capture_output=True, text=True, env=env).stdout
        version_cache[token] = (path, json.loads(info)["casks"][0]["version"])
    return version_cache[token]


def members(archive: str) -> dict[str, bytes]:
    """Font files inside a download, by archive path. Paths are only ever matched."""
    if FONT_FILE.search(archive):
        with open(archive, "rb") as handle:
            return {os.path.basename(archive): handle.read()}
    found: dict[str, bytes] = {}
    # Google Fonts casks arrive as a sparse git checkout, not a file.
    if os.path.isdir(archive):
        for root, _dirs, names in os.walk(archive):
            for name in names:
                path = os.path.join(root, name)
                relative = os.path.relpath(path, archive)
                if FONT_FILE.search(name) and not JUNK_PATH.search(relative):
                    with open(path, "rb") as handle:
                        found[relative] = handle.read()
    elif zipfile.is_zipfile(archive):
        with zipfile.ZipFile(archive) as bundle:
            for info in bundle.infolist():
                if FONT_FILE.search(info.filename) and not JUNK_PATH.search(info.filename):
                    found[info.filename] = bundle.read(info)
    elif tarfile.is_tarfile(archive):
        with tarfile.open(archive) as bundle:
            for info in bundle.getmembers():
                if info.isfile() and FONT_FILE.search(info.name) and not JUNK_PATH.search(info.name):
                    found[info.name] = bundle.extractfile(info).read()
    return found


def write_cask_files(archive: str, pattern: str | None, target: str) -> list[str]:
    files = members(archive)
    if pattern:
        files = {path: data for path, data in files.items() if re.search(pattern, path, re.I)}
    # A release often ships one design as both TTF and OTF. Measuring both would
    # count every face twice, so TrueType wins when both are present.
    truetype = {path: data for path, data in files.items() if TRUETYPE_FILE.search(path)}
    files = truetype or files
    written = []
    for path, data in sorted(files.items()):
        name = re.sub(r"[^A-Za-z0-9._-]+", "_", path)
        with open(os.path.join(target, name), "wb") as out:
            out.write(data)
        written.append(name)
    return written


def write_static_instances(target: str, files: list[str]) -> list[str]:
    """Give a variable-only family one static file per named instance.

    A variable file measures at its default instance, and several Google Fonts builds
    default to Thin or ExtraLight, which would score the wrong weight. Measuring each
    named instance also gives the family a real weight ladder. The variable file stays
    in the set, so the family keeps credit for being variable.
    """
    paths = [os.path.join(target, name) for name in files]
    fonts = [TTFont(path, lazy=True) if not path.lower().endswith((".ttc", ".otc")) else None
             for path in paths]
    is_variable_only = bool(fonts) and all(font is not None and "fvar" in font for font in fonts)
    for font in fonts:
        if font is not None:
            font.close()
    if not is_variable_only:
        return []
    written = []
    for path in paths:
        source = TTFont(path)
        for instance in source["fvar"].instances:
            label = source["name"].getDebugName(instance.subfamilyNameID)
            font = instancer.instantiateVariableFont(TTFont(path), dict(instance.coordinates))
            for name_id, value in ((2, label), (17, label)):
                font["name"].setName(value, name_id, 3, 1, 0x409)
            if "wght" in instance.coordinates:
                font["OS/2"].usWeightClass = int(instance.coordinates["wght"])
            stem = os.path.basename(path).rsplit(".", 1)[0]
            name = re.sub(r"[^A-Za-z0-9._-]+", "_", f"{stem}-instance-{label}.ttf")
            font.save(os.path.join(target, name))
            font.close()
            written.append(name)
        source.close()
    return written


def write_webfont_files(faces: list[dict[str, str]], target: str) -> list[str]:
    written = []
    with tempfile.TemporaryDirectory() as scratch:
        for face in faces:
            source = os.path.join(scratch, os.path.basename(face["url"]))
            with open(source, "wb") as out:
                out.write(read_url(face["url"]))
            font = TTFont(source)
            font.flavor = None
            extension = ".otf" if "CFF " in font or "CFF2" in font else ".ttf"
            name = os.path.basename(face["url"]).rsplit(".", 1)[0] + extension
            font.save(os.path.join(target, name))
            font.close()
            written.append(name)
    return written


def fetch_one(key: str, entry: dict[str, Any], faces: list[dict[str, str]], cache: str,
              prefer: str, version_cache: dict[str, tuple[str, str]]) -> dict[str, Any]:
    row: dict[str, Any] = {
        "key": key, "name": entry["name"], "year": entry["year"], "license": entry.get("license"),
        "author": entry.get("author"), "website": entry.get("website"),
        "webfont_faces": faces, "source": "none", "files": [], "status": "fetched",
    }
    if entry.get("license") == "commercial":
        row["webfont_faces"] = []
        row["status"] = "skipped: commercial licence, no free file to measure"
        return row
    target = os.path.join(cache, key)
    if os.path.isdir(target):
        shutil.rmtree(target)
    os.makedirs(target)
    cask = CASKS.get(key) if prefer == "cask" else None
    cask_error = None
    if cask:
        token, pattern = cask
        try:
            archive, version = fetch_cask_archive(token, version_cache)
            row["files"] = write_cask_files(archive, pattern, target)
            if row["files"]:
                row["static_instances"] = write_static_instances(target, row["files"])
                row.update(source="cask", cask=token, version=version)
                return row
            cask_error = f"{token} held no matching font file"
        except (subprocess.CalledProcessError, OSError, zipfile.BadZipFile) as error:
            cask_error = f"{token}: {error}"
    if not faces:
        row["status"] = f"failed: {cask_error or 'no webfont listed in the catalogue'}"
        return row
    try:
        row["files"] = write_webfont_files(faces, target)
        row["source"] = "webfont"
        if cask_error:
            row["note"] = f"cask unavailable, used webfont ({cask_error})"
    except Exception as error:
        row["status"] = f"failed: {error}"
    return row


def git_blob_sha(data: bytes) -> str:
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def repo_shas(repo: str, commit: str) -> dict[str, str]:
    """Repo path -> git blob sha of every file in a GitHub repo at `commit`."""
    tree = json.loads(read_url(
        f"https://api.github.com/repos/{repo}/git/trees/{commit}?recursive=1"))
    if tree["truncated"]:
        raise SystemExit(f"{repo} tree at {commit} came back truncated")
    return {entry["path"]: entry["sha"] for entry in tree["tree"] if entry["type"] == "blob"}


def upstream_raw(row: dict[str, Any]) -> str:
    return f"https://raw.githubusercontent.com/{row['repo']}/{row['commit']}"


def read_pinned(url: str, expected: str) -> bytes:
    data = read_url(url)
    if git_blob_sha(data) != expected:
        raise ValueError(f"download does not match its pinned commit: {url}")
    return data


def fetch_extra(key: str, entry: dict[str, Any], cache: str) -> dict[str, Any]:
    """One EXTRA_FONTS row: the release's TrueType files for measuring, and its webfonts'
    weight, style and blob sha for serve_webfonts."""
    row: dict[str, Any] = {
        "key": key, "name": entry["name"], "year": entry["year"], "license": entry["license"],
        "author": entry["author"], "website": entry["website"], "extra": True,
        "repo": entry["repo"], "commit": entry["commit"], "version": entry["version"],
        "webfont_faces": [], "source": "none", "files": [], "status": "fetched",
    }
    target = os.path.join(cache, key)
    if os.path.isdir(target):
        shutil.rmtree(target)
    os.makedirs(target)
    try:
        shas = repo_shas(entry["repo"], entry["commit"])
        raw = upstream_raw(row)
        for path in sorted(path for path in shas if re.fullmatch(entry["fonts"], path)):
            name = os.path.basename(path)
            with open(os.path.join(target, name), "wb") as out:
                out.write(read_pinned(f"{raw}/{path}", shas[path]))
            row["files"].append(name)
        if not row["files"]:
            raise ValueError(f"no file in {entry['repo']} matches {entry['fonts']}")
        row["static_instances"] = write_static_instances(target, row["files"])
        for path in sorted(path for path in shas
                           if entry.get("webfonts") and re.fullmatch(entry["webfonts"], path)):
            font = TTFont(io.BytesIO(read_pinned(f"{raw}/{path}", shas[path])))
            row["webfont_faces"].append({
                "weight": str(font["OS/2"].usWeightClass),
                "style": "italic" if font["OS/2"].fsSelection & 1 else "normal",
                "url": f"{raw}/{path}", "sha": shas[path]})
            font.close()
        row["source"] = "upstream"
    except Exception as error:
        row["status"] = f"failed: {error}"
    return row


def fetch_extras(catalogue: dict[str, Any], cache: str, workers: int) -> list[dict[str, Any]]:
    listed = set(catalogue) | {entry["name"].lower() for entry in catalogue.values()}
    wanted = []
    for key, entry in EXTRA_FONTS.items():
        if key in listed or entry["name"].lower() in listed:
            print(f"  {key}: the catalogue lists it now, drop it from EXTRA_FONTS")
        else:
            wanted.append((key, entry))
    os.makedirs(cache, exist_ok=True)
    with ThreadPoolExecutor(workers) as pool:
        return list(pool.map(lambda item: fetch_extra(item[0], item[1], cache), wanted))


def webfont_problem(data: bytes, relative: str) -> str:
    """Why a file must not be served, or "" when it may."""
    if len(data) > MAX_SERVED_BYTES:
        return f"{len(data) / 2 ** 20:.2f} MiB is over the cap: {relative}"
    try:
        font = TTFont(io.BytesIO(data))
        flavor = font.flavor
        font["head"], font["cmap"], font.getGlyphOrder()
        font.close()
    except Exception as error:
        return f"not a usable font ({error}): {relative}"
    if flavor != "woff2":
        return f"not a woff2 file: {relative}"
    return ""


def face_origin(face: dict[str, str], row: dict[str, Any], commit: str,
                shas: dict[str, str]) -> tuple[str, str, str] | str:
    """(path beside the report, download url, expected blob sha), or why it is not served.

    A catalogue face is checked against the catalogue at `commit`; an EXTRA_FONTS face
    against its own repo at the commit its row records.
    """
    if row.get("extra"):
        prefix = upstream_raw(row) + "/"
        name = face["url"].rsplit("/", 1)[-1]
        if not (face["url"].startswith(prefix) and WEBFONT_NAME.fullmatch(name)
                and CATALOGUE_KEY.fullmatch(row["key"]) and face.get("sha")):
            return f"unexpected url: {face['url']}"
        return f"fonts/{row['key']}/{name}", face["url"], face["sha"]
    match = WEBFONT_URL.fullmatch(face["url"])
    if not match:
        return f"unexpected url: {face['url']}"
    relative = f"fonts/{match.group(1)}"
    repo_path = f"fonts/resources/{match.group(1)}"
    expected = shas.get(repo_path)
    if not expected:
        return f"not in the catalogue at {commit[:12]}: {relative}"
    return relative, f"{RAW}/{commit}/{repo_path}", expected


def serve_webfont(face: dict[str, str], origin: tuple[str, str, str] | str) -> str | None:
    """Put one webfont beside the report, as it is at the commit `origin` was read from.

    A file already on disk is reused only when its blob sha matches that commit's, so a
    font the catalogue replaced, or a corrupt file, is downloaded again.
    `file` is set only if the font is on disk.
    """
    face.pop("file", None)
    if isinstance(origin, str):
        print(f"  not served, {origin}")
        return None
    relative, url, expected = origin
    path = os.path.join(REPORT_DIR, relative)
    if os.path.exists(path):
        with open(path, "rb") as handle:
            kept = handle.read()
        if git_blob_sha(kept) == expected and not webfont_problem(kept, relative):
            face["file"] = relative
            return relative
        os.remove(path)
    try:
        data = read_url(url)
    except Exception as error:
        print(f"  not served, {relative}: {error}")
        return None
    if git_blob_sha(data) != expected:
        print(f"  not served, download does not match its pinned commit: {relative}")
        return None
    problem = webfont_problem(data, relative)
    if problem:
        print(f"  not served, {problem}")
        return None
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(f"{path}.part", "wb") as out:
        out.write(data)
    os.replace(f"{path}.part", path)
    face["file"] = relative
    return relative


def notice_entry(row: dict[str, Any]) -> tuple[str, str]:
    """(licence, copyright line) of a served font, from NOTICE or from its first served file."""
    if row["key"] in NOTICE:
        return NOTICE[row["key"]]
    first = next(face["file"] for face in row["webfont_faces"] if face.get("file"))
    font = TTFont(os.path.join(REPORT_DIR, first), lazy=True)
    copyright = " ".join((font["name"].getDebugName(0) or "").split())
    text = font["name"].getDebugName(13) or ""
    font.close()
    if "MIT License" in text or "Permission is hereby granted" in text:
        licence = "MIT"
    elif "Open Font License" in text or "OFL" in text:
        licence = "OFL"
    else:
        licence = {"SIL OFL": "OFL", "MIT": "MIT"}.get(row.get("license") or "", "")
    if not copyright or licence not in LICENCE_TEXTS:
        raise SystemExit(f"{row['key']}: no copyright line or unknown licence in {first}; "
                         f"check its licence and add it to NOTICE or WITHHELD")
    return licence, copyright


def write_notices(rows: list[dict[str, Any]]) -> str:
    """The copyright and licence of every served font, beside the fonts, as the OFL and MIT
    require of each copy, and the fonts withheld with the reason. Returns its report path."""
    entries, used = [], set()
    for row in rows:
        files = sorted(face["file"] for face in row["webfont_faces"] if face.get("file"))
        if not files:
            continue
        licence, copyright = notice_entry(row)
        used.add(licence)
        entries.append(f"{row['name']}\n  files: {', '.join(files)}\n"
                       f"  source: {row.get('website') or ''}\n"
                       f"  licence: {LICENCE_TEXTS[licence][0]}\n  {copyright}\n")
    parts = ["Fonts served with the noomz-themes font report, for its previews only. Each file "
             "is served as\nprogrammingfonts.org distributes it (Varcoda Mono: as its upstream "
             "repository does), unchanged\nby this report. Several are that site's subsets of the "
             "full release. Each is under its own\nlicence, given below; none declares a Reserved "
             "Font Name that a modified copy would break.\n", *entries]
    withheld = [f"  {row['name']}: {row['webfont_withheld']}" for row in rows
                if row.get("webfont_withheld")]
    if withheld:
        parts.append("Not served, for licence reasons (measured from the release, never "
                     "redistributed):\n" + "\n".join(withheld) + "\n")
    for licence in ("OFL", "MIT"):
        if licence in used:
            title, name = LICENCE_TEXTS[licence]
            with open(os.path.join(LICENCE_DIR, name)) as handle:
                parts.append(f"{'=' * 70}\n{title}, for every font above marked so, with the "
                             f"copyright line given there\n{'=' * 70}\n{handle.read()}")
    with open(os.path.join(REPORT_DIR, NOTICE_FILE), "w") as handle:
        handle.write("\n".join(parts))
    return NOTICE_FILE


def serve_webfonts(rows: list[dict[str, Any]], workers: int, commit: str) -> None:
    for row in rows:
        row.pop("webfont_withheld", None)
        if row["key"] in WITHHELD:
            row["webfont_withheld"] = WITHHELD[row["key"]]
            for face in row["webfont_faces"]:
                face.pop("file", None)
    faces = [(face, row) for row in rows for face in row["webfont_faces"]
             if not row.get("webfont_withheld")]
    shas = repo_shas("braver/programmingfonts", commit)
    with ThreadPoolExecutor(workers) as pool:
        served = {relative for relative in pool.map(
            lambda item: serve_webfont(item[0], face_origin(item[0], item[1], commit, shas)), faces)
                  if relative}
    served.add(write_notices(rows))
    # Whatever no face claims would still be published: a crashed run's .part, a dropped or
    # withheld font, and the folders they leave empty.
    size = 0
    for root, _dirs, names in os.walk(os.path.join(REPORT_DIR, "fonts"), topdown=False):
        for name in names:
            path = os.path.join(root, name)
            if os.path.relpath(path, REPORT_DIR) in served:
                size += os.path.getsize(path)
            else:
                os.remove(path)
        if root != os.path.join(REPORT_DIR, "fonts") and not os.listdir(root):
            os.rmdir(root)
    print(f"served {len(served)} of {len(faces)} webfonts, {size / 2 ** 20:.2f} MiB")


def fetch_manifest(args: argparse.Namespace) -> dict[str, Any]:
    commit = subprocess.run(["git", "ls-remote", REPO, "gh-pages"], check=True,
                            capture_output=True, text=True).stdout.split()[0]
    catalogue = json.loads(read_url(f"{RAW}/{commit}/fonts.json"))
    stylesheet = read_url(f"{RAW}/{commit}/fonts/stylesheet.css").decode()
    faces = webfont_faces(stylesheet)
    # A key names a cache directory that fetch_one deletes and recreates.
    unsafe = [key for key in catalogue if not CATALOGUE_KEY.fullmatch(key)]
    for key in unsafe:
        print(f"  skipped, unsafe catalogue key: {key!r}")
    selected = sorted(((key, entry) for key, entry in catalogue.items()
                       if key not in unsafe and entry["year"] > CUTOFF_YEAR),
                      key=lambda item: (item[1]["year"], item[0]))

    os.makedirs(args.cache, exist_ok=True)
    version_cache: dict[str, tuple[str, str]] = {}
    # One archive can serve several entries, so each cask downloads once, before any entry reads it.
    if args.prefer == "cask":
        tokens = sorted({CASKS[key][0] for key, entry in selected
                         if key in CASKS and entry.get("license") != "commercial"})

        def prefetch(token: str) -> None:
            try:
                fetch_cask_archive(token, version_cache)
            except subprocess.CalledProcessError as error:
                print(f"  cask {token} failed: {error.stderr.strip()[:200]}")
            except OSError as error:
                # no brew on this machine: fetch_one falls back to the catalogue webfont
                print(f"  cask {token} failed: {error}")

        with ThreadPoolExecutor(args.workers) as pool:
            list(pool.map(prefetch, tokens))

    with ThreadPoolExecutor(args.workers) as pool:
        rows = list(pool.map(
            lambda item: fetch_one(item[0], item[1], faces.get(item[0], []), args.cache,
                                   args.prefer, version_cache),
            selected))
    # A --prefer webfont run sizes the catalogue webfonts' bias, which extras do not have.
    if args.prefer == "cask":
        rows += fetch_extras(catalogue, args.cache, args.workers)

    for row in rows:
        print(f"{row['year']} {row['key']:<28} {row['source']:<8} {len(row['files']):>4} "
              f"{row['status'] if row['status'] != 'fetched' else ''}")
    return {
        "catalogue": {"url": SITE, "repo_commit": commit, "entries": len(catalogue),
                      "fetched": date.today().isoformat()},
        "cutoff_year": CUTOFF_YEAR,
        "cache": args.cache,
        "fonts": rows,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cache", default=".cache/recent-fonts")
    parser.add_argument("--manifest", default="docs/recent-fonts.json")
    parser.add_argument("--prefer", choices=["cask", "webfont"], default="cask",
                        help="webfont measures only the catalogue's files, to size their bias")
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--webfonts-only", action="store_true",
                        help="refresh docs/fonts from the existing manifest, measuring nothing")
    parser.add_argument("--extras-only", action="store_true",
                        help="refetch only the EXTRA_FONTS rows into the existing manifest")
    args = parser.parse_args()

    if args.webfonts_only or args.extras_only:
        with open(args.manifest) as handle:
            manifest = json.load(handle)
    if args.extras_only:
        commit = manifest["catalogue"]["repo_commit"]
        catalogue = json.loads(read_url(f"{RAW}/{commit}/fonts.json"))
        extras = fetch_extras(catalogue, args.cache, args.workers)
        for row in extras:
            print(f"{row['year']} {row['key']:<28} {row['source']:<8} {len(row['files']):>4} "
                  f"{row['status'] if row['status'] != 'fetched' else ''}")
        manifest["fonts"] = [row for row in manifest["fonts"] if not row.get("extra")] + extras
    elif not args.webfonts_only:
        manifest = fetch_manifest(args)
    # A --prefer webfont run only sizes a bias. The report never reads its manifest.
    if args.prefer == "cask":
        serve_webfonts(manifest["fonts"], args.workers, manifest["catalogue"]["repo_commit"])
    os.makedirs(os.path.dirname(args.manifest), exist_ok=True)
    with open(args.manifest, "w") as handle:
        json.dump(manifest, handle, indent=1, sort_keys=True)
        handle.write("\n")
    print(f"wrote {args.manifest}: {len(manifest['fonts'])} entries")


if __name__ == "__main__":
    main()
