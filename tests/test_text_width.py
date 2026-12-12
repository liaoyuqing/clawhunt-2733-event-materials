"""Text-width rules for the 2-6 character name rule.

Runs under pytest (`pytest tests -q`) and also standalone
(`python tests/test_text_width.py`), so the self-check can execute it without
adding pytest to the runtime requirements.

The rule counts user-perceived characters: combining marks, zero-width joiners
and variation selectors do not add to the count.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

from theme import name_length, name_ok, visible_len  # noqa: E402


def test_four_hanzi():
    assert visible_len("欧阳小明") == 4
    assert name_ok("欧阳小明")


def test_combining_accent_is_one_glyph():
    assert visible_len("A\u0301") == 1


def test_seven_visible_characters_rejected():
    assert visible_len("阿依古丽·艾山") == 7
    assert not name_ok("阿依古丽·艾山")


def test_six_hanzi_accepted():
    assert visible_len("阿布都热合曼") == 6
    assert name_ok("阿布都热合曼")


def test_variation_selector_emoji_is_one():
    assert visible_len("\u2764\ufe0f") == 1


def test_interpunct_counts_as_one_visible_character():
    assert visible_len("艾山·买买提") == 6
    assert name_ok("艾山·买买提")


def test_zero_width_space_is_invisible():
    assert visible_len("张\u200b伟") == 2


def main():
    failures = 0
    assertions = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                assertions += 1
            except AssertionError as exc:
                failures += 1
                print("FAIL %s: %s" % (name, exc))
    if failures:
        print("TEXT WIDTH FAILED (%d cases)" % failures)
        return 1
    print("TEXT WIDTH OK (%d cases)" % assertions)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
