#!/usr/bin/env python3
"""drive2.py OUT PROMPTS_JSON [claude flags...]: one stream-json process, one turn per prompt; prints session id and each result."""
import sys, json, subprocess, os, time
out_path, prompts, extra = sys.argv[1], json.loads(sys.argv[2]), sys.argv[3:]
here = os.path.dirname(os.path.abspath(__file__))
cfg = {"mcpServers": {"probe": {"command": "python3", "args": [os.path.join(here, "mcpsrv.py")], "env": {"PROBE_LOG": out_path + ".mcp"}}}}
env = {k: v for k, v in os.environ.items() if not (k.startswith("CLAUDE") or k.startswith("ANTHROPIC_"))}
env.update({"ENABLE_TOOL_SEARCH": "false", "CLAUDE_CODE_DISABLE_ADVISOR_TOOL": "1"})
env.update(json.loads(os.environ.get("PROBE_ENV", "{}")))
cmd = ["claude", "-p", "--input-format", "stream-json", "--output-format", "stream-json", "--verbose",
       "--tools", "", "--system-prompt", "You are a probe. Be brief.", "--strict-mcp-config",
       "--mcp-config", json.dumps(cfg), "--allowedTools", "mcp__probe__hold",
       "--disable-slash-commands", "--setting-sources", ""] + (extra if "--model" in extra else ["--model", "haiku"] + extra)
p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=open(out_path + ".err", "w"), text=True, env=env, cwd=here)
def say(text):
    p.stdin.write(json.dumps({"type": "user", "message": {"role": "user", "content": text}}) + "\n"); p.stdin.flush()
say(prompts.pop(0)); sid = None
with open(out_path, "w") as f:
    for line in p.stdout:
        f.write(line)
        try: m = json.loads(line)
        except Exception: continue
        sid = sid or m.get("session_id")
        if m.get("type") == "assistant":
            for b in m["message"]["content"]:
                if b.get("type") == "thinking": print("THINKING text=%d chars sig=%d: %s" % (len(b.get("thinking", "")), len(b.get("signature", "")), b.get("thinking", "")[:160].replace("\n", " ")))
            u = m["message"].get("usage") or {}
            print("USAGE in=%s cw=%s cr=%s model=%s" % (u.get("input_tokens"), u.get("cache_creation_input_tokens"), u.get("cache_read_input_tokens"), m["message"].get("model")))
        if m.get("type") == "result":
            print("RESULT[%s]: %s" % (m.get("subtype"), (m.get("result") or "")[:300].replace("\n", " ")))
            if prompts: say(prompts.pop(0))
            else: p.stdin.close()
print("SESSION", sid, "exit", p.wait())
err = open(out_path + ".err").read().strip()
if err: print("STDERR:", err[:400])
