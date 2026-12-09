# update-check

Tier 1 — 2026-12-09. Requested and specified by the maintainer (2026-12-09 task brief: "用程式
檢查，不要叫 LLM 自己去查"); converter work under his standing rule (output contract + validator,
no per-spec review rounds).

## Why

Users install with `git clone` — including the students of the 2027-01-17 course — and never look
at GitHub again. A fix that ships (0.9.0's BMJ two-column fix, for one) reaches nobody who does
not happen to pull. Telling an AI agent "go check GitHub for a new version" in a skill or the
README does not work reliably: it depends on the agent remembering to do it, on every run.

## What changes

`convert.py` and `post_convert.py` end their output with one line when GitHub has a newer
release than the installed one:

    textbook-to-note 有新版 0.9.1（你現在是 0.9.0），對 AI 說『幫我更新轉檔工具』

The check is code (`shared/update_check.py`), run at interpreter exit: at most one request a day
to GitHub's public `releases/latest` API (no login), 3 s timeout, cached timestamp in
`~/.cache/textbook-to-note/update_check.json`. `T2N_UPDATE_CHECK=0` turns it off. `AGENTS.md`,
`README.md` and `skills/textbook-to-md/SKILL.md` say how an agent updates the tool (pull,
reinstall dependencies, summarise `CHANGELOG.md` since the installed version).

## Not doing

- No auto-update: nothing is pulled or installed without the user asking.
- No telemetry: the only request is the GET of the releases API with a fixed User-Agent; no
  version, path, book or machine data is sent (the installed version is compared locally).
- Not a skill or README instruction for an agent to look up releases.
- Not checking on import or in library functions (`convert_pdf()` etc.) — only the two CLIs.
- No tags API fallback: a version tagged without a GitHub Release is not announced (every
  release in this repo goes through `gh_release.py ship`, which creates both).

## Risk

This is a default-ON behaviour that adds output, not a correction of wrong output; the repo rule
"new default-ON behaviour needs a corpus measurement" does not fit it, and the maintainer asked
for it on by default (users who do not know about a new version cannot opt in to hearing about
it). What could go wrong and what prevents it:

- A slow or hanging network delays exit: 3 s timeout, and a failed attempt is cached for 24 h
  (measured: non-routable address, whole run 3.49 s; second run no wait).
- A tool that parses stdout sees an extra line: only when a newer release exists, always the
  last line; `T2N_UPDATE_CHECK=0` removes it.
- An exception breaks the run: `run()` catches everything; an unwritable cache still prints.

## Measured (2026-12-09)

- `converter/test_update_check.py` (20 checks, the CLI run as a subprocess against a local fake
  API): newer release → output = original output + exactly the line; same version, offline
  (closed port), HTTP 403 and a malformed answer → output byte-identical; second run within
  24 h makes no request; `T2N_UPDATE_CHECK=0` → identical output, no request, no cache file.
- Byte-identity with the previous build: `git worktree add <dir> d69dd89` (main before this
  change), then `convert.py` (help) and a real conversion (Meng 2026, 20 pages) with
  `T2N_UPDATE_CHECK=0` on this branch vs that worktree, `cmp` on stdout and on the md: identical.
- Against the real API from the author's PC the answer was HTTP 403 (unauthenticated rate limit
  on that IP): nothing printed, attempt cached.

## Affected specs

- `openspec/specs/conversion/spec.md` — one requirement added.
