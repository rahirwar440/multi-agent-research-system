"""
FastAPI backend.

Two ways to run the workflow:
1. POST /run          -> blocking call, returns final result as JSON
2. GET  /run/stream    -> Server-Sent Events (SSE), streams each agent's
                          status live as the graph executes. This powers
                          the "live agent status" UI requirement.
"""
import json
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
        "log": result["log"],
    }


@app.get("/run/stream")
def run_workflow_stream(topic: str):
    """
    Streams live updates as Server-Sent Events (SSE).
    Each event is a JSON line: {"node": "...", "log": [...], ...}
    Frontend (Streamlit) reads this to show which agent is currently working.
    """
    settings.validate()

    def event_generator():
        state = initial_state(topic)
        for step in agent_graph.stream(state):
            # `step` is a dict like {"researcher": {...updated state...}}
            node_name = list(step.keys())[0]
            node_state = step[node_name]
            payload = {
                "node": node_name,
                "log": node_state.get("log", []),
                "is_approved": node_state.get("is_approved"),
                "final_report": node_state.get("final_report"),
                "sources": node_state.get("sources"),
            }
            yield f"data: {json.dumps(payload)}\n\n"
        yield "event: done\ndata: {}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")
