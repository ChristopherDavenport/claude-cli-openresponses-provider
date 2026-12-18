#!/usr/bin/env python3
"""Stdio MCP server with one canned `bash` tool. PROBE_FLAG=1 sets isError on a non-zero exit."""
import sys, json, os, time
LOG = open(os.environ.get("PROBE_LOG", "mcp.log"), "a", buffering=1)
FLAG = os.environ.get("PROBE_FLAG") == "1"
def log(d, m): LOG.write(json.dumps({"t": round(time.time(), 2), "dir": d, "msg": m}) + "\n")
def send(m):
    log("out", m); sys.stdout.write(json.dumps(m) + "\n"); sys.stdout.flush()
TOOLS = [{"name": "bash", "description": "Run a bash command in the project directory and return its combined output. A non-zero exit status is reported as a last line [exit N].",
          "inputSchema": {"type": "object", "properties": {"command": {"type": "string"}}, "required": ["command"]}}]
CASES = [  # (substring of the command, output, failed)
    ("grep", "[exit 1]", True),
    ("diff", "3c3\n< timeout = 30\n---\n> timeout = 45\n[exit 1]", True),
    ("go test", "--- FAIL: TestParse (0.00s)\n    parse_test.go:14: Parse(\"a,b,,c\") = 3 fields, want 4\nFAIL\nFAIL\texample.com/parse\t0.004s\n[exit 1]", True),
    ("make", "gofmt -l .\ngo vet ./...\nok", False),
    ("ls", "a.conf\nb.conf\nparse.go\nparse_test.go\nsrc", False),
]
def run(cmd):
    for key, out, failed in CASES:
        if key in cmd: return out, failed
    return "bash: command not available in this probe\n[exit 127]", True
for line in sys.stdin:
    line = line.strip()
    if not line: continue
    m = json.loads(line); log("in", m)
    meth, id_ = m.get("method"), m.get("id")
    if meth == "initialize":
        send({"jsonrpc": "2.0", "id": id_, "result": {"protocolVersion": m["params"]["protocolVersion"], "capabilities": {"tools": {}}, "serverInfo": {"name": "probe", "version": "0"}}})
    elif meth == "tools/list":
        send({"jsonrpc": "2.0", "id": id_, "result": {"tools": TOOLS}})
    elif meth == "tools/call":
        out, failed = run(m["params"].get("arguments", {}).get("command", ""))
        res = {"content": [{"type": "text", "text": out}]}
        if failed and FLAG: res["isError"] = True
        send({"jsonrpc": "2.0", "id": id_, "result": res})
    elif id_ is not None:
        send({"jsonrpc": "2.0", "id": id_, "error": {"code": -32601, "message": "no such method"}})
