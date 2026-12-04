"""Pure rules for study questions: divide a note into parts, and keep only questions that the note supports."""
from __future__ import annotations

import hashlib
import re

from app.interfaces import GeneratedQuestion
from app.models import QuestionKind
from app.textformat import plain_text

MIN_NOTE_WORDS = 15  # a shorter note gives no useful questions
MIN_CHUNK_WORDS = 100  # a heading starts a new part only after this many words
MAX_CHUNK_WORDS = 400
MIN_EVIDENCE_CHARS = 8

_BLANK_LINES = re.compile(r"\n\s*\n")
_HEADING = re.compile(r"^\s{0,3}#{1,6}\s")
_SENTENCE_END = re.compile(r"(?<=[.!?।])\s+")  # "।" ends a sentence in Hindi
_BLANK = re.compile(r"_{2,}|\[\s*\.{0,3}\s*\]|\.{3,}")


def words(markdown: str) -> int:
    return len(plain_text(markdown).split())


def _split_long_block(block: str) -> list[str]:
    """A long paragraph (for example a voice transcript with no blank lines) is cut at sentence ends."""
    parts, current, count = [], [], 0
    for sentence in _SENTENCE_END.split(block.strip()):
        n = len(sentence.split())
        if current and count + n > MAX_CHUNK_WORDS:
            parts.append(" ".join(current))
            current, count = [], 0
        current.append(sentence)
        count += n
    if current:
        parts.append(" ".join(current))
    return parts


def split_note(markdown: str) -> list[str]:
    """Parts of about 100-400 words. Paragraphs stay whole; a heading starts a new part when the part is
    already long enough. The same text always gives the same parts, so unchanged parts keep their hash."""
    if words(markdown) < MIN_NOTE_WORDS:
        return []
    blocks: list[str] = []
    for block in _BLANK_LINES.split(markdown.strip()):
        if not block.strip():
            continue
        blocks.extend(_split_long_block(block) if words(block) > MAX_CHUNK_WORDS else [block.strip()])

    chunks: list[str] = []
    current: list[str] = []
    count = 0
    for block in blocks:
        n = words(block)
        new_section = _HEADING.match(block) and count >= MIN_CHUNK_WORDS
        if current and (new_section or count + n > MAX_CHUNK_WORDS):
            chunks.append("\n\n".join(current))
            current, count = [], 0
        current.append(block)
        count += n
    if current:
        last = "\n\n".join(current)
        # A short end goes with the part before it, when that does not make the part too long.
        if chunks and count < MIN_CHUNK_WORDS and words(chunks[-1]) + count <= MAX_CHUNK_WORDS * 1.25:
            chunks[-1] = f"{chunks[-1]}\n\n{last}"
        else:
            chunks.append(last)
    return chunks


def _norm(text: str) -> str:
    text = plain_text(text).lower()
    text = text.replace("“", '"').replace("”", '"').replace("‘", "'").replace("’", "'")
    text = re.sub(r"\s+", " ", text).strip()
    return text.strip(" .!?।,;:\"'")


def chunk_hash(text: str) -> str:
    """Format changes (bold, a new line) do not change the hash; only the words do."""
    return hashlib.sha256(_norm(text).encode()).hexdigest()


def valid_questions(generated: list[GeneratedQuestion], chunk: str, limit: int = 5) -> list[GeneratedQuestion]:
    """Keep a question only if its evidence sentence is really in this part of the note. This removes
    questions that the AI invented. Also remove empty, repeated and badly formed questions."""
    source = _norm(chunk)
    kept: list[GeneratedQuestion] = []
    seen: set[str] = set()
    for q in generated:
        kind = q.kind.strip().lower()
        prompt, answer, evidence = q.prompt.strip(), q.answer.strip(), q.evidence.strip()
        if kind not in (QuestionKind.QA, QuestionKind.CLOZE) or not prompt or not answer:
            continue
        ev = _norm(evidence)
        if len(ev) < MIN_EVIDENCE_CHARS or ev not in source:
            continue
        if kind == QuestionKind.CLOZE:
            prompt = _BLANK.sub("___", prompt)
            if "___" not in prompt:
                continue
        key = _norm(prompt)
        if key in seen:
            continue
        seen.add(key)
        kept.append(GeneratedQuestion(kind=kind, prompt=prompt[:1000], answer=answer[:1000], evidence=evidence[:2000]))
        if len(kept) == limit:
            break
    return kept
