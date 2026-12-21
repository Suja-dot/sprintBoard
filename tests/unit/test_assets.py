"""정적 파일 판 번호 (9차 고침, DESIGN B9 '정적 파일 판 주소')."""

import re

from src.assets import VERSION_LENGTH, asset_version


def _static(tmp_path):
    (tmp_path / "css").mkdir()
    (tmp_path / "css" / "a.css").write_text("a {}", encoding="utf-8")
    (tmp_path / "js").mkdir()
    (tmp_path / "js" / "b.js").write_text("export {};", encoding="utf-8")
    return tmp_path


def test_same_content_same_version_and_shape(tmp_path):
    static = _static(tmp_path)
    first = asset_version(static)
    assert first == asset_version(static)
    assert re.fullmatch(rf"[0-9a-f]{{{VERSION_LENGTH}}}", first)


def test_changed_file_changes_version(tmp_path):
    static = _static(tmp_path)
    before = asset_version(static)
    (static / "css" / "a.css").write_text("a { color: red; }", encoding="utf-8")
    assert asset_version(static) != before


def test_new_or_renamed_file_changes_version(tmp_path):
    static = _static(tmp_path)
    before = asset_version(static)
    (static / "img.svg").write_text("<svg/>", encoding="utf-8")
    added = asset_version(static)
    assert added != before
    (static / "img.svg").rename(static / "other.svg")
    assert asset_version(static) not in (before, added)
