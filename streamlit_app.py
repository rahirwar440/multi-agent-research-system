"""
Simple Streamlit chat-style interface.
Connects to the FastAPI backend's /run/stream endpoint and shows
live status of which agent is currently working.

Run with: streamlit run streamlit_app.py
(Make sure the FastAPI backend is running first: uvicorn app.main:app --reload)
"""
import json
import time
import requests
import streamlit as st

BACKEND_URL = "http://localhost:8080"

st.set_page_config(page_title="Multi-Agent Research System", page_icon="🤖", layout="centered")
st.title("🤖 Multi-Agent Research & Content Generator")
st.caption("Researcher → Analyst → Writer → Validator (LangGraph)")

topic = st.text_input("Enter a topic to research and write about:", placeholder="e.g. AI adoption in Indian fintech 2026")
run_button = st.button("🚀 Run Agents", type="primary", disabled=not topic)

status_box = st.empty()
log_box = st.empty()
result_box = st.empty()

MAX_ATTEMPTS = 2  # retry once if the connection drops (network hiccup, not a backend crash)

if run_button and topic:
    log_lines = []
    success = False

    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            # timeout=(connect_timeout, read_timeout). read_timeout=None means
            # "wait indefinitely between chunks" — safe here because the
            # backend sends keep-alive comments every ~8s, so we'll never
            # actually wait long silently.
            with requests.get(
                f"{BACKEND_URL}/run/stream",
                params={"topic": topic},
                stream=True,
                timeout=(10, None),
            ) as resp:
                for raw_line in resp.iter_lines(decode_unicode=True):
                    if not raw_line or not raw_line.startswith("data:"):
                        continue  # skips blank lines and ": keep-alive" comments
                    data_str = raw_line.removeprefix("data:").strip()
                    if not data_str or data_str == "{}":
                        continue

                    payload = json.loads(data_str)

                    if "error" in payload:
                        status_box.error(f"❌ Backend error: {payload['error']}")
                        success = True  # don't retry — this is a real backend error, not a dropped connection
                        break

                    node = payload.get("node", "")
                    status_box.info(f"🔄 Currently running: **{node}** agent...")

                    new_log = payload.get("log", [])
                    for line in new_log:
                        if line not in log_lines:
                            log_lines.append(line)

                    log_box.markdown("\n\n".join(f"- {l}" for l in log_lines))

                    if payload.get("final_report"):
                        status_box.success("✅ Workflow complete!")
                        result_box.markdown("## 📄 Final Report\n" + payload["final_report"])
                        sources = payload.get("sources") or []
                        if sources:
                            with st.expander("Sources used"):
                                for s in sources:
                                    st.write(s)
                        success = True

            break  # request completed (successfully or with a handled error) — no need to retry

        except requests.exceptions.ConnectionError:
            if attempt < MAX_ATTEMPTS:
                status_box.warning(f"⚠️ Connection dropped, retrying ({attempt}/{MAX_ATTEMPTS})...")
                time.sleep(1)
                continue
            status_box.error(
                "❌ Lost connection to the backend twice. Make sure the backend "
                "terminal (uvicorn) is still running, then try again."
            )
