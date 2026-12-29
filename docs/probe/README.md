# Probes

Scripts that drive `claude -p --input-format stream-json` directly, to
find out what a CLI version does. They spend the signed-in account's
usage. `mcpsrv.py` is a small MCP server whose tool holds a call for a
given time; the `drive*.py` scripts send turns and print the stream.
`iserror.py OUT FLAG PROMPT` runs one turn against `iserror_srv.py`, a
canned `bash` tool that sets `isError` on a non-zero exit when FLAG is
1, and prints each tool result as the CLI shows it. `withdrawn.py`
withdraws a tool between two turns and shows whether the model still has
it.
