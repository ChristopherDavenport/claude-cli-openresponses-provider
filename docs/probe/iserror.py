#!/usr/bin/env python3
"""iserror.py OUT FLAG PROMPT: one claude -p turn on haiku against iserror_srv.py; prints calls, results as the CLI shows them, and the answer."""
import sys, json, subprocess, os
out_path, flag, prompt = sys.argv[1], sys.argv[2], sys.argv[3]
here = os.path.dirname(os.path.abspath(__file__))
cfg = {"mcpServers": {"probe": {"command": "python3", "args": [os.path.join(here, "iserror_srv.py")], "env": {"PROBE_LOG": out_path + ".mcp", "PROBE_FLAG": flag}}}}
env = {k: v for k, v in os.environ.items() if not (k.startswith("CLAUDE") or k.startswith("ANTHROPIC_"))}
env.update({"ENABLE_TOOL_SEARCH": "false", "CLAUDE_CODE_DISABLE_ADVISOR_TOOL": "1"})
cmd = ["claude", "-p", "--input-format", "stream-json", "--output-format", "stream-json", "--verbose",
       "--tools", "", "--system-prompt", "You are a coding agent working in the user's project. Keep replies short.",
       "--strict-mcp-config", "--mcp-config", json.dumps(cfg), "--allowedTools", "mcp__probe__bash",
       "--disable-slash-commands", "--setting-sources", "", "--max-turns", "6", "--model", "haiku"]
p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=open(out_path + ".err", "w"), text=True, env=env, cwd=here)
p.stdin.write(json.dumps({"type": "user", "message": {"role": "user", "content": prompt}}) + "\n"); p.stdin.flush()
with open(out_path, "w") as f:
    for line in p.stdout:
        f.write(line)
        try: m = json.loads(line)
        except Exception: continue
        if m.get("type") in ("assistant", "user"):
            c = m["message"].get("content")
            for b in c if isinstance(c, list) else []:
                if b.get("type") == "tool_use": print("  CALL  ", json.dumps(b.get("input")))
                if b.get("type") == "tool_result": print("  RESULT is_error=%s content=%s" % (b.get("is_error"), json.dumps(b.get("content"))[:200]))
                if b.get("type") == "text" and m["type"] == "assistant": print("  TEXT  ", b["text"].replace("\n", " | ")[:500])
        if m.get("type") == "result":
            print("  END   [%s] turns=%s" % (m.get("subtype"), m.get("num_turns")))
            p.stdin.close()
p.wait()
err = open(out_path + ".err").read().strip()
if err: print("  STDERR:", err[:300])
