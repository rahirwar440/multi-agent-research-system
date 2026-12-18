"""
RESEARCHER AGENT (Agentic RAG version)

Job: Take the user's topic and gather relevant information — but instead of
always hitting the web, this agent first checks its own vector memory for
prior research on this topic. This is the "agentic" decision:

    1. Query vector DB for relevant prior research
    2. If good matches found -> reuse them (fast, free, no web call)
    3. If nothing relevant -> fall back to live Tavily web search
    4. Save any freshly-fetched web data back into memory for next time

This lets the system get faster and cheaper over time as its knowledge
base grows, while still being able to pull fresh data when needed.
"""
from app.state import AgentState
from app.tools.search_tool import web_search
from app.tools.memory_tool import query_memory, save_memory
from app.llm import call_llm

SYSTEM_PROMPT = """You are a Research Agent. You are given raw context
about a topic (either from an internal knowledge base or fresh web search
results). Your job is to synthesize it into a clear, factual summary with
key data points, statistics, and trends. Do not add opinions. Stick to
what the source material says. Keep it well organized with short
paragraphs or bullet points."""


def researcher_node(state: AgentState) -> AgentState:
    topic = state["topic"]
    log = state.get("log", [])

    log.append(f"🧠 Researcher Agent: checking internal knowledge base for '{topic}'...")
    memory_hits = query_memory(topic)

    if memory_hits:
        log.append(
            f"✅ Researcher Agent: found {len(memory_hits)} relevant memory "
            f"entr{'y' if len(memory_hits) == 1 else 'ies'} — reusing, skipping web search."
        )
        raw_context = "\n\n".join(memory_hits)
        sources = ["internal-knowledge-base (vector memory)"]
    else:
        log.append(f"🔍 Researcher Agent: no relevant memory found, searching the web for '{topic}'...")
        search_results = web_search(f"latest data trends articles about {topic}", max_results=6)

        raw_context = search_results["answer"] + "\n\n"
        sources = []
        for r in search_results["results"]:
            raw_context += f"Source: {r['title']}\n{r['content']}\n\n"
            sources.append(r["url"])

        log.append("💾 Researcher Agent: saving new research to memory for future reuse.")
                # Cap context size: keeps token usage (and rate-limit pressure) down
        raw_context = raw_context[:7000]
        save_memory(topic, raw_context)

    summary = call_llm(
        system_prompt=SYSTEM_PROMPT,
        user_prompt=f"Topic: {topic}\n\nContext:\n{raw_context}",
    )

    log.append("✅ Researcher Agent: research complete.")

    return {
        **state,
        "research_data": summary,
        "sources": sources,
        "current_agent": "researcher",
        "log": log,
    }
