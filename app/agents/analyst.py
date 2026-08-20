"""
ANALYST AGENT
Job: Take the researcher's raw summary and pull out concrete insights,
patterns, and structured takeaways (e.g. numbered key findings).
"""
from app.state import AgentState
from app.llm import call_llm

SYSTEM_PROMPT = """You are a Data Analyst Agent. You are given a research
summary. Extract the most important insights, trends, and patterns.
Output 4-6 clear, numbered "Key Findings" with brief explanations.
Where possible, highlight any numbers, comparisons, or notable shifts.
Be concise and analytical, not narrative."""


def analyst_node(state: AgentState) -> AgentState:
    log = state.get("log", [])
    log.append("📊 Analyst Agent: analyzing research data...")

    analysis = call_llm(
        system_prompt=SYSTEM_PROMPT,
        user_prompt=f"Topic: {state['topic']}\n\nResearch summary:\n{state['research_data']}",
    )

    log.append("✅ Analyst Agent: analysis complete.")

    return {
        **state,
        "analysis": analysis,
        "current_agent": "analyst",
        "log": log,
    }
