"""Repository hygiene: keep private/local references and raw media out of docs."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PRIVATE_MARKERS = ("/Users/", "/Volumes/", "/home/", "PXL_", "smbdelete")


def _text_files():
    yield ROOT / "README.md"
    yield ROOT / "CHANGELOG.md"
    yield ROOT / "pyproject.toml"
    yield from sorted((ROOT / "projects").rglob("*.md"))
    yield from sorted((ROOT / "src").rglob("*.py"))


def test_docs_and_source_do_not_contain_private_paths():
    for path in _text_files():
        text = path.read_text(encoding="utf-8")
        for marker in PRIVATE_MARKERS:
            assert marker not in text, f"{path.relative_to(ROOT)} contains {marker!r}"


def test_changelog_records_v1_and_docs_stay_v1():
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    assert "## [V1]" in changelog
    docs = [ROOT / "README.md", *sorted((ROOT / "projects").rglob("*.md"))]
    for path in docs:
        text = path.read_text(encoding="utf-8")
        assert "V2" not in text, f"{path.relative_to(ROOT)} mentions V2"
    for path in (
        ROOT / "README.md",
        ROOT / "projects/motor_nuclear/baiqi/README.md",
        ROOT / "projects/motor_nuclear/baiqi/nameplate/README.md",
    ):
        assert "V1" in path.read_text(encoding="utf-8")


def test_raw_photo_and_video_extensions_are_gitignored():
    ignore = (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
    for pattern in ("*.jpg", "*.jpeg", "*.heic", "*.webp", "*.mov", "*.mp4"):
        assert pattern in ignore
