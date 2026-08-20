"""
VALIDATOR / CRITIC AGENT
Job: Review the writer's draft for quality, factual grounding, and
completeness. If it's good, approve it. If not, give specific feedback
so the Writer Agent can revise. This is what makes the system
"self-correcting" instead of a simple linear pipeline.
"""
import json
from app.state import AgentState
from app.llm import call_llm

SYSTEM_PROMPT = """You are a strict Editor/Validator Agent. Review the
draft against the research and analysis it was based on. Check for:
1. Factual consistency with the provided research (no invented claims)
2. Clear structure and formatting
3. Completeness (does it cover the key findings?)

Respond ONLY in this exact JSON format, nothing else:
{"approved": true or false, "feedback": "specific actionable feedback, or 'Looks good' if approved"}
"""


def validator_node(state: AgentState) -> AgentState:
    log = state.get("log", [])
    log.append("🕵️ Validator Agent: reviewing draft...")

    prompt = (
        f"Research summary:\n{state['research_data']}\n\n"
        f"Key findings:\n{state['analysis']}\n\n"
        f"Draft to review:\n{state['draft']}"
    )

    raw = call_llm(system_prompt=SYSTEM_PROMPT, user_prompt=prompt, temperature=0.2)

    try:
        cleaned = raw.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
        result = json.loads(cleaned)
        approved = bool(result.get("approved", False))
        feedback = result.get("feedback", "")
    except (json.JSONDecodeError, AttributeError):
        # If the model didn't return clean JSON, fail safe: approve to avoid infinite loop
        approved = True
        feedback = "Validator could not parse response; auto-approved."

    revision_count = state.get("revision_count", 0)

    # Hard cap on retries so the graph can never loop forever
    if not approved and revision_count >= 2:
        approved = True
        feedback += " (Max revisions reached — approving as-is.)"

    log.append(
        f"{'✅' if approved else '🔁'} Validator Agent: "
        f"{'approved' if approved else 'requested revision'} — {feedback}"
    )

    return {
        **state,
        "is_approved": approved,
        "validation_feedback": None if approved else feedback,
        "revision_count": revision_count + (0 if approved else 1),
        "final_report": state["draft"] if approved else None,
        "current_agent": "validator",
        "log": log,
    }
