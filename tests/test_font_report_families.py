import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location(
    "font_report", os.path.join(HERE, "..", "scripts", "font-report.py"))
fr = importlib.util.module_from_spec(spec)
sys.modules["font_report"] = fr
spec.loader.exec_module(fr)

CACHE = "/cache/recent-fonts/"


def face(family, subfamily, path, fingerprint, italic=False):
    return {"family": family, "subfamily": subfamily, "path": path, "index": 0,
            "is_italic": italic, "weight_class": 400, "design_fingerprint": fingerprint,
            "design_signature": None, "vertical": {"ascii_coverage": 1.0}}


def test_styles_named_as_another_family_join_their_download():
    # Commit Mono 1.143: the installed copy plus the release's hinted uprights share the name
    # "CommitMono"; the hinted italics are named "CommitMonoV143". All are one design.
    records = [
        face("CommitMono", "Regular", "/fonts/CommitMono-400-Regular.otf", "a"),
        face("CommitMono", "Italic", "/fonts/CommitMono-400-Italic.otf", "b", italic=True),
        face("CommitMono", "400 Regular", CACHE + "commit-mono/hinted-400-Regular.ttf", "c"),
        face("CommitMonoV143", "400 Italic", CACHE + "commit-mono/hinted-400-Italic.ttf", "d", italic=True),
    ]
    families = fr.build_families(records, CACHE)
    assert len(families) == 1
    fr.attach_recent(families, {"cache": CACHE, "fonts": [{"key": "commit-mono", "name": "Commit Mono"}]})
    family = families[0]
    assert family.installed and len(family.faces) == 2
    assert family.representative["path"] == "/fonts/CommitMono-400-Regular.otf"


def test_separate_downloads_stay_separate():
    records = [
        face("Alpha Mono", "Regular", CACHE + "alpha/alpha.ttf", "a"),
        face("Beta Mono", "Regular", CACHE + "beta/beta.ttf", "b"),
    ]
    assert len(fr.build_families(records, CACHE)) == 2
