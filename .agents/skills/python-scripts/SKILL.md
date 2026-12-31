---
name: python-scripts
description: Create, refactor, or review standalone Python CLI scripts: flags, terminal UX, stream/exit contracts, resilient I/O, and PEP 723 packaging.
---

# Python CLI Scripts

Build composable, safe, single-file Python CLIs. Consult [cli-ux-and-pitfalls.md](./references/cli-ux-and-pitfalls.md) for library quirks, PEP 723 metadata, and copy examples.

## 1. Select Tier

- **Zero-dep stdlib (`argparse`)**: simple scripts — start from [starter_script.py](./examples/starter_script.py).
- **Rich / multi-command CLI (`typer` or `click` + `rich`)**: single-file PEP 723 script — start from [pep723_rich_cli.py](./examples/pep723_rich_cli.py).
- **Specialized UX**: `tqdm` (processing loops), `questionary` (interactive selection), `textual` (full-screen TUIs).
- Promote to a Python package past ~400 lines or when reused across projects.

## 2. Structure

- Line 1 shebang: `#!/usr/bin/env python3` (stdlib) or `#!/usr/bin/env -S uv run --script` (PEP 723).
- Separate core logic from CLI parsing so tests import functions directly.
- Expose `main(argv: Sequence[str] | None = None) -> int` and keep zero module-level mutable state.
- Guard entrypoint with `if __name__ == "__main__":`, catch `KeyboardInterrupt`, and exit `130`.

## 3. Unix CLI Contract

- **Streams**: write primary and machine-readable data (`--json` or `--format plain|table|json`) exclusively to `stdout`; write logs, progress, spinners, prompts, and errors to `stderr`.
- **Standard flags**: `-h/--help` (with 2–3 real usage examples), `-V/--version`, `-v/--verbose`, `-q/--quiet`, `-n/--dry-run`, `-o/--output`, `--no-color`, and `-y/--yes` or `-f/--force`. Pair short and long flags for frequent options.
- **Exit codes**: `0` success, `1` runtime error, `2` usage/non-TTY error, `130` interrupted. Never call `sys.exit("msg")` when a non-`1` code matters.
- **TTY & color precedence**: `--no-color` > non-empty `NO_COLOR` > non-empty `FORCE_COLOR` > `TERM=dumb` / `isatty()`. Pair color with text labels (`OK`, `WARN`, `ERROR`). Disable spinners and animations on non-TTY streams.
- **Destructive gates**: support `--dry-run` preview; prompt `[y/N]` naming exact action and scope before destructive writes/deletes; check `sys.stdin.isatty()` and exit `2` naming the bypass flag (`--yes`/`--force`) when non-interactive.
- **Tracebacks**: suppress raw tracebacks by default; emit full tracebacks only under `--verbose`/`--debug`.

See [cli-ux-and-pitfalls.md](./references/cli-ux-and-pitfalls.md) for `argparse`/`typer`/`click` typo suggestions and `rich.Console` `NO_COLOR=""` handling.

## 4. Resilience and I/O Traps

- Pass `encoding="utf-8"` explicitly on text reads and writes.
- Use arg lists with `subprocess.run(..., check=True, timeout=...)` (no `shell=True`) and set explicit `timeout` on all network calls.
- Write critical files atomically: temp file in `target.parent`, `flush()`, `os.fsync()`, close, `os.replace()`, unlink temp file on error.
- Validate inputs upfront; distinguish missing paths (`not p.exists()`) from wrong path types (`not p.is_file()`).
- Stream large files line-by-line or in chunks rather than reading everything into memory.
- Keep reruns idempotent. Read interactive secrets via `getpass.getpass()` and redact secrets from logs and error messages.

## 5. CLI Microcopy

- Format every error in three parts: **what failed** (quote user-supplied values/paths), **why**, and a **copy-pasteable fix**.
- Emit one status prefix per line (`OK:`, `DRY-RUN:`, `WARN:`, `ERROR:`); configure `logging` so `INFO` lines do not double-prefix (`INFO: OK:`).
- Use `-ing` verbs for active work and past tense with counts/units for completed summaries; handle singular/plural cleanly.
- See [cli-ux-and-pitfalls.md](./references/cli-ux-and-pitfalls.md) for concrete Good/Avoid patterns.

## 6. Mandatory Verification Matrix

Run before delivery and delete temporary test files:
1. Syntax: `python3 -B -m py_compile <script.py>`
2. Static checks (when installed): `ruff check`, `ruff format --check`, `mypy` or `pyright`
3. Tests (when present or requested): `python3 -m unittest` or `pytest`
4. CLI smoke tests:
   - `--help` and `--version` exit `0`
   - Invalid flag exits `2`
   - `--dry-run` exits `0`, leaves filesystem untouched, keeps `stdout` empty
   - Piped `stdout` contains zero ANSI escapes or log banners
   - `NO_COLOR=1` produces zero ANSI escapes
   - Non-TTY destructive path (`</dev/null`) exits `2` and names the bypass flag
