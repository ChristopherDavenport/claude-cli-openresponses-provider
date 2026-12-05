# claude-cli-openresponses-provider

An `openresponses.Streamer` that runs the user's installed `claude`
CLI as the model. The package comment in `claudecli.go` is the design;
read it and `README.md` (the Terms section above all) before changing
code.

## Module

- Module path: `github.com/ChristopherDavenport/claude-cli-openresponses-provider`.
- Go 1.26 is the floor. One package, `claudecli`, at the root.
- It imports `openresponses`, `agentturn` (for the fold and session
  values a request's context carries) and the MCP Go SDK. It must not
  import a product (`dax`).

## Rules that keep it within Anthropic's terms

These are requirements, not style. A change that breaks one is refused.

- Run the `claude` binary the user installed, unmodified. Never bundle,
  download or patch it.
- Never read, store, log or forward a credential, token or login file
  of the CLI's. Never add a sign-in flow.
- Never remove or override a variable or flag the CLI signs in with
  (`ANTHROPIC_*`, the ones `signIn` in `proc.go` names). `Scrub` is for
  the host's own secrets only.
- No account switching, pooling or use on another person's behalf.
- Never make a request to Anthropic from this module; the CLI makes
  them all.
- A request field works or is refused by name
  (`claudecli_unsupported`); nothing is silently ignored.

## Siblings

- `../open-responses`: the model types this implements.
- `../agentturn`: the loop; this module reads `compact.IsFold` and
  `session.SessionIDFromContext` from a request's context.
- `../dax`: the first host.

Siblings depend on each other by published tag: no `replace`, no
`go.work`.

## Conventions

- `make check` is everything CI runs. On the maintainer's machine run
  one Go job at a time, `GOMAXPROCS=8 GOWORK=off GOFLAGS=-mod=readonly`,
  and targeted tests; CI runs the full check.
- Tests are offline, against the fake CLI in `claudecli_test.go`.
  `live_test.go` spends real usage and is skipped unless
  `CLAUDECLI_LIVE` is set; do not run it without being asked.
- A fact about the CLI that is not in its documentation gets a probe in
  `docs/probe`, a fallback in the code and a line in `README.md`.
- User-visible changes go under *Unreleased* in `CHANGELOG.md`. The
  maintainer merges and releases.
