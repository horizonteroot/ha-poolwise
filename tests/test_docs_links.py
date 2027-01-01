"""The documentation has no broken internal link, anchor or image."""

from __future__ import annotations

from pathlib import Path
import re

import pytest

ROOT = Path(__file__).resolve().parent.parent
SKIPPED_DIRS = {".git", ".venv", "node_modules", ".pytest_cache", ".ruff_cache"}

MARKDOWN_LINK = re.compile(r"!?\[[^\]]*\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
HTML_LINK = re.compile(
    r"""<(?:img|a|source|video)\b[^>]*?\b(?:src|href)\s*=\s*["']([^"']+)["']""", re.I
)
REFERENCE_LINK = re.compile(r"^\s*\[[^\]]+\]:\s*(\S+)", re.M)
HEADING = re.compile(r"^#{1,6}\s+(.+?)\s*#*\s*$")
HTML_ANCHOR = re.compile(r"""<a\b[^>]*?\b(?:id|name)\s*=\s*["']([^"']+)["']""", re.I)
EXTERNAL = re.compile(r"^(?:[a-z][a-z0-9+.-]*:|//)", re.I)


def _documents() -> list[Path]:
    return sorted(
        path
        for path in ROOT.rglob("*.md")
        if not SKIPPED_DIRS.intersection(path.relative_to(ROOT).parts)
    )


def _prose(text: str) -> str:
    """The text without code: a link inside a code block is not a link."""
    kept: list[str] = []
    fence: str | None = None
    for line in text.split("\n"):
        stripped = line.lstrip()
        marker = stripped[:3]
        if fence is None and marker in ("```", "~~~"):
            fence = marker
            kept.append("")
        elif fence is not None:
            if stripped.startswith(fence):
                fence = None
            kept.append("")
        else:
            kept.append(re.sub(r"`[^`\n]*`", "", line))
    return "\n".join(kept)


def _slug(heading: str) -> str:
    """The anchor GitHub gives to a heading."""
    heading = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", heading)
    heading = re.sub(r"<[^>]+>", "", heading)
    heading = re.sub(r"[*`]", "", heading).strip().lower()
    heading = re.sub(r"[^\w\- ]", "", heading)
    return heading.replace(" ", "-")


def _anchors(path: Path) -> set[str]:
    anchors: set[str] = set()
    seen: dict[str, int] = {}
    text = path.read_text(encoding="utf-8")
    fence: str | None = None
    for line in text.split("\n"):
        marker = line.lstrip()[:3]
        if fence is None and marker in ("```", "~~~"):
            fence = marker
            continue
        if fence is not None:
            if line.lstrip().startswith(fence):
                fence = None
            continue
        match = HEADING.match(line)
        if not match:
            continue
        slug = _slug(match.group(1))
        count = seen.get(slug, 0)
        seen[slug] = count + 1
        anchors.add(slug if count == 0 else f"{slug}-{count}")
    anchors.update(HTML_ANCHOR.findall(_prose(text)))
    return anchors


def _targets(path: Path) -> list[str]:
    prose = _prose(path.read_text(encoding="utf-8"))
    found = MARKDOWN_LINK.findall(prose) + HTML_LINK.findall(prose)
    found += REFERENCE_LINK.findall(prose)
    return [target for target in found if not EXTERNAL.match(target)]


def _problems(path: Path, root: Path = ROOT) -> list[str]:
    problems: list[str] = []
    for target in _targets(path):
        file_part, _, anchor = target.partition("#")
        file_part = file_part.split("?", 1)[0]
        if file_part.startswith("/"):
            destination = root / file_part.lstrip("/")
        elif file_part:
            destination = path.parent / file_part
        else:
            destination = path
        if not destination.exists():
            problems.append(f"{target}: {file_part} does not exist")
            continue
        try:
            destination.resolve().relative_to(root.resolve())
        except ValueError:
            problems.append(f"{target}: points outside the repository")
            continue
        if (
            anchor
            and destination.suffix == ".md"
            and anchor not in _anchors(destination)
        ):
            problems.append(f"{target}: no heading gives the anchor #{anchor}")
    return problems


DOCUMENTS = _documents()


def test_documents_found() -> None:
    names = {path.relative_to(ROOT).as_posix() for path in DOCUMENTS}
    assert "README.md" in names
    assert "docs/safety.md" in names


@pytest.mark.parametrize(
    "path", DOCUMENTS, ids=[path.relative_to(ROOT).as_posix() for path in DOCUMENTS]
)
def test_internal_links_and_images(path: Path) -> None:
    assert not _problems(path), "\n".join(_problems(path))


def test_slug_follows_github() -> None:
    assert _slug("Filter and pump power") == "filter-and-pump-power"
    assert _slug("The AEMET key and the warning zone") == (
        "the-aemet-key-and-the-warning-zone"
    )
    assert _slug("What `pump running` should be") == "what-pump-running-should-be"
    assert _slug("1. Reference reading") == "1-reference-reading"
    assert _slug("pH / ORP: the loop") == "ph--orp-the-loop"


def test_broken_links_are_told(tmp_path: Path) -> None:
    """The check itself: a missing file, anchor or image is reported."""
    (tmp_path / "other.md").write_text("# Other\n\n## A section\n", encoding="utf-8")
    page = tmp_path / "page.md"
    page.write_text(
        "# Page\n\n"
        "[ok](other.md#a-section) [ok](#page) ![ok](other.md)\n"
        "[gone](missing.md) [bad](other.md#nothing) [bad](#nowhere)\n"
        '![gone](images/none.png) <img src="images/none2.png" alt="x">\n'
        "`[code](not-a-link.md)`\n\n```\n[code](neither.md)\n```\n",
        encoding="utf-8",
    )
    problems = _problems(page, tmp_path)
    assert len(problems) == 5, problems
