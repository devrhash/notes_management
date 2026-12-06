"""Search in the text of one user's notes.

- Every word of the query must be in the note. Case is ignored, and part of a word matches ("lens" finds "lenses").
- "Words in quotes" must stand together, as a phrase.
- The database finds the notes that hold each word (LIKE, so the same code works on SQLite and Postgres). Python
  then checks the phrases in the plain text (a phrase can have a line break or Markdown marks in it), ranks the
  notes and makes the snippet: more matches first, a match in the title counts more, then the newest note."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from app.models import Note, User
from app.repositories import UnitOfWork
from app.services import topics
from app.textformat import plain_text

MAX_QUERY_CHARS = 200
MAX_TERMS = 8
CANDIDATES = 200  # the newest notes that match go to the ranking
SNIPPET_CHARS = 160
SNIPPET_BEFORE = 50  # text before the first match in the snippet
TITLE_CHARS = 60
TITLE_BONUS = 3  # a term in the title counts as this many extra matches


@dataclass(frozen=True)
class SearchHit:
    note: Note
    title: str
    snippet: str
    highlights: list[tuple[int, int]] = field(default_factory=list)  # (start, end) of each match in the snippet
    matches: int = 0


def parse_query(raw: str) -> list[str]:
    """Split the query into terms: words, and "phrases in quotes". Raise ValueError when nothing is left."""
    terms: list[str] = []
    for quoted, word in re.findall(r'"([^"]*)"|(\S+)', raw[:MAX_QUERY_CHARS]):
        term = " ".join((quoted or word).replace('"', " ").split())
        if term and term.lower() not in (t.lower() for t in terms):
            terms.append(term)
    if not terms:
        raise ValueError("Type a word to search for")
    return terms[:MAX_TERMS]


def _pattern(term: str) -> re.Pattern[str]:
    # The words of a phrase can have any space between them, also a line break.
    return re.compile(r"\s+".join(re.escape(w) for w in term.split(" ")), re.IGNORECASE)


def _title(markdown: str) -> str:
    first = next((line for line in (plain_text(x) for x in markdown.splitlines()) if line), "")
    if len(first) <= TITLE_CHARS:
        return first
    cut = first[:TITLE_CHARS]
    space = cut.rfind(" ")
    return (cut[:space] if space > TITLE_CHARS // 2 else cut).rstrip() + "…"


def _merge(spans: list[tuple[int, int]]) -> list[tuple[int, int]]:
    out: list[tuple[int, int]] = []
    for start, end in sorted(spans):
        if out and start <= out[-1][1]:
            out[-1] = (out[-1][0], max(out[-1][1], end))
        else:
            out.append((start, end))
    return out


def _snippet(text: str, patterns: list[re.Pattern[str]]) -> tuple[str, list[tuple[int, int]]]:
    """About SNIPPET_CHARS of the text around the first match, cut at spaces, with the matches in it."""
    firsts = [m.start() for p in patterns if (m := p.search(text))]
    start = max(0, min(firsts, default=0) - SNIPPET_BEFORE)
    if start > 0:
        space = text.find(" ", start)
        start = space + 1 if 0 <= space < start + 20 else start
    end = min(len(text), start + SNIPPET_CHARS)
    if end < len(text):
        space = text.rfind(" ", start, end)
        end = space if space > start + SNIPPET_CHARS // 2 else end
    prefix, suffix = ("…" if start > 0 else ""), ("…" if end < len(text) else "")
    body = text[start:end]
    spans = [(m.start() + len(prefix), m.end() + len(prefix)) for p in patterns for m in p.finditer(body)]
    return prefix + body + suffix, _merge(spans)


def _hit(note: Note, patterns: list[re.Pattern[str]]) -> tuple[int, SearchHit] | None:
    """None when a term is not in the plain text (a phrase with other words between its words)."""
    text, title = plain_text(note.text), _title(note.text)
    counts = [len(p.findall(text)) for p in patterns]
    if not all(counts):
        return None
    matches = sum(counts)
    score = matches + TITLE_BONUS * sum(1 for p in patterns if p.search(title))
    snippet, highlights = _snippet(text, patterns)
    return score, SearchHit(note=note, title=title, snippet=snippet, highlights=highlights, matches=matches)


def search(uow: UnitOfWork, user: User, query: str, topic_id: int | None = None, limit: int = 20) -> list[SearchHit]:
    """Your own notes that hold every term, the best first. topic_id: only that topic and the topics below it.
    Raise ValueError for an empty query."""
    terms = parse_query(query)
    topic_ids = None
    if topic_id is not None:
        topic = topics.get(uow, user.id, topic_id)
        if topic is None:
            return []
        topic_ids = topics.subtree_ids(topic)
    patterns = [_pattern(t) for t in terms]
    words = list(dict.fromkeys(w.lower() for t in terms for w in t.split(" ")))
    found = uow.notes.containing_all(user.id, words, topic_ids, CANDIDATES)
    ranked = [pair for n in found if (pair := _hit(n, patterns)) is not None]
    # sorted() keeps the order of equal scores, and the database gave the newest note first.
    ranked.sort(key=lambda pair: pair[0], reverse=True)
    return [hit for _score, hit in ranked[:limit]]
