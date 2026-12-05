#!/usr/bin/env python3
"""Interrupt a held tool call via a stream-json control_request, then send another turn."""
import sys, json, subprocess, os, time, threading
out_path = "run_int.jsonl"
here = os.path.dirname(os.path.abspath(__file__))
cfg = {"mcpServers": {"probe": {"command": "python3", "args": [os.path.join(here, "mcpsrv.py")], "env": {"PROBE_LOG": out_path + ".mcp"}}}}
env = {k: v for k, v in os.environ.items() if not (k.startswith("CLAUDE") or k == "ANTHROPIC_API_KEY")}
cmd = ["claude", "-p", "--input-format", "stream-json", "--output-format", "stream-json", "--verbose",
       "--tools", "", "--system-prompt", "You are a probe. Be brief.", "--strict-mcp-config",
       "--mcp-config", json.dumps(cfg), "--allowedTools", "mcp__probe__hold",
       "--disable-slash-commands", "--no-session-persistence", "--model", "haiku", "--setting-sources", ""]
p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=open(out_path + ".err", "w"), text=True, env=env, cwd=here)
def put(o): p.stdin.write(json.dumps(o) + "\n"); p.stdin.flush()
def say(t): put({"type": "user", "message": {"role": "user", "content": t}})
say("Call the hold tool with seconds=60 tag=x and report the secret word.")
state = {"sent": False, "results": 0}
def interrupt():
    time.sleep(6); put({"type": "control_request", "request_id": "int-1", "request": {"subtype": "interrupt"}})
with open(out_path, "w") as f:
    for line in p.stdout:
        f.write(json.dumps({"t": round(time.time(), 2)}) + "\t" + line); f.flush()
        m = json.loads(line)
        if m.get("type") == "assistant" and not state["sent"] and any(b.get("type") == "tool_use" for b in m["message"]["content"]):
            state["sent"] = True; threading.Thread(target=interrupt, daemon=True).start()
        if m.get("type") == "result":
            state["results"] += 1
            if state["results"] == 1: say("What happened to that tool call, in one sentence? Do not call tools.")
            else: p.stdin.close()
print("exit", p.wait())
