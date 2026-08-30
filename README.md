# Multi-Agent Research & Content Generation System

🔗 **Live demo:** https://multi-agent-research-system-1-frontent.onrender.com/
*(hosted on Render's free tier — the first request after a period of inactivity can take 30-50s while the service wakes up)*

A LangGraph-powered multi-agent workflow: given a single topic, five agents
collaborate autonomously to research, analyze, visualize, write, and validate
a report — with self-correction loops for both the code and the content.

## Architecture

```
User topic
    |
    v
[Researcher Agent] --> checks local memory (TF-IDF similarity) first
    |                       |
    |                found relevant? --> reuse (skip web search)
    |                       |
    |                  not found --> Tavily web search --> save to memory
    v
[Analyst Agent] --> extracts key findings/insights
    |
    v
[Coder Agent] --> writes & runs Python to chart key numeric findings
    |                (self-healing: retries once if the code errors out)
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

This is a **stateful graph**, not a linear chain — three points make it
"agentic" rather than a static pipeline:
1. The **Researcher** decides at runtime whether to trust its own memory or
   go fetch fresh data from the web (**Agentic RAG**).
2. The **Coder** writes and executes its own code, and self-corrects if it fails.
3. The **Validator** can send the workflow back to the Writer for revision.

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
    researcher.py   # checks memory, searches web, summarizes findings
    analyst.py       # extracts key insights
    coder.py          # writes & executes chart-generating Python code
    writer.py         # drafts / revises the report
    validator.py      # critiques draft, approves or requests revision
  tools/
    search_tool.py     # Tavily wrapper
    memory_tool.py      # TF-IDF vector memory (Agentic RAG)
    code_executor.py    # sandboxed subprocess execution for the Coder Agent
  state.py               # shared state schema (the "memory" between agents)
  graph.py                # LangGraph wiring (nodes + conditional edges)
  llm.py                  # Groq LLM client wrapper
  config.py                # env var loading
  main.py                  # FastAPI app
streamlit_app.py            # frontend
```

## Deployment (Render)

This project has two services — a FastAPI backend and a Streamlit frontend
— so you'll create **two** Render web services from the same GitHub repo.

### 1. Deploy the backend

1. Render Dashboard → **New +** → **Web Service** → connect this repo
2. Settings:
   - **Name:** `agent-workflow-backend` (or anything)
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
3. Environment → add:
   - `GROQ_API_KEY` = your key
   - `TAVILY_API_KEY` = your key
   - `PYTHON_VERSION` = `3.12.7` (important — without this, Render may pick
     a Python version that lacks precompiled wheels for scikit-learn/matplotlib,
     causing very slow from-source builds)
4. Create Web Service, wait for it to deploy, then copy its URL
   (something like `https://agent-workflow-backend.onrender.com`)

### 2. Deploy the frontend

1. Render Dashboard → **New +** → **Web Service** → same repo
2. Settings:
   - **Name:** `agent-workflow-frontend`
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `streamlit run streamlit_app.py --server.port $PORT --server.address 0.0.0.0`
3. Environment → add:
   - `BACKEND_URL` = the backend URL you copied in step 1
   - `PYTHON_VERSION` = `3.12.7`
4. Create Web Service

### Notes

- Render's free tier spins services down after inactivity — the first
  request after idling can take 30-50s while it wakes up.
- The local memory store (`memory_store.pkl`) resets whenever the free-tier
  backend restarts/redeploys, since the filesystem isn't persistent. Fine
  for demos; for persistence, swap it for a hosted DB later.
- `GROQ_API_KEY` / `TAVILY_API_KEY` must be set directly in Render's
  dashboard — they are never read from `.env` in production (that file
  isn't part of the repo).

## Possible Extensions (good for resume talking points)

- Swap Groq for OpenAI/Anthropic by editing `app/llm.py` only
- Swap the TF-IDF memory for a dedicated vector DB (Pinecone/Chroma/Qdrant)
  with dense embeddings for more accurate semantic retrieval
- Add LangSmith tracing for observability
- Add a persistent database (Postgres) so run history and memory survive
  restarts/redeploys on free-tier hosting
- Add authentication so this can be safely used by multiple people
