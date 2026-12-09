# Delta — conversion

## ADDED Requirements

### Requirement: The converter CLIs tell the user when a newer release exists

`convert.py main()` and `post_convert.py main()` SHALL call `shared.update_check.register()`,
which, unless `T2N_UPDATE_CHECK=0`, runs `update_check.run()` at interpreter exit.

`run()` SHALL print exactly one line to stdout, as the last line of the output,

    textbook-to-note 有新版 {latest}（你現在是 {current}），對 AI 說『幫我更新轉檔工具』

when and only when the latest release is strictly newer than the installed version, compared as
integer tuples (`v0.10.0` > `0.9.9`).

- **Installed version:** the `version = "…"` line of the checkout's `pyproject.toml`, else the
  installed package metadata; none → nothing is checked or printed.
- **Latest release:** `tag_name` of `GET https://api.github.com/repos/drpwchen/textbook-to-note/releases/latest`,
  unauthenticated, header `User-Agent: textbook-to-note-update-check`, timeout `TIMEOUT_S` = 3 s.
- **At most once per `CHECK_INTERVAL_S` = 86,400 s:** the time of the last attempt and its answer
  are stored in `~/.cache/textbook-to-note/update_check.json` (`T2N_UPDATE_CACHE` overrides the
  path); within the interval the stored answer is used and no request is made. A failed attempt
  is stored too (keeping the previous answer).

#### Scenario: a newer release exists
- **GIVEN** the API answers `{"tag_name": "v99.0.0"}`
- **WHEN** `python converter/convert.py` runs
- **THEN** stdout is the output with the check off, followed by exactly the line above with
  latest `99.0.0`

#### Scenario: already the latest
- **GIVEN** the API answers the installed version
- **THEN** stdout is byte-identical to the output with the check off

#### Scenario: no network, rate limited or malformed (failure cases)
- **GIVEN** the URL is unreachable, or the API answers HTTP 403, or a body that is not JSON
- **THEN** stdout is byte-identical to the output with the check off, the run does not fail,
  and a second run within 24 h makes no request and does not wait

#### Scenario: kill switch
- **GIVEN** `T2N_UPDATE_CHECK=0`
- **THEN** stdout is byte-identical to the build before this change, no request is made and no
  cache file is created

#### Scenario: unwritable cache (failure case)
- **GIVEN** the cache path cannot be created
- **THEN** the run does not fail and the line is still printed when a newer release exists

#### Negative constraints
- MUST NOT send anything but that one GET (no version, path, book, machine or user data).
- MUST NOT require a GitHub account or token.
- MUST NOT pull, install or modify anything.
- MUST NOT raise out of `run()` or change any exit code.
- MUST NOT run from library functions — only the two CLIs' `main()`.
