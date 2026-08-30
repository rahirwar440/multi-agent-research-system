"""
CODER AGENT

Job: Take the Analyst's key findings and write a short Python script
(matplotlib) that visualizes the most important numeric data points as a
chart. The script is actually executed (see app/tools/code_executor.py) —
this agent doesn't just generate code, it runs it and checks the result.

Self-healing loop: if the generated code fails to run, the agent feeds the
error back to the LLM and asks for a corrected version, retrying once.
This mirrors the Validator's self-correction pattern but for code instead
of prose.
"""
from app.state import AgentState
from app.llm import call_llm
from app.tools.code_executor import run_python_code

SYSTEM_PROMPT = """You are a Data Visualization Coder Agent. You are given
an analyst's key findings about a topic. Write a short, self-contained
Python script that creates ONE clear chart (bar or line, whichever fits
better) summarizing the most important 3-6 numeric data points explicitly
mentioned in the findings.

Rules:
- Only use numbers that are actually stated in the findings. Never invent data.
- Use matplotlib with the 'Agg' backend (matplotlib.use('Agg') at the top,
  before importing pyplot) since this runs headless.
- Save the chart to a file named exactly 'chart_output.png' in the current
  directory, then exit.
- Do not read or write any other files. Do not access the network. Do not
  use input().
- Return ONLY the raw Python code. No explanation, no markdown code fences.
"""

FIX_PROMPT_TEMPLATE = """Your previous script failed with this error:

{error}

Original script:
{code}

Fix the script so it runs successfully and still follows all the original
rules (matplotlib Agg backend, save to 'chart_output.png', use only real
numbers from the findings). Return ONLY the corrected raw Python code."""


def _clean_code(raw: str) -> str:
    return raw.strip().removeprefix("```python").removeprefix("```").removesuffix("```").strip()


def coder_node(state: AgentState) -> AgentState:
    log = state.get("log", [])
    log.append("🧑‍💻 Coder Agent: writing a chart script from the analysis...")

    code = _clean_code(
        call_llm(system_prompt=SYSTEM_PROMPT, user_prompt=f"Findings:\n{state['analysis']}", temperature=0.2)
    )
    success, image_b64, error = run_python_code(code)

    if not success:
        log.append(f"⚠️ Coder Agent: chart script failed ({error}) — retrying with a fix...")
        fix_prompt = FIX_PROMPT_TEMPLATE.format(error=error, code=code)
        code = _clean_code(call_llm(system_prompt=SYSTEM_PROMPT, user_prompt=fix_prompt, temperature=0.2))
        success, image_b64, error = run_python_code(code)

    if success:
        log.append("✅ Coder Agent: chart generated successfully.")
    else:
        log.append(f"❌ Coder Agent: chart generation failed after retry ({error}). Continuing without a chart.")

    return {
        **state,
        "chart_image": image_b64,
        "chart_code": code,
        "current_agent": "coder",
        "log": log,
    }
