# Changelog

All user-visible changes to this library. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project
uses [Semantic Versioning](https://semver.org/); before v1.0.0 minor
versions may break the API.

## v0.0.12 - 2027-01-01

- Fixed: a tool call that waited more than about five minutes, for the
  person's approval or for a tool that says nothing as it runs, was given
  up on by the CLI ("sent no response or progress for 310s; aborting").
  The model was told that its outcome was unknown, while the call still
  waited and could run later. The CLI's limit on a silent call
  (`CLAUDE_CODE_MCP_TOOL_IDLE_TIMEOUT`) is now off, as its limit on a
  whole call was already a day.

## v0.0.11 - 2026-12-31

- Fixed: after a compaction the model could take the provider's private
  working directory for its own and run its commands there. A request
  with no instructions, as a fold's summary request is, was given no
  system prompt, so nothing said that the CLI's environment block is not
  the session's. It is now given that note, and a fold's note also says
  to leave the block and the CLI's reminders out of the summary, which
  had carried them on as part of the conversation. The prompt of a
  request with instructions is unchanged. A session whose instructions
  are taken away now takes the note in the process it has, where the
  process was started again.

## v0.0.10 - 2026-12-29

- Fixed: a session broke for good when a request left out a tool an
  earlier one had. The CLI goes on sending the model such a tool, and the
  provider took it for a foreign one: every later request failed with
  `claudecli_tools`. The session now goes on, in a new process without
  the tool. In dax this struck after a workspace was made or closed.

## v0.0.9 - 2026-12-28

- Dependencies: agentturn and agentturn/session v0.0.68, up from v0.0.45;
  openresponses v0.0.28, up from v0.0.27.

## v0.0.8 - 2026-12-24

- When the CLI asks another model because the session's refused, the
  response names the model that answered, where it named the one asked,
  and each response that model answers carries a
  `claudecli.model_fallback` item: `model`, `original_model`,
  `requested_model`, and the `trigger`, `scope` and `category` the CLI
  gives. Thinking after such an item is not replayed to the model asked
  for, whose signature it does not carry.

## v0.0.7 - 2026-12-18

- A function call output marked `openresponses-experimental.is_error`
  reaches the CLI as an MCP tool result with `isError` set, which the
  CLI hands the model as the tool result's `is_error`, and a session
  file written from a record carries `is_error` on that result. The
  text is unchanged. Before, no tool result carried the flag. Requires
  openresponses v0.0.27, which adds the member.

## v0.0.6 - 2026-12-17

- An input item of a namespaced extension type (`agenttool:event`, a
  type with a colon) that no offer or presentation covers is refused
  with `claudecli_unsupported` naming `input[i].type`, where it was
  skipped, so the model never saw it. Records of other providers and
  this provider's own are unchanged.

## v0.0.5 - 2026-12-17

- A late output (`openresponses-experimental.late`) that is not its
  call's only output is sent to the CLI as a user message, framed by
  the client's offer, a presentation handed back, or the default frame
  of `openresponses.Present`, and reported on the response as
  `openresponses-experimental.presentations` (`by: "claudecli"`). The
  live CLI session goes on when the framed message is all that is new.
  Requires openresponses v0.0.26, which adds late outputs and
  presentations.

## v0.0.4 - 2026-12-12

- Behaviour change: reasoning is stamped with issuer `claudecli`
  (the new `claudecli.Issuer`), not `anthropic`, and every
  `claudecli.*` transcript item (`session`, `rate_limit`,
  `compact_boundary`) carries `openresponses-experimental.issuer:
  "claudecli"`. Reading back, only thinking and `claudecli.session`
  items stamped `claudecli` are used; records written by earlier
  versions are not (their thinking is dropped from a rebuilt CLI
  session, and their session items no longer point at a session to
  resume).

## v0.0.3 - 2026-12-05

- Dependencies: agentsession v0.0.38 to v0.0.43 and agenttool v0.0.30
  to v0.0.32, both indirect. No entry changes from the bump alone.

## v0.0.2 - 2026-12-05

- Added: `Model.Login`, which asks the CLI how it is signed in
  (`claude auth status`) without a request to a model: signed in or
  not, by what, served by whom and on which plan. It reads nothing
  that names the account.
- Fixed: a CLI with no login ended a turn as a server error, which a
  loop retries. It is now `claudecli_login`, an error the user fixes,
  and it names `claude auth login`.
- Fixed: with `CLAUDE_CONFIG_DIR` set, the CLI's session files were
  looked for under `~/.claude`, so the check of the tools the CLI sent
  was skipped and a resume, a fork or a written history did not find
  its file.

## v0.0.1 - 2026-12-05

- Added: `Model`, an `openresponses.Streamer` that runs the user's
  installed `claude` CLI as the model. The request's tools are offered
  to the CLI through a loopback MCP bridge and run by the loop; the
  CLI's session is continued, cut or written from the request's
  history; compaction is the loop's. Experimental.
