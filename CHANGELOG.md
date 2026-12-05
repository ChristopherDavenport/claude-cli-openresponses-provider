# Changelog

All user-visible changes to this library. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project
uses [Semantic Versioning](https://semver.org/); before v1.0.0 minor
versions may break the API.

## v0.0.1 - 2026-12-05

- Added: `Model`, an `openresponses.Streamer` that runs the user's
  installed `claude` CLI as the model. The request's tools are offered
  to the CLI through a loopback MCP bridge and run by the loop; the
  CLI's session is continued, cut or written from the request's
  history; compaction is the loop's. Experimental.
