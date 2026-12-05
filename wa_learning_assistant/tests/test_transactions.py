"""The transaction rules of app/repositories/unit_of_work.py. The rule "no connection held during a slow call"
is checked by every fake slow service in conftest.py (SlowCall)."""
import re
from pathlib import Path

import pytest

from app.models import Topic, User, Word
from app.services import words

ROOT = Path(__file__).resolve().parent.parent


def test_a_block_commits_at_its_end_and_rolls_back_on_an_error(container):
    with container.unit_of_work() as uow:
        uow.users.add(User(id="u1", email="one@example.com"))
    with pytest.raises(RuntimeError), container.unit_of_work() as uow:
        uow.users.add(User(id="u2", email="two@example.com"))
        uow.flush()
        raise RuntimeError("boom")
    with container.unit_of_work() as uow:
        assert uow.users.get("u1") is not None and uow.users.get("u2") is None


def test_a_route_that_raises_saves_nothing(client, container):
    note_id = client.post("/api/notes", data={"text": "x"}).json()["id"]
    # The topic is made in the transaction, then the route fails: the rollback removes the new topic too.
    r = client.patch(f"/api/notes/{note_id}", json={"topic": "new/topic", "mind_map": "A ->"})
    assert r.status_code == 422
    assert client.get("/api/topics").json() == []


def test_end_transaction_gives_the_connection_back(container):
    engine = container.session_factory.kw["bind"]
    with container.unit_of_work() as uow:
        uow.users.all()
        assert engine.pool.checkedout() == 1
        uow.end_transaction()
        assert engine.pool.checkedout() == 0
    assert engine.pool.checkedout() == 0


def test_two_visits_at_the_same_time_both_count(container):
    with container.unit_of_work() as uow:
        uow.users.add(User(id="u1", email="one@example.com"))
        topic = uow.topics.add(Topic(user_id="u1", title="physics"))
        uow.flush()
        word = uow.words.add(Word(user_id="u1", topic_id=topic.id, term="lens", key="lens", visit_count=1))
        uow.flush()
        word_id = word.id
    with container.unit_of_work() as a, container.unit_of_work() as b:
        word_a, word_b = a.words.get(word_id), b.words.get(word_id)  # both read visit_count = 1
        words.visit(a, word_a)
        a.end_transaction()
        words.visit(b, word_b)  # its old value is 1, but the database adds 1 to 2
        b.end_transaction()
        assert word_b.visit_count == 3


def test_only_the_unit_of_work_commits():
    """Routes, services and jobs never commit: the UnitOfWork does it at the end of its with block."""
    allowed = ROOT / "app" / "repositories" / "unit_of_work.py"
    found = [f"{path.relative_to(ROOT)}:{n}"
             for folder in ("app", "scripts") for path in (ROOT / folder).rglob("*.py") if path != allowed
             for n, line in enumerate(path.read_text().splitlines(), 1) if re.search(r"\.commit\(\)", line)]
    assert found == [], f"Use the with block or uow.end_transaction(), not commit(): {found}"
