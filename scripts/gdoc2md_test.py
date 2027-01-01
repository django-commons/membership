"""Tests for gdoc2md.py. Run with `just test`."""

from __future__ import annotations

import io

import pytest

import gdoc2md


def li(text: str) -> str:
    return f"<li><p><span>{text}</span></p></li>"


@pytest.fixture
def convert(monkeypatch, capsys):
    """Run the script on some clipboard HTML and return the markdown."""

    def run(html: str) -> str:
        monkeypatch.setattr("sys.stdin", io.StringIO(html))
        gdoc2md.main()
        return capsys.readouterr().out

    return run


@pytest.mark.parametrize(
    "private",
    [
        li("[private] secret"),
        li("[private] secret") + f"<ul>{li('secret child')}</ul>",
        li("[private] secret") + f"<ol>{li('secret one')}{li('secret two')}</ol>",
        li("[private] secret<br>secret second line"),
        li("[private] secret<br><br>secret after an empty line"),
        li("[private] secret<br>2. secret that looks like a list item"),
        li("[private] secret") + f"<ul>{li('secret child<br>secret second line')}</ul>",
    ],
)
@pytest.mark.parametrize("tag", ["ul", "ol"])
def test_private_items_are_removed(convert, tag, private):
    md = convert(f"<{tag}>{li('Before')}{private}{li('Next')}</{tag}><p>After</p>")
    assert "secret" not in md
    assert "private" not in md
    for public in ("Before", "Next", "After"):
        assert public in md


def test_content_after_private_item_is_kept(convert):
    """A private item at the end of a list doesn't hide what follows the list."""
    private = f"<ul>{li('Before')}{li('[private] secret')}</ul>"
    assert convert(f"{private}<p>After</p>") == "- Before\n\nAfter\n"
    assert convert(f"{private}<h2>Heading</h2>") == "- Before\n\n## Heading\n"
    assert "Numbered" in convert(f"{private}<ol>{li('Numbered')}</ol>")


def test_line_break_in_public_item_is_kept(convert):
    md = convert(f"<ul>{li('First<br>second')}{li('[private] secret')}</ul>")
    assert md == "- First\nsecond\n"
