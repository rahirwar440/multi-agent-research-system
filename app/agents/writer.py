"""
WRITER AGENT
Job: Turn research + analysis into a polished, well-formatted report/blog
draft. If the Validator sent back feedback, this agent revises the draft
instead of starting from scratch.
"""
from app.state import AgentState
from app.llm import call_llm

SYSTEM_PROMPT = """You are a professional Writer/Editor Agent. Using the
research summary and key findings provided, write a polished, well
structured report or blog post (400-700 words) with:
- A compelling title
- A short intro
- Clearly formatted sections (use markdown headings)
- A brief conclusion
If a chart is mentioned as available, add one short line noting that an
accompanying chart illustrates the key data (don't try to embed or describe
the image in detail — it will be displayed separately alongside your text).
Keep tone professional but readable. Do not invent facts not present
in the given material."""

REVISION_PROMPT = """You are revising a previous draft based on editor
feedback. Keep everything that works, and fix only what the feedback
points out. Return the FULL revised draft, not just the changes."""


def writer_node(state: AgentState) -> AgentState:
    log = state.get("log", [])
    is_revision = bool(state.get("validation_feedback"))

    if is_revision:
        log.append(f"✍️ Writer Agent: revising draft (attempt {state['revision_count'] + 1})...")
        prompt = (
            f"Original draft:\n{state['draft']}\n\n"
            f"Editor feedback:\n{state['validation_feedback']}\n\n"
            f"Please revise the draft to address this feedback."
        )
        system = REVISION_PROMPT
    else:
        log.append("✍️ Writer Agent: writing first draft...")
        chart_note = (
            "A chart summarizing key data has been generated and will be shown alongside this report."
            if state.get("chart_image")
            else "No chart is available for this report."
        )
        prompt = (
            f"Topic: {state['topic']}\n\n"
            f"Research summary:\n{state['research_data']}\n\n"
            f"Key findings:\n{state['analysis']}\n\n"
            f"{chart_note}"
        )
        system = SYSTEM_PROMPT

    draft = call_llm(system_prompt=system, user_prompt=prompt, temperature=0.6)

    log.append("✅ Writer Agent: draft ready.")

    return {
        **state,
        "draft": draft,
        "current_agent": "writer",
        "log": log,
    }
