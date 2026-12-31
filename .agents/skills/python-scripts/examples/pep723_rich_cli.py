#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "typer>=0.20.0",
#     "rich>=13.9.0",
# ]
# ///
from __future__ import annotations

import json
import os
import sys
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated

import typer
from rich.console import Console

__version__ = "0.1.0"

app = typer.Typer(
    add_completion=False,
    suggest_commands=True,
    help="Inspect or remove a target file with safe CLI defaults.",
)


@dataclass(slots=True)
class CliState:
    verbose: bool = False
    quiet: bool = False
    no_color: bool = False


def use_color(stream: object, no_color_flag: bool) -> bool:
    if no_color_flag or os.environ.get("NO_COLOR", "") != "":
        return False
    if os.environ.get("FORCE_COLOR", "") != "":
        return True
    if os.environ.get("TERM") == "dumb":
        return False
    isatty = getattr(stream, "isatty", None)
    return bool(isatty and isatty())


def make_stderr_console(no_color: bool) -> Console:
    enabled = use_color(sys.stderr, no_color)
    return Console(stderr=True, no_color=not enabled, force_terminal=enabled)


def version_callback(value: bool) -> None:
    if value:
        typer.echo(f"pep723-rich-cli {__version__}")
        raise typer.Exit(code=0)


def validate_regular_file(target: Path, err: Console) -> None:
    if not target.exists():
        err.print(f"[bold red]ERROR[/bold red]: File not found: '{target}'. Verify the path and rerun.")
        raise typer.Exit(code=1)
    if not target.is_file():
        err.print(
            f"[bold red]ERROR[/bold red]: Expected a file, got a non-file path: '{target}'. "
            "Pass a regular file."
        )
        raise typer.Exit(code=1)


@app.callback()
def global_options(
    ctx: typer.Context,
    verbose: Annotated[bool, typer.Option("-v", "--verbose", help="Enable verbose output.")] = False,
    quiet: Annotated[bool, typer.Option("-q", "--quiet", help="Suppress non-error messages.")] = False,
    no_color: Annotated[bool, typer.Option("--no-color", help="Disable ANSI colors.")] = False,
    _version: Annotated[
        bool | None,
        typer.Option("-V", "--version", callback=version_callback, is_eager=True, help="Show version and exit."),
    ] = None,
) -> None:
    ctx.obj = CliState(verbose=verbose, quiet=quiet, no_color=no_color)


@app.command()
def inspect(
    ctx: typer.Context,
    target: Annotated[Path, typer.Argument(help="File path to inspect.")],
    as_json: Annotated[bool, typer.Option("--json", help="Emit JSON to stdout.")] = False,
    no_color: Annotated[bool, typer.Option("--no-color", help="Disable ANSI colors.")] = False,
) -> None:
    state: CliState = ctx.obj or CliState()
    err = make_stderr_console(no_color or state.no_color)
    validate_regular_file(target, err)

    stat = target.stat()
    payload = {"path": str(target), "size_bytes": stat.st_size}
    if as_json:
        sys.stdout.write(json.dumps(payload) + "\n")
    else:
        sys.stdout.write(f"{payload['path']}\t{payload['size_bytes']}\n")
    if state.verbose and not state.quiet:
        err.print(f"OK: inspected {target}")


@app.command()
def clean(
    ctx: typer.Context,
    target: Annotated[Path, typer.Argument(help="File path to remove.")],
    dry_run: Annotated[bool, typer.Option("-n", "--dry-run", help="Preview deletion without deleting.")] = False,
    yes: Annotated[bool, typer.Option("-y", "--yes", help="Skip confirmation prompt.")] = False,
    no_color: Annotated[bool, typer.Option("--no-color", help="Disable ANSI colors.")] = False,
) -> None:
    state: CliState = ctx.obj or CliState()
    err = make_stderr_console(no_color or state.no_color)
    validate_regular_file(target, err)

    if dry_run:
        if not state.quiet:
            err.print(f"DRY-RUN: would delete {target}")
        return

    if not yes:
        if not sys.stdin.isatty():
            err.print(
                f"[bold red]ERROR[/bold red]: Cannot prompt for deleting '{target}' in a non-interactive shell. "
                "Rerun with --yes to confirm."
            )
            raise typer.Exit(code=2)
        confirmed = typer.confirm(f"Delete '{target}'?", default=False, err=True)
        if not confirmed:
            if not state.quiet:
                err.print("OK: cancelled.")
            return

    target.unlink()
    if not state.quiet:
        err.print(f"[bold green]OK[/bold green]: deleted {target}")


def main(argv: Sequence[str] | None = None) -> int:
    try:
        app(args=list(argv) if argv is not None else None, standalone_mode=True)
    except SystemExit as exc:
        if isinstance(exc.code, int):
            return exc.code
        if exc.code:
            sys.stderr.write(f"{exc.code}\n")
        return 1
    except KeyboardInterrupt:
        return 130
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
