# Multi-Agent Research & Content Generation System

A LangGraph-powered multi-agent workflow: given a single topic, four agents
collaborate autonomously to research, analyze, write, and validate a report —
with a self-correction loop that sends bad drafts back for revision.

## Architecture

```
User topic
    |
    v
[Researcher Agent] --> checks vector memory (Chroma) first
    |                       |
    |                found relevant? --> reuse (skip web search)
    |                       |
    |                  not found --> Tavily web search --> save to memory
    v
[Analyst Agent] --> extracts key findings/insights
    |
    v
[Writer Agent] --> drafts a formatted report
    |
    v
[Validator Agent] --> checks quality & factual grounding
    |
    +--> if approved --> END (final report)
    |
    +--> if rejected --> back to Writer Agent (max 2 retries)
```

This is a **stateful graph**, not a linear chain — two points make it "agentic"
rather than a static pipeline:
1. The **Researcher** decides at runtime whether to trust its own memory or
   go fetch fresh data from the web (**Agentic RAG**).
2. The **Validator** can send the workflow back to the Writer for revision.

## Tech Stack

- **Orchestration:** LangGraph
- **LLM:** Groq (free tier)
- **Web Search:** Tavily API
- **Vector Memory:** scikit-learn (TF-IDF + cosine similarity) — lightweight, no compiled dependencies, swappable for Chroma/Pinecone later
- **Backend:** FastAPI (with Server-Sent Events streaming)
- **Frontend:** Streamlit

## Setup

1. Clone/download this project and `cd` into it.

2. Create a virtual environment and install dependencies:
   ```bash
   python -m venv venv
   source venv/bin/activate   # Windows: venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. Copy `.env.example` to `.env` and fill in your keys:
   ```bash
   cp .env.example .env
   ```
   - Get a free Groq key: https://console.groq.com/keys
   - Get a free Tavily key: https://tavily.com

4. Run the backend:
   ```bash
   uvicorn app.main:app --reload
   ```

5. In a **second terminal**, run the frontend:
   ```bash
   streamlit run streamlit_app.py
   ```

6. Open the Streamlit URL (usually `http://localhost:8501`), enter a topic,
   and watch the agents work in real time.

## API Endpoints

- `POST /run` — runs the full workflow, returns final JSON result
- `GET /run/stream?topic=...` — streams live agent progress via SSE
- `GET /health` — health check

## Project Structure

```
app/
  agents/
    researcher.py   # searches web, summarizes findings
    analyst.py       # extracts key insights
    writer.py        # drafts / revises the report
    validator.py     # critiques draft, approves or requests revision
  tools/
    search_tool.py   # Tavily wrapper
    memory_tool.py   # Chroma vector memory (Agentic RAG)
  state.py            # shared state schema (the "memory" between agents)
  graph.py             # LangGraph wiring (nodes + conditional edges)
  llm.py               # Groq LLM client wrapper
  config.py            # env var loading
  main.py              # FastAPI app
streamlit_app.py        # frontend
```

## Possible Extensions (good for resume talking points)

- Swap Groq for OpenAI/Anthropic by editing `app/llm.py` only
- Add a vector DB (Pinecone/Chroma) as a "memory" tool the Researcher checks
  before falling back to live web search (Agentic RAG)
- Add LangSmith tracing for observability
- Add a Coder Agent that generates Python analysis scripts from the data
- Persist run history to a database
