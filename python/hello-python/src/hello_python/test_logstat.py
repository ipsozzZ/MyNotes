# from pathlib import Path
from hello_python.logstat import clean, extract_level


def test_clean_skips_blank_and_comment() -> None:
    raw = ["\n", "# comment\n", "2026-11-03 INFO ok\n"]
    assert list(clean(iter(raw))) == ["2026-11-03 INFO ok"]


def test_extract_level() -> None:
    lines = iter(["2026-11-03 WARN disk\n", "2026-11-03 ERROR crash\n"])
    assert list(extract_level(lines)) == ["WARN", "ERROR"]
