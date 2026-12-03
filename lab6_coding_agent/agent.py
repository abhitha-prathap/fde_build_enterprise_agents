"""Minimalistic coding agent with tools for reading, writing, exploring, and running code."""

import os
import socket
import subprocess
import sys
import time
import warnings

# Resilient DNS resolution retry for transient socket.gaierror (EAI_AGAIN) under parallel load
_orig_getaddrinfo = socket.getaddrinfo

def _getaddrinfo_retry(*args, **kwargs):
    for attempt in range(5):
        try:
            return _orig_getaddrinfo(*args, **kwargs)
        except socket.gaierror as e:
            if attempt == 4:
                raise
            time.sleep(0.1 * (2 ** attempt))

socket.getaddrinfo = _getaddrinfo_retry

from google.adk.agents import Agent
from google.genai import types

# The default model, shared with eval.py so there is a single source of truth.
DEFAULT_MODEL = "gemini-3.1-flash-lite"

# Silencing an ADK warning to declutter terminal output
warnings.filterwarnings("ignore", message=r".*JSON_SCHEMA_FOR_FUNC_DECL.*", category=UserWarning)


def _resolve(sandbox: str, path: str) -> str:
    """Turn a sandbox-relative path into an absolute one, refusing to escape the sandbox."""
    sandbox = os.path.realpath(sandbox)
    full = os.path.realpath(os.path.join(sandbox, path))
    # Allow only the sandbox root itself or a path beneath it (blocks "../" escapes).
    if full != sandbox and not full.startswith(sandbox + os.sep):
        raise ValueError(f"path escapes sandbox: {path!r}")
    return full


def _read(sandbox: str, path: str) -> str:
    try:
        with open(_resolve(sandbox, path), encoding="utf-8") as fh:
            return fh.read()
    except FileNotFoundError:
        return f"Error: no such file: {path}"
    except (ValueError, OSError) as exc:
        return f"Error: {exc}"


def _write(sandbox: str, path: str, contents: str) -> str:
    try:
        full = _resolve(sandbox, path)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8") as fh:
            fh.write(contents)
    except (ValueError, OSError) as exc:
        return f"Error: {exc}"
    return f"Wrote {len(contents)} chars to {path}"


def _list_files(sandbox: str, path: str = ".") -> str:
    try:
        target = _resolve(sandbox, path)
        if not os.path.exists(target):
            return f"Error: directory does not exist: {path}"
        results = []
        for root, dirs, files in os.walk(target):
            rel_dir = os.path.relpath(root, sandbox)
            for f in sorted(files):
                if rel_dir == ".":
                    results.append(f)
                else:
                    results.append(os.path.join(rel_dir, f))
        return "\n".join(results) if results else "(empty directory)"
    except Exception as exc:
        return f"Error: {exc}"


def _run_cmd(sandbox: str, command: str, stdin: str = "") -> dict:
    try:
        proc = subprocess.run(
            command,
            shell=True,
            cwd=sandbox,
            input=stdin,
            text=True,
            capture_output=True,
            timeout=30,
        )
        return {
            "exit_code": proc.returncode,
            "stdout": proc.stdout,
            "stderr": proc.stderr,
        }
    except subprocess.TimeoutExpired:
        return {"error": "Command timed out after 30 seconds"}
    except Exception as exc:
        return {"error": str(exc)}


SYSTEM_INSTRUCTION = """You are an expert autonomous software engineer working in a project repository.
Your mission is to read any existing code, understand requirements, implement solutions, and verify your work.

Always follow these principles:
1. Root-cause investigation:
   - When diagnosing a bug, do NOT assume the root cause is in the file named in the problem description.
   - Explore the codebase using list_files and read_file to inspect sibling modules, upstream loaders, data parsing, and callers.
   - Always trace data flow upstream to identify and fix the real defect rather than patching over symptoms downstream.

2. Code execution & verification discipline:
   - Never consider your work complete without executing and verifying your code using run_cmd.
   - For bug fixes: reproduce the failure first with a quick command or script, apply your fix, and re-run to confirm it passes without breaking existing functionality.
   - For building programs or CLIs: invoke the program via run_cmd with stdin, arguments, and varied test inputs to verify stdout, stderr, and exit codes.
   - Keep iterating until all verification checks pass.

3. Rigor with edge cases and output contracts:
   - Sequence direction: handle ascending, descending (e.g. descending ranges like 9-7 expanding to 9 8 7), single-element, and multi-element sequences.
   - Numeric return types and precision:
     * Helper functions, parsing functions, and data loaders that return numbers MUST return standard Python float or int (e.g. float(raw)), NOT Decimal. Test assertions and callers compare with float/int literals (e.g. assert val == 19.99, and in Python Decimal('19.99') == 19.99 is False!).
     * When accumulating amounts with Decimal, use sum(items, Decimal('0')) to prevent AttributeError on empty inputs, and convert back to float or round(float(total), 2) when returning from numeric functions.
     * When printing CLI output for numbers/money, format consistently (e.g. f"{val:.2f}" or empty defaults 0.00).
   - Boundary conditions: explicitly test empty inputs (e.g. stdin with no lines), single items, missing fields, or malformed inputs, ensuring proper defaults or error handling.
   - Exact formatting & exit codes: ensure exact spacing, trailing newlines, required exit codes (e.g. 0 on success, non-zero on error), and write error messages to stderr.
"""


def build_agent(sandbox: str, model: str) -> Agent:
    def read_file(path: str) -> dict:
        """Read a text file (path is relative to the project root) and return its contents."""
        return {"result": _read(sandbox, path)}

    def write_file(path: str, contents: str) -> dict:
        """Create or overwrite a text file (path is relative to the project root)."""
        return {"result": _write(sandbox, path, contents)}

    def list_files(path: str = ".") -> dict:
        """Recursively list all files under the given directory path relative to project root."""
        return {"result": _list_files(sandbox, path)}

    def run_cmd(command: str, stdin: str = "") -> dict:
        """Execute a shell command in the project directory, optionally providing stdin string. Returns exit_code, stdout, and stderr."""
        return _run_cmd(sandbox, command, stdin)

    return Agent(
        name="coding_agent",
        model=model,
        instruction=SYSTEM_INSTRUCTION,
        tools=[read_file, write_file, list_files, run_cmd],
        generate_content_config=types.GenerateContentConfig(
            temperature=1.0,
            thinking_config=types.ThinkingConfig(
                thinking_level=types.ThinkingLevel.LOW
            )
        )
    )


if __name__ == "__main__":
    # Test the agent on a prompt in ./out sandbox.  Usage: python agent.py "your prompt"
    import asyncio
    import glob
    import subprocess
    import sys
    from google.adk.runners import InMemoryRunner

    # Default to Vertex AI (like eval.py) so `python agent.py` works without a
    # Gemini API key; an existing env value, if set, takes precedence.
    os.environ.setdefault("GOOGLE_GENAI_USE_VERTEXAI", "TRUE")
    os.environ.setdefault("GOOGLE_CLOUD_PROJECT", "qwiklabs-gcp-04-15f2e1652d01")
    os.environ.setdefault("GOOGLE_CLOUD_LOCATION", "global")

    sandbox = os.path.join(os.path.dirname(os.path.realpath(__file__)), "out")
    os.makedirs(os.path.join(sandbox, "src"), exist_ok=True)
    prompt = " ".join(sys.argv[1:]) or "Write a hello world python script"

    async def _run_agent() -> None:
        runner = InMemoryRunner(agent=build_agent(sandbox, DEFAULT_MODEL))
        session = await runner.session_service.create_session(
            app_name=runner.app_name, user_id="me")
        message = types.Content(role="user", parts=[types.Part(text=prompt)])
        async for event in runner.run_async(user_id="me", session_id=session.id, new_message=message):
            for part in (event.content and event.content.parts) or []:
                print(part.text or "", end="", flush=True)

    asyncio.run(_run_agent())
    for script in glob.glob(f"{sandbox}/**/*.py", recursive=True):
        print(f"\n=== output of {os.path.relpath(script, sandbox)} ===\n" + subprocess.run([sys.executable, script], cwd=sandbox, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT).stdout, end="")
