#!/usr/bin/env python3
"""Drive `claude -p` over stream-json: send turns from argv, log every output line."""
import sys, json, subprocess, os, time
out_path, hold, extra = sys.argv[1], sys.argv[2], sys.argv[3:]
here = os.path.dirname(os.path.abspath(__file__))
cfg = {"mcpServers": {"probe": {"command": "python3", "args": [os.path.join(here, "mcpsrv.py")], "env": {"PROBE_LOG": out_path + ".mcp"}}}}
env = {k: v for k, v in os.environ.items() if not (k.startswith("CLAUDE") or k == "ANTHROPIC_API_KEY")}
env.update(json.loads(os.environ.get("PROBE_ENV", "{}")))
cmd = ["claude", "-p", "--input-format", "stream-json", "--output-format", "stream-json", "--verbose",
       "--tools", "", "--system-prompt", "You are a probe. Be brief.", "--strict-mcp-config",
       "--mcp-config", json.dumps(cfg), "--allowedTools", "mcp__probe__hold",
       "--disable-slash-commands", "--no-session-persistence"] + extra
p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=open(out_path + ".err", "w"), text=True, env=env, cwd=here)
turns = [os.environ["PROBE_PROMPT"]] if os.environ.get("PROBE_PROMPT") else [
    "First work out 17*23+41 step by step in your head. Then call the hold tool twice in parallel: seconds=%s tag=a and seconds=2 tag=b. Then tell me both secret words and the number." % hold,
    "What was the first secret word again? One word.",
]
def say(text):
    p.stdin.write(json.dumps({"type": "user", "message": {"role": "user", "content": text}}) + "\n"); p.stdin.flush()
say(turns.pop(0))
with open(out_path, "w") as f:
    for line in p.stdout:
        f.write(json.dumps({"t": round(time.time(), 2)}) + "\t" + line); f.flush()
        try: m = json.loads(line)
        except Exception: continue
        if m.get("type") == "result":
            if turns: say(turns.pop(0))
            else: p.stdin.close()
print("exit", p.wait())
