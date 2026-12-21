from __future__ import annotations

from dataclasses import asdict

from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from pydantic import Field, BaseModel

from .ask import ask as default_ask
from .ask import stream_ask as default_stream

class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=500)

def _sse(payload: dict) -> str:
    import json
    return f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"

def create_app(*, ask_fn=None, stream_fn=None) -> FastAPI:
    app = FastAPI(title="rag_lab ask")
    ask_fn = ask_fn or default_ask
    stream_fn = stream_fn or default_stream

    @app.post("/v1/ask")
    def ask_endpoint(req: AskRequest):
        return asdict(ask_fn(req.question))

    @app.post("/v1/ask/stream")
    def ask_stream(req: AskRequest) -> StreamingResponse:
        def events():
            for event in stream_fn(req.question):
                yield f"event: {event['event']}\n" + _sse(event['data'])

        return StreamingResponse(events(), media_type="text/event-stream")

    @app.get("/health")
    def health() -> dict:
        from .config import Settings
        settings = Settings()
        return {"ok": True, "has_key": bool(settings.api_key)}

    return app

app = create_app()
