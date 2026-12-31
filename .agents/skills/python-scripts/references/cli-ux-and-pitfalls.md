# CLI UI/UX Technical Reference and Pitfalls

Library quirks, packaging syntax, and copy patterns for [SKILL.md](../SKILL.md).

## Typo Suggestions by Library

| Library | Version | Default | Behavior and Scope |
| --- | --- | --- | --- |
| `argparse` | Python `< 3.14` | Unavailable | No built-in typo suggestions. |
| `argparse` | Python `3.14` | `suggest_on_error=False` | Pass `ArgumentParser(suggest_on_error=True)`. Covers invalid `choices` and subparsers only. |
| `argparse` | Python `3.15+` | `suggest_on_error=True` | Enabled by default; pass `suggest_on_error=False` to disable. |
| `typer` | `0.20.0+` | `suggest_commands=True` | Enabled by default (`Did you mean ...?`); pass `typer.Typer(suggest_commands=False)` to disable. |
| `click` | Any core release | Unavailable | Requires an extension such as `click-didyoumean`. |

## Color Control (`NO_COLOR` and `FORCE_COLOR`)

Per `no-color.org`:
- Disable color when `NO_COLOR` is set and non-empty (`os.environ.get("NO_COLOR", "") != ""`). Any non-empty value (`"0"`, `"false"`) disables color.
- Treat unset or empty `NO_COLOR=""` as no override.

Precedence (highest to lowest):
1. Explicit CLI flags (`--color=always`, `--color=never`, `--no-color`).
2. User configuration files.
3. Non-empty `NO_COLOR`.
4. Non-empty `FORCE_COLOR`.
5. Terminal checks (`TERM=dumb` disables color; otherwise `stream.isatty()`).

### `rich.console.Console` Workaround

`rich.console.Console` disables color even when `NO_COLOR=""` and gives `NO_COLOR` strict precedence over `FORCE_COLOR`. Compute the decision explicitly and pass both `no_color` and `force_terminal`:

```python
def use_color(stream: object, no_color_flag: bool) -> bool:
    if no_color_flag or os.environ.get("NO_COLOR", "") != "":
        return False
    if os.environ.get("FORCE_COLOR", "") != "":
        return True
    if os.environ.get("TERM") == "dumb":
        return False
    isatty = getattr(stream, "isatty", None)
    return bool(isatty and isatty())

enabled = use_color(sys.stderr, no_color_flag)
err = Console(stderr=True, no_color=not enabled, force_terminal=enabled)
```

## Standard Exit Codes

| Code | Meaning | Typical Cause |
| --- | --- | --- |
| `0` | Success | Completed without errors. |
| `1` | Runtime error | Missing file, network failure, or operational error. |
| `2` | Usage error | Invalid flag, missing argument, or blocked non-TTY prompt. |
| `130` | Interrupted | `KeyboardInterrupt` (`128 + SIGINT`). |

Trap: `sys.exit("message")` always exits with code `1`. Write to `sys.stderr` and return/exit with the exact integer code.

## Atomic File Writes

Ensure durability and avoid partial files on the same filesystem:
1. `target.parent.mkdir(parents=True, exist_ok=True)`.
2. `tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=target.parent, delete=False)`.
3. Write content, `tmp_file.flush()`, `os.fsync(tmp_file.fileno())`, and close.
4. `os.replace(tmp_path, target)`.
5. Unlink `tmp_path` (`missing_ok=True`) in the `except` block if any step fails before `os.replace()`.

## PEP 723 Inline Script Metadata

Use version floors (`>=`) in starter headers and lock reproducible runs with `uv lock --script`:

```python
#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "typer>=0.20.0",
#     "rich>=13.9.0",
# ]
# ///
```

Common commands:
- Run: `uv run script.py` or `./script.py` (after `chmod +x`)
- Add dependency: `uv add --script script.py requests`
- Lock versions (`script.py.lock`): `uv lock --script script.py`
- Run with `pipx`: `pipx run ./script.py`

## Output Copywriting Examples

| Area | Good | Avoid |
| --- | --- | --- |
| Command help | `Normalize whitespace in UTF-8 files.` | `This tool is a text normalizer helper.` |
| Flag help | `Request timeout in seconds (default: 30).` | `Timeout integer.` |
| Active progress | `Scanning 42 files...` | `Working on stuff...` |
| Completed work | `Scanned 42 files in 1.3 s.` | `Done!` |
| Batch summary | `Processed 12 files: 10 updated, 2 skipped, 0 failed.` | `Finished processing.` |
| Destructive prompt | `Delete 14 files in ./build? [y/N]` | `Are you sure?` |
| Blocked prompt | `ERROR: Cannot prompt in non-interactive mode. Rerun with --yes.` | `ERROR: No TTY.` |
| Error with quoted value | `ERROR: Invalid format ''. Use 'json', 'table', or 'plain'.` | `Oops! Something went wrong.` |
| Error with recovery | `ERROR: Auth token expired. Run 'mytool login' to refresh.` | `TokenError in auth_mgr` |
| Warning | `WARN: Config missing; using defaults.` | `WARN: Problem loading cfg.` |
| Pluralization | `Processed 1 file.` / `Processed 2 files.` | `Processed 1 files.` |
