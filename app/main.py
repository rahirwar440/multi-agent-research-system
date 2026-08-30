"""
FastAPI backend.

Two ways to run the workflow:
1. POST /run          -> blocking call, returns final result as JSON
2. GET  /run/stream    -> Server-Sent Events (SSE), streams each agent's
                          status live as the graph executes. This powers
                          the "live agent status" UI requirement.
"""
import json
import queue
import threading
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from app.config import settings
from app.graph import agent_graph

app = FastAPI(title="Multi-Agent Research & Content System")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class RunRequest(BaseModel):
    topic: str


def initial_state(topic: str) -> dict:
    return {
        "topic": topic,
        "research_data": None,
        "sources": None,
        "analysis": None,
        "chart_image": None,
        "chart_code": None,
        "draft": None,
        "validation_feedback": None,
        "is_approved": None,
        "revision_count": 0,
        "final_report": None,
        "current_agent": None,
        "log": [],
    }


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/run")
def run_workflow(req: RunRequest):
    """Blocking: runs the full graph and returns the final state."""
    settings.validate()
    result = agent_graph.invoke(initial_state(req.topic))
    return {
        "final_report": result["final_report"],
        "sources": result["sources"],
        "revision_count": result["revision_count"],
        "chart_image": result.get("chart_image"),
        "log": result["log"],
    }


@app.get("/run/stream")
def run_workflow_stream(topic: str):
    """
    Streams live updates as Server-Sent Events (SSE).
    Each event is a JSON line: {"node": "...", "log": [...], ...}
    Frontend (Streamlit) reads this to show which agent is currently working.

    The graph runs in a background thread and pushes updates onto a queue.
    The generator polls that queue with a timeout and sends a lightweight
    ": keep-alive" comment whenever nothing has arrived for a few seconds
    (e.g. while an agent is mid-LLM-call). Without this, some networks /
    firewalls / antivirus software silently kill HTTP connections that go
    quiet for too long, which shows up as a client-side ConnectionError
    even though the server is still working fine.
    """
    settings.validate()

    def event_generator():
        state = initial_state(topic)
        updates: "queue.Queue" = queue.Queue()

        def run_graph():
            try:
                for step in agent_graph.stream(state):
                    updates.put(("step", step))
                updates.put(("finished", None))
            except Exception as e:
                updates.put(("error", str(e)))

        thread = threading.Thread(target=run_graph, daemon=True)
        thread.start()

        while True:
            try:
                kind, payload = updates.get(timeout=8)
            except queue.Empty:
                # Nothing new yet — send a comment line to keep the
                # connection alive. SSE comments start with ":" and are
                # ignored by the client's event parser.
                yield ": keep-alive\n\n"
                continue

            if kind == "step":
                node_name = list(payload.keys())[0]
                node_state = payload[node_name]
                data = {
                    "node": node_name,
                    "log": node_state.get("log", []),
                    "is_approved": node_state.get("is_approved"),
                    "final_report": node_state.get("final_report"),
                    "sources": node_state.get("sources"),
                    "chart_image": node_state.get("chart_image"),
                }
                yield f"data: {json.dumps(data)}\n\n"
            elif kind == "error":
                yield f"data: {json.dumps({'error': payload})}\n\n"
                break
            else:  # finished
                break

        yield "event: done\ndata: {}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "Connection": "keep-alive",
        },
    )
