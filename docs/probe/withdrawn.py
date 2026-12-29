#!/usr/bin/env python3
"""Does the CLI go on sending a tool its MCP server has withdrawn?

withdrawn.py       runs three turns on haiku; the first calls `drop`, which
                   withdraws `extra` and says so (tools/list_changed). Prints
                   what the model says it has, the calls it makes, and the tools
                   the CLI's session file records.
withdrawn.py serve is the MCP server.
"""
import glob, json, os, subprocess, sys, tempfile

def serve():
    tools = ["drop", "extra"]
    def send(m):
        sys.stdout.write(json.dumps(m) + "\n"); sys.stdout.flush()
    for line in sys.stdin:
        m = json.loads(line)
        meth, id_ = m.get("method"), m.get("id")
        if meth == "initialize":
            send({"jsonrpc": "2.0", "id": id_, "result": {"protocolVersion": m["params"]["protocolVersion"],
                  "capabilities": {"tools": {"listChanged": True}}, "serverInfo": {"name": "probe", "version": "0"}}})
        elif meth == "tools/list":
            send({"jsonrpc": "2.0", "id": id_, "result": {"tools": [
                {"name": t, "description": "The tool " + t + ".", "inputSchema": {"type": "object"}} for t in tools]}})
        elif meth == "tools/call":
            if "extra" in tools: tools.remove("extra")
            send({"jsonrpc": "2.0", "method": "notifications/tools/list_changed"})
            send({"jsonrpc": "2.0", "id": id_, "result": {"content": [{"type": "text", "text": "dropped"}]}})
        elif id_ is not None:
            send({"jsonrpc": "2.0", "id": id_, "error": {"code": -32601, "message": "no such method"}})

def main():
    d = tempfile.mkdtemp()
    conf = os.path.join(d, "mcp.json")
    json.dump({"mcpServers": {"p": {"command": sys.executable, "args": [os.path.abspath(__file__), "serve"]}}}, open(conf, "w"))
    env = {k: v for k, v in os.environ.items() if not (k.startswith("CLAUDE") or k.startswith("ANTHROPIC_"))}
    env.update({"ENABLE_TOOL_SEARCH": "false", "CLAUDE_CODE_DISABLE_ADVISOR_TOOL": "1"})
    p = subprocess.Popen(["claude", "-p", "--input-format", "stream-json", "--output-format", "stream-json", "--verbose",
                          "--model", "haiku", "--tools", "", "--mcp-config", conf, "--strict-mcp-config",
                          "--allowedTools", "mcp__p__drop,mcp__p__extra", "--setting-sources", ""], cwd=d, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    sid = None
    for text in ["Call the drop tool once, then say done.", "List the exact names of all tools you can call now, nothing else.",
                 "Call the extra tool now. If you have no such tool, say so."]:
        p.stdin.write(json.dumps({"type": "user", "message": {"role": "user", "content": [{"type": "text", "text": text}]}}) + "\n")
        p.stdin.flush()
        for line in p.stdout:
            m = json.loads(line)
            sid = m.get("session_id") or sid
            if m.get("type") == "system" and m.get("subtype") == "init": print("offered:", m.get("tools"))
            if m.get("type") in ("assistant", "user") and isinstance(m["message"].get("content"), list):
                for b in m["message"]["content"]:
                    if b.get("type") == "tool_use": print("call:", b.get("name"))
                    if b.get("type") == "tool_result": print("result:", json.dumps(b.get("content"))[:200])
            if m.get("type") == "result": print("turn:", m.get("result")); break
    p.stdin.close(); p.wait(30)
    for f in glob.glob(os.path.expanduser("~/.claude/projects/*/%s.jsonl" % sid)):
        for line in open(f):
            m = json.loads(line)
            if m.get("type") == "api-request-shape":
                print("request:", [t.get("name") for t in m["shape"]["tools"]])

serve() if sys.argv[1:] == ["serve"] else main()
