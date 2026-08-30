"""
CODE EXECUTION TOOL

Runs LLM-generated Python code safely:
- In an isolated temporary directory (no access to the real project files)
- In a separate subprocess (a crash/infinite loop doesn't affect the server)
- With a hard timeout (won't hang forever)

This is process-isolation + a timeout, not a full security sandbox — good
enough here because the code being run is generated from already-validated
research data (not arbitrary untrusted user input), but worth knowing the
distinction if you extend this project.

Expects the generated script to save a chart to 'chart_output.png' in its
working directory.
"""
import base64
import os
import subprocess
import sys
import tempfile


def run_python_code(code: str, timeout: int = 20) -> tuple[bool, str | None, str | None]:
    """
    Executes `code` in an isolated subprocess.
    Returns (success, image_base64_or_None, error_message_or_None).
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        script_path = os.path.join(tmpdir, "generated_chart.py")
        with open(script_path, "w", encoding="utf-8") as f:
            f.write(code)

        try:
            result = subprocess.run(
                [sys.executable, script_path],
                cwd=tmpdir,
                capture_output=True,
                text=True,
                timeout=timeout,
            )
        except subprocess.TimeoutExpired:
            return False, None, "Code execution timed out (possible infinite loop)."

        if result.returncode != 0:
            # Trim long tracebacks so they stay useful in logs/LLM feedback
            return False, None, result.stderr[-1500:]

        image_path = os.path.join(tmpdir, "chart_output.png")
        if not os.path.exists(image_path):
            return False, None, "Script ran successfully but did not produce 'chart_output.png'."

        with open(image_path, "rb") as f:
            image_b64 = base64.b64encode(f.read()).decode("utf-8")

        return True, image_b64, None
