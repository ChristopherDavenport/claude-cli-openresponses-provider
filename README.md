# claude-cli-openresponses-provider

An [Open Responses](https://github.com/ChristopherDavenport/openresponses)
model that is the user's own Claude Code. `claudecli.Model` is an
`openresponses.Streamer` that runs the installed `claude` command as a
child process and speaks its stream-json interface, so an agent loop
built on [agentturn](https://github.com/ChristopherDavenport/agentturn)
can use it like any other provider.

**Experimental.** It rests on behaviour of the `claude` command that is
partly undocumented, and on terms and billing that Anthropic can change.
Read [Terms](#terms) before you use it or ship it.

This project is not affiliated with, endorsed by or supported by
Anthropic.

## What it does

- **The loop keeps its tools.** The CLI is started with none of its
  built-in tools and one MCP server, a loopback bridge inside this
  process, that offers the request's tools. When the model calls one,
  the bridge holds the call, the response ends with the function call,
  the loop runs the tool under its own policy, and the next request's
  output releases the held call.
- **The loop keeps its record.** Each response carries what the model
  said and called, as with any provider. The CLI also keeps the model's
  context in a session of its own; the provider continues that session
  when the request does, cuts it at a fork, and writes the history as a
  CLI session file when nothing continues it (compaction, an edit, a
  session begun under another provider).
- **Its own records are stamped `claudecli`.** Every `claudecli.*` item
  (`session`, `rate_limit`, `compact_boundary`, `model_fallback`) and every reasoning item
  carries `openresponses-experimental.issuer: "claudecli"`
  (`claudecli.Issuer`). A thinking signature belongs to the CLI's own
  session and login, so only this provider replays it; another
  provider's adapter leaves it out. Reading back, the provider trusts
  only records stamped `claudecli`: thinking stamped by another issuer
  (the `anthropic` provider's too) and unstamped `claudecli.*` items are
  ignored.
- **The response names the model that answered.** When a model's
  safeguards refuse a request, the CLI asks again and then answers with
  another model for the rest of the session (seen on CLI 2.1.354;
  `testdata/refusal-fallback.jsonl`). Each response the other model
  answers has its name as `model` and a `claudecli.model_fallback` item.
  Its usage counts the refused requests too.
- **A failed call keeps its flag.** A `function_call_output` marked
  `openresponses-experimental.is_error` is answered as an MCP tool
  result with `isError` set, and the CLI gives it to the model as a
  tool result with `is_error` (seen on CLI 2.1.346 with
  `docs/probe/iserror.py`; the text is passed on unchanged). A session
  file written from a record carries the same flag. An unmarked output
  carries none, whatever its text says.
- **A late output is sent as a user message.** A tool call's output
  can come in two parts: one in the call's turn (marked
  `openresponses-experimental.interim`) and the result later, a second
  `function_call_output` for the same call marked
  `openresponses-experimental.late`. The CLI takes one result per call,
  so the provider calls `openresponses.Present` on each request: a late
  output that is not its call's only output is sent as a user message,
  from a presentation of its own the client handed back, else the
  client's offer, else the library's default frame (a line naming the
  call, task and status, a line saying the text is data and not from
  the user, and the text between `<<<late-result` and `late-result>>>`
  markers). The presentation is reported on the response
  (`openresponses-experimental.presentations`, `by: "claudecli"`, `of`:
  positions in the request's input), and the loop hands it back with
  later requests so the same text is sent again. A late output that is
  its call's only output answers the call as an ordinary output does.
  A malformed `offers` or `presentations` member is refused before the
  CLI starts. The `interim` and `late` members are not part of what the
  CLI is sent, nor of the fingerprints that match a request to its
  session. Needs openresponses v0.0.26.
- **An extension item no offer covers is refused.** An input item of a
  namespaced extension type (a type with a colon, such as
  `agenttool:event`) is not something the CLI can take. A loop sends
  one with an offer (`openresponses-experimental.offers`) or a
  presentation, which replaces it with a message; one that neither
  covers is refused with `claudecli_unsupported` naming
  `input[i].type`, `i` being its position in the request as sent,
  before any CLI process starts. Other providers' records (`openai.*`)
  and this provider's own are handled as before.
- **Compaction is the loop's.** The CLI's own is turned off.
- **A setting works or is refused by name.** Model, effort, thinking,
  instructions, output limit and JSON schema are applied; temperature,
  `tool_choice` other than auto and hosted tools return
  `claudecli_unsupported`.

## Use

```go
m, err := claudecli.New(claudecli.Options{})
if err != nil {
	return err
}
defer m.Close()
// m is an openresponses.Streamer; give it to the loop as the model.
```

The user installs Claude Code and signs in to it themselves (`claude`,
then `/login`, or `claude auth login`). This module cannot sign anyone
in and does not try: `Model.Login` reports what the CLI says of its own
login, so a host can show which account the usage goes to, and a turn
on a CLI with no login fails as `claudecli_login` with the command to
run. `Close` stops the CLI processes; call it on every way the host
ends.

## Terms

How this module is built, and why:

- **It runs Claude Code as Anthropic publishes it.** The `claude`
  binary is the one the user installed. The module does not bundle,
  patch or wrap a modified copy.
- **It never touches a credential.** It does not read, store, copy or
  send the user's login, token or key, and it offers no sign-in of its
  own. Every request to Anthropic is made by Claude Code.
- **It restricts no way of signing in.** Whatever the user's Claude
  Code would use from a shell (a Claude account, an API key, Amazon
  Bedrock, Google Cloud, Microsoft Foundry) is what it uses here. The
  CLI's sign-in variables pass through to it untouched. One gap: the
  CLI is started without the user's settings files, so that the model
  gets the host's tools and instructions alone, and a sign-in helper
  configured only there (`apiKeyHelper`) is not used.
- **One user, their own account.** There is no account switching or
  pooling, and nothing is done on behalf of another person.

Anthropic's rules are theirs to state and to change. Read
[Claude Code: legal and compliance](https://code.claude.com/docs/en/legal-and-compliance)
and the terms that apply to your account. Two points from those pages
matter to a host that ships this:

- Anthropic says it does not allow third-party developers to offer
  claude.ai login or rate limits for their products unless previously
  approved. This module offers no login; whether a product that makes
  use of a user's signed-in Claude Code falls under that sentence is
  Anthropic's call, not this project's. Ask Anthropic if you need a
  definite answer.
- Plan usage limits assume ordinary, individual use. Usage through this
  module counts against the signed-in account like any other use of
  `claude -p`, and Anthropic has said that may be billed differently in
  future.

Say that your product "runs Claude Code"; do not use the Claude Code or
Anthropic names as your product's or feature's name.

## What to know

- **The CLI adds context of its own.** About 900 tokens the host does
  not write reach the model: an identity line, an environment block
  naming the provider's private working directory, and a reminder that
  can include the account's email address.
- **Files.** State is kept under `Options.Dir` (a directory under the
  user's cache directory by default). The CLI files its sessions under
  `~/.claude/projects/`; both are pruned after seven days.
- **A CLI update can break it.** The cut (`--resume-session-at`), the
  control requests, the session file's rows and some environment
  variables are undocumented. Each has a fallback, and the provider
  refuses to answer if the CLI offers the model a tool that is not the
  request's.
- **A withdrawn tool lingers.** The CLI goes on sending the model a tool
  that a later request leaves out, though it read the shorter list
  (2.1.354, `docs/probe/withdrawn.py`). A call of it comes to
  your loop as any call does, but the model never reads the result: the
  CLI has answered that there is no such tool. So a loop should refuse a
  tool its request did not offer. The session goes on in a new process,
  without the tool, when it waits on no call.
- **A silent call has a limit of its own.** The CLI (seen on 2.1.358)
  gives up on a tool call whose server has sent nothing for about five
  minutes, as one that waits for an approval does, and tells the model
  that its outcome is unknown. The provider turns that limit off with
  `CLAUDE_CODE_MCP_TOOL_IDLE_TIMEOUT=0`, as the CLI's own message says
  to. A CLI that does not read the variable keeps its limit.
- **Tested against** `claude` 2.1.337. `docs/probe` holds the scripts
  that found the behaviour above; rerun them against a new CLI version.

## Development

```sh
make check    # gofmt, tidy, vet, staticcheck, govulncheck, race tests
```

The tests use a fake CLI and make no request. `live_test.go` drives the
real `claude` and spends the signed-in account's usage; it runs only
when `CLAUDECLI_LIVE` names a scratch directory.
