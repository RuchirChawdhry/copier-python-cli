# CLI contract

Use the same interface for people and automation. Every starter application subcommand and the root configuration actions accept shared output options.

| Flag | Effect |
| --- | --- |
| --json | One compact JSON document |
| --jsonl | One record per line; an empty list emits nothing |
| --quiet | Suppress progress and console diagnostics, retain results and errors |
| --verbose | Debug console logs for business commands, verbose diagnostic notes |

JSON and JSONL are mutually exclusive; quiet and verbose are mutually exclusive. Machine output is UTF-8 with trailing newlines, no ANSI formatting or progress. Results go to stdout; logs, progress and errors go to stderr. Help remains textual.

```sh
uv run my-tool hello --name Ada --json
uv run my-tool doctor --json
uv run my-tool db-path --json
uv run my-tool db-list --jsonl
```

Doctor checks Python, platform, YAML settings, config/log/database paths and SQLite. It returns status 1 for failed checks, after emitting results. Its database check reads an on-disk immutable snapshot, not live WAL state. db-path does not initialize the database; db-list may initialize it and returns records sorted by key.

## Exit codes and error records

| Exit | Meaning |
| ---: | --- |
| 0 | Success |
| 1 | General application failure |
| 2 | Invalid arguments |
| 3 | Configuration error |
| 4 | Resource unavailable |
| 5 | Permission denied |
| 6 | Database error |
| 7 | Operation conflict |
| 130 | Interrupted |

Pass `--json` or `--jsonl` explicitly to request a single JSON error record on
stderr for an expected failure. Use `--quiet` if you want to suppress other
diagnostics. Help stays textual. Successful results still go to stdout, and
`doctor` still emits its check results before returning 1 for failed checks.

```json
{
  "error": {
    "code": "CONFIG_INVALID",
    "message": "Invalid logging level",
    "field": "logging.file_level",
    "value": "INF",
    "suggestion": "Use INFO",
    "retryable": false
  }
}
```

Branch on the exit status and `error.code`, not the human-readable message.
`field`, `value`, and `suggestion` appear when relevant. `retryable` is always
present and defaults to false; SQLite busy and locked errors are marked retryable.
Do not put secrets in error messages or metadata.

## Implement new commands

Reuse the existing immutable default output options rather than constructing an object in a function signature. Create Output(options), call domain logic and use output.emit(data). Use output.track() or output.progress() for progress. Do not implement separate serializers.

Raise `ApplicationError` for expected domain failures and use `ExitCode` for
explicit status values. The CLI boundary translates expected infrastructure
failures once and preserves YAML parser diagnostics. Cyclopts still validates
arguments. Unexpected programming errors propagate with their tracebacks.
