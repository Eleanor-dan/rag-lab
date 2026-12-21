from fastapi.testclient import TestClient

from rag_lab.api import create_app
from rag_lab.ask import Answer
from rag_lab.citations import Citation


def _fake_ask(question: str) -> Answer:
    return Answer(
        answer="答 [1]",
        citations=[Citation(n=1, source="a.md", heading="h", content_hash="c", score=0.9, line_start=3)],
        timings={"retrieve_ms": 1, "generate_ms": 2, "total_ms": 3},
    )


def test_ask_endpoint() -> None:
    client = TestClient(create_app(ask_fn=_fake_ask))
    resp = client.post("/v1/ask", json={"question": "q"})

    assert resp.status_code == 200
    assert resp.json()["citations"][0]["line_start"] == 3


def test_question_too_long() -> None:
    client = TestClient(create_app(ask_fn=_fake_ask))
    resp = client.post("/v1/ask", json={"question": "x" * 501})

    assert resp.status_code == 422


def test_health_does_not_call_llm() -> None:
    client = TestClient(create_app(ask_fn=_fake_ask))
    assert client.get("/health").json()["ok"] is True


def test_stream_emits_citations_first() -> None:
    def fake_stream(question: str):
        yield {"event": "citations", "data": []}
        yield {"event": "token", "data": {"text": "答"}}
        yield {"event": "done", "data": {}}

    client = TestClient(create_app(ask_fn=_fake_ask, stream_fn=fake_stream))
    body = client.post("/v1/ask/stream", json={"question": "q"}).text

    assert body.index("event: citations") < body.index("event: token")