#!/usr/bin/env python3
from __future__ import annotations

import argparse
import logging
import os
import sys
import tempfile
from collections.abc import Sequence
from pathlib import Path

__version__ = "0.1.0"
logger = logging.getLogger(__name__)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="starter-script",
        description="Normalize line endings and trailing whitespace in a UTF-8 text file.",
        epilog=(
            "examples:\n"
            "  starter-script input.txt\n"
            "  starter-script input.txt -o output.txt\n"
            "  starter-script input.txt -o output.txt --dry-run -v"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("input_path", type=Path, help="Path to the input text file.")
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=None,
        help="Write output atomically to this path instead of stdout.",
    )
    parser.add_argument(
        "-n",
        "--dry-run",
        action="store_true",
        help="Preview planned changes without writing files.",
    )
    parser.add_argument(
        "--no-color",
        action="store_true",
        help="Disable ANSI colors in diagnostic output.",
    )
    verbosity = parser.add_mutually_exclusive_group()
    verbosity.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="Enable debug logging and tracebacks.",
    )
    verbosity.add_argument(
        "-q",
        "--quiet",
        action="store_true",
        help="Suppress non-error log messages.",
    )
    parser.add_argument(
        "-V",
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    return parser


def use_color(stream: object, no_color_flag: bool) -> bool:
    if no_color_flag or os.environ.get("NO_COLOR", "") != "":
        return False
    if os.environ.get("FORCE_COLOR", "") != "":
        return True
    if os.environ.get("TERM") == "dumb":
        return False
    isatty = getattr(stream, "isatty", None)
    return bool(isatty and isatty())


class StatusFormatter(logging.Formatter):
    """Emit INFO messages verbatim to avoid 'INFO: OK:' double prefixes."""

    _LABELS = {
        logging.DEBUG: "DEBUG",
        logging.WARNING: "WARN",
        logging.ERROR: "ERROR",
        logging.CRITICAL: "ERROR",
    }

    def __init__(self, color: bool) -> None:
        super().__init__()
        self._color = color

    def format(self, record: logging.LogRecord) -> str:
        message = super().format(record)
        label = self._LABELS.get(record.levelno)
        if label is None:
            return message
        prefix = f"\033[1m{label}\033[0m" if self._color else label
        return f"{prefix}: {message}"


def configure_logging(verbose: bool, quiet: bool, no_color_flag: bool) -> None:
    if verbose:
        level = logging.DEBUG
    elif quiet:
        level = logging.ERROR
    else:
        level = logging.INFO

    handler = logging.StreamHandler(sys.stderr)
    handler.setFormatter(StatusFormatter(color=use_color(sys.stderr, no_color_flag)))
    logging.basicConfig(level=level, handlers=[handler], force=True)


def normalize_text(text: str) -> str:
    lines = [line.rstrip() for line in text.splitlines()]
    return "\n".join(lines) + ("\n" if lines else "")


def atomic_write_text(target: Path, content: str) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=target.parent,
            delete=False,
        ) as tmp_file:
            tmp_path = Path(tmp_file.name)
            tmp_file.write(content)
            tmp_file.flush()
            os.fsync(tmp_file.fileno())
        os.replace(tmp_path, target)
    except OSError:
        if tmp_path is not None:
            tmp_path.unlink(missing_ok=True)
        raise


def run(args: argparse.Namespace) -> int:
    input_path: Path = args.input_path
    if not input_path.exists():
        logger.error("Input file not found: '%s'. Verify the path and rerun.", input_path)
        return 1
    if not input_path.is_file():
        logger.error(
            "Expected a file, got a non-file path: '%s'. Pass a regular file.",
            input_path,
        )
        return 1

    text = input_path.read_text(encoding="utf-8")
    normalized = normalize_text(text)

    if args.dry_run:
        destination = str(args.output) if args.output is not None else "stdout"
        logger.info("DRY-RUN: would write %d characters to %s", len(normalized), destination)
        return 0

    if args.output is not None:
        atomic_write_text(args.output, normalized)
        logger.info("OK: wrote %d characters to %s", len(normalized), args.output)
        return 0

    sys.stdout.write(normalized)
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    configure_logging(args.verbose, args.quiet, args.no_color)
    try:
        return run(args)
    except (OSError, UnicodeError) as exc:
        if args.verbose:
            logger.exception("Processing failed for '%s': %s", args.input_path, exc)
        else:
            logger.error(
                "Processing failed for '%s': %s. Rerun with --verbose for details.",
                args.input_path,
                exc,
            )
        return 1


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        raise SystemExit(130)
