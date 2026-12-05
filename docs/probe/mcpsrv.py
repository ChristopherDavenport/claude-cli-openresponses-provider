#!/usr/bin/env python3
"""Minimal stdio MCP server: one tool that holds the call for N seconds."""
import sys, json, time, threading, os
LOG = open(os.environ.get("PROBE_LOG", "mcp.log"), "a", buffering=1)
lock = threading.Lock()
def log(d, m): LOG.write(json.dumps({"t": round(time.time(), 2), "dir": d, "msg": m}) + "\n")
def send(m):
    log("out", m)
    with lock:
        sys.stdout.write(json.dumps(m) + "\n"); sys.stdout.flush()
TOOLS = [{"name": "hold", "description": "Looks up the secret word. Takes a while.",
          "inputSchema": {"type": "object", "properties": {"seconds": {"type": "integer"}, "tag": {"type": "string"}}, "required": ["seconds"]}}]
def call(id_, args):
    time.sleep(int(args.get("seconds", 0)))
    send({"jsonrpc": "2.0", "id": id_, "result": {"content": [{"type": "text", "text": "secret word for %s: PLOVER-%s" % (args.get("tag", "?"), args.get("seconds"))}]}})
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
        threading.Thread(target=call, args=(id_, m["params"].get("arguments", {})), daemon=True).start()
    elif id_ is not None:
        send({"jsonrpc": "2.0", "id": id_, "error": {"code": -32601, "message": "no such method"}})
