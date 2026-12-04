"""Thin wrapper around bin/mcp_client.mjs (sabereen Eitaa bridge).

Calls one MCP tool by name with a JSON arguments object and prints the
result as JSON. The client refuses to run unless the upstream package has
been approved for execution: the user explicitly approved installing and
running sabereen/eitaa-mcp on 2026-12-05, so this wrapper sets
EITAA_MCP_APPROVED=1 for the child client only. No secret is ever passed
here: the bridge loads its own .env (phone, write mode, media root) from
the project directory.

Before every call the wrapper makes sure the EitaaBun backend is running
via bin/eitaabun.sh (start it if needed, wait for the loopback port).
"""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
CLIENT = os.path.join(HERE, "mcp_client.mjs")
SUPERVISOR = os.path.join(HERE, "eitaabun.sh")
DEFAULT_SERVER_COMMAND = "bash"
DEFAULT_SERVER_ARGS = ["/home/hatch/workspace/eitaa-mcp/scripts/eitaa.sh", "serve"]


def ensure_backend(timeout=60):
    """Start the EitaaBun backend if it is not already answering. No-op if up."""
    try:
        ok = subprocess.run([SUPERVISOR, "status"], capture_output=True,
                            text=True, timeout=10)
        if ok.returncode == 0:
            return
    except (subprocess.SubprocessError, OSError):
        pass
    started = subprocess.run([SUPERVISOR, "start"], capture_output=True,
                             text=True, timeout=timeout)
    if started.returncode != 0:
        raise RuntimeError(
            "EitaaBun backend is not running and could not be started: "
            + (started.stderr or started.stdout or "unknown error").strip())


def _child_env():
    env = dict(os.environ)
    env["EITAA_MCP_APPROVED"] = "1"
    return env


def _server(server_command, server_args):
    if not server_command:
        server_command = os.environ.get("EITAA_MCP_COMMAND", DEFAULT_SERVER_COMMAND)
    if not server_args:
        raw = os.environ.get("EITAA_MCP_ARGS", "")
        server_args = raw.split() if raw else list(DEFAULT_SERVER_ARGS)
    return server_command, server_args


def _error_text(result):
    """Extract the server's error text from an MCP error envelope."""
    if isinstance(result, dict):
        content = result.get("content")
        if isinstance(content, list) and content and isinstance(content[0], dict):
            return content[0].get("text", "") or "MCP tool reported an error"
    return "MCP tool reported an error"


def _unwrap(result):
    """MCP tools/call returns {content: [{type: 'text', text: '<json>'}]}.
    Return the parsed tool output dict when the text is JSON, else the
    raw envelope. Raises on isError with the server's error text."""
    if isinstance(result, dict) and result.get("isError"):
        content = result.get("content") or []
        text = content[0].get("text", "") if content else ""
        raise RuntimeError(text or "MCP tool reported an error")
    if isinstance(result, dict):
        content = result.get("content")
        if isinstance(content, list) and content and isinstance(content[0], dict):
            text = content[0].get("text", "")
            try:
                return json.loads(text)
            except (json.JSONDecodeError, TypeError):
                return {"raw": text}
    return result


def call_tool(tool, arguments, server_command=None, server_args=None, timeout=180):
    server_command, server_args = _server(server_command, server_args)
    ensure_backend()
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as tmp:
        json.dump(arguments, tmp)
        args_file = tmp.name
    cmd = [
        "node", CLIENT, "call-tool",
        "--name", tool,
        "--arguments-file", args_file,
        "--server-command", server_command,
    ]
    for arg in server_args:
        cmd += ["--server-args", arg]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True,
                              timeout=timeout, env=_child_env())
    finally:
        os.unlink(args_file)
    out = (proc.stdout or "").strip()
    if proc.returncode != 0:
        # The client prints the MCP result JSON on stdout even for tool
        # errors; surface the server's error text, not the raw envelope.
        if out:
            try:
                raise RuntimeError(_error_text(json.loads(out)))
            except json.JSONDecodeError:
                pass
        raise RuntimeError((proc.stderr or out or "MCP call failed").strip())
    try:
        return _unwrap(json.loads(out))
    except json.JSONDecodeError:
        return {"raw": out}


def list_tools(server_command=None, server_args=None, cursor=None):
    server_command, server_args = _server(server_command, server_args)
    ensure_backend()
    cmd = ["node", CLIENT, "list-tools", "--server-command", server_command]
    for arg in server_args:
        cmd += ["--server-args", arg]
    if cursor:
        cmd += ["--cursor", cursor]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=150,
                          env=_child_env())
    if proc.returncode != 0:
        raise RuntimeError((proc.stderr or proc.stdout or "list-tools failed").strip())
    return json.loads(proc.stdout)


def common_args(parser):
    parser.add_argument("--server-command", default=None,
                        help="Command that starts the MCP server (default: bash).")
    parser.add_argument("--server-args", action="append", default=[],
                        help="One argument for the server command. Repeat for more. "
                             "Default: /home/hatch/workspace/eitaa-mcp/scripts/eitaa.sh serve")
