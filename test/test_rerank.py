from rag_lab.rerank import HttpReranker
from test.fakes import make_hit

class _BoomClient:
    def post(self, *args, **kwargs):
        raise TimeoutError("boom")


def test_http_reranker_falls_back_on_error() -> None:
    from rag_lab.rerank import HttpReranker

    hits = [make_hit("a"), make_hit("b")]
    reranker = HttpReranker(url="http://x", api_key="k", model="m", client=_BoomClient())

    assert reranker.rerank("q", hits, top_n=2) == hits[:2]

