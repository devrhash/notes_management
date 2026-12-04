"""Note text is Markdown (from the web app's editor). Push notifications need plain text."""
from __future__ import annotations

import html
import re

# The editor allows 20 000 characters of text; Markdown marks (**, #, - [ ]) make the stored text longer.
MAX_NOTE_MARKDOWN = 50_000

_RULES: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"<[^>]+>"), ""),  # <u>, <br> and other tags
    (re.compile(r"!\[([^\]]*)\]\([^)]*\)"), r"\1"),  # images: keep the alt text
    (re.compile(r"\[([^\]]+)\]\([^)]*\)"), r"\1"),  # links: keep the link text
    (re.compile(r"^\s{0,3}#{1,6}\s+", re.MULTILINE), ""),  # headings
    (re.compile(r"^\s{0,3}>\s?", re.MULTILINE), ""),  # quotes
    (re.compile(r"^(\s*)(?:[-*+]|\d+[.)])\s+\[[ xX]\]\s+", re.MULTILINE), r"\1"),  # checklist items
    (re.compile(r"^(\s*)(?:[-*+]|\d+[.)])\s+", re.MULTILINE), r"\1"),  # list items
    (re.compile(r"(\*\*|__)(.+?)\1"), r"\2"),  # bold
    (re.compile(r"(?<![\w*])([*_])(?!\s)(.+?)(?<!\s)\1(?![\w*])"), r"\2"),  # italic
    (re.compile(r"~~(.+?)~~"), r"\1"),  # strikethrough
    (re.compile(r"`([^`]+)`"), r"\1"),  # inline code
    (re.compile(r"^\s*(?:-{3,}|\*{3,}|_{3,})\s*$", re.MULTILINE), ""),  # horizontal rules
    (re.compile(r"\\([\\`*_{}\[\]()#+\-.!>~|])"), r"\1"),  # escaped characters
]


def plain_text(markdown: str) -> str:
    """Markdown → readable plain text, with one space between lines. Not for display of whole notes."""
    text = markdown
    for pattern, repl in _RULES:
        text = pattern.sub(repl, text)
    return " ".join(html.unescape(text).split())
