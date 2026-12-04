"""Mind maps as plain arrow lines, so a person can read and edit them:

    A -> B
    B -> C
    C -> A, D        (a comma gives more than one target)
    E -> F -> G      (a chain)
    H                (a node with no links)

"→" works as well as "->". Cycles are allowed. frontend/src/features/mindmap/lib/parse.ts reads the same format.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from itertools import pairwise

MAX_LABEL = 80
MAX_EDGES = 200
MAX_NODES = 150
_ARROW = re.compile(r"\s*(?:->|→)\s*")


@dataclass
class MindMap:
    nodes: list[str] = field(default_factory=list)
    edges: list[tuple[str, str]] = field(default_factory=list)


def _label(raw: str) -> str:
    return re.sub(r"\s+", " ", raw).strip()[:MAX_LABEL]


def parse(text: str) -> MindMap:
    """Read arrow lines. Raise ValueError with the line number when a line is not correct."""
    result = MindMap()
    seen_nodes: set[str] = set()
    seen_edges: set[tuple[str, str]] = set()

    def add_node(name: str) -> None:
        if name not in seen_nodes:
            seen_nodes.add(name)
            result.nodes.append(name)

    for number, raw in enumerate(text.splitlines(), start=1):
        if not raw.strip():
            continue
        groups = [[_label(x) for x in part.split(",")] for part in _ARROW.split(raw.strip())]
        groups = [[x for x in g if x] for g in groups]
        if any(not g for g in groups):
            raise ValueError(f"Line {number}: a name is missing before or after an arrow")
        for g in groups:
            for name in g:
                add_node(name)
        for left, right in pairwise(groups):
            for a in left:
                for b in right:
                    if (a, b) not in seen_edges:
                        seen_edges.add((a, b))
                        result.edges.append((a, b))
    if len(result.edges) > MAX_EDGES:
        raise ValueError(f"The mind map has more than {MAX_EDGES} arrows")
    if len(result.nodes) > MAX_NODES:
        raise ValueError(f"The mind map has more than {MAX_NODES} names")
    return result


def _safe_label(raw: str) -> str:
    """A label from outside (the AI) must not hold the characters that the format uses."""
    return _label(raw.replace("->", "-").replace("→", "-").replace(",", ";"))


def to_text(edges: list[tuple[str, str]], nodes: list[str] | None = None) -> str:
    """Write edges back as arrow lines, one line for each source: "C -> A, D". Nodes with no links get a line."""
    targets: dict[str, list[str]] = {}
    for a, b in edges:
        a, b = _safe_label(a), _safe_label(b)
        if a and b and b not in targets.setdefault(a, []):
            targets[a].append(b)
    lines = [f"{a} -> {', '.join(bs)}" for a, bs in targets.items()]
    linked = set(targets) | {b for bs in targets.values() for b in bs}
    for n in nodes or []:
        if (name := _safe_label(n)) and name not in linked:
            linked.add(name)
            lines.append(name)
    return "\n".join(lines)


def normalise(text: str) -> str:
    """Check the text and write it in the standard form. Raise ValueError when it is not correct."""
    m = parse(text)
    return to_text(m.edges, m.nodes)
