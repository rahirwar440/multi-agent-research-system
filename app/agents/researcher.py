"""
RESEARCHER AGENT
Job: Take the user's topic, search the web via Tavily, and produce a
clean summary of findings + list of sources.
"""
from app.state import AgentState
from app.tools.search_tool import web_search
from app.llm import call_llm

SYSTEM_PROMPT = """You are a Research Agent. You are given raw web search
results about a topic. Your job is to synthesize them into a clear,
factual summary with key data points, statistics, and trends.
Do not add opinions. Stick to what the sources say. Keep it well organized
with short paragraphs or bullet points."""


def researcher_node(state: AgentState) -> AgentState:
    topic = state["topic"]
    log = state.get("log", [])
    log.append(f"🔍 Researcher Agent: searching the web for '{topic}'...")

    search_results = web_search(f"latest data trends articles about {topic}", max_results=6)

    raw_context = search_results["answer"] + "\n\n"
    sources = []
    for r in search_results["results"]:
        raw_context += f"Source: {r['title']}\n{r['content']}\n\n"
        sources.append(r["url"])

    summary = call_llm(
        system_prompt=SYSTEM_PROMPT,
        user_prompt=f"Topic: {topic}\n\nRaw search data:\n{raw_context}",
    )

    log.append("✅ Researcher Agent: research complete.")

    return {
        **state,
        "research_data": summary,
        "sources": sources,
        "current_agent": "researcher",
        "log": log,
    }
