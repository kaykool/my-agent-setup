#!/usr/bin/env python3
"""harness-sync: refresh AI harness model lists and update harness binaries.

Fetches the live model catalog from Nutaraline, rewrites opencode, pi and pig
model configs, upgrades pending pi/pig binaries via self-update, and updates
pi/pig extensions (`pi|pig update --extensions`). opencode binary and
extensions are not managed.

Status output goes to stderr; results go to stdout.
Exit codes: 0 ok, 1 failure, 2 usage, 75 locked, 124 timeout, 130 interrupted.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import contextlib
import difflib
import fcntl
import itertools
import json
import math
import os
import re
import shlex
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import threading
import time
import traceback
import urllib.error
import urllib.request
from collections.abc import Iterator, Sequence
from dataclasses import dataclass, field
from pathlib import Path

PROG = Path(sys.argv[0]).stem or "script"
DEFAULT_TIMEOUT, UPDATE_TIMEOUT = 60.0, 900.0
EXIT_FAIL, EXIT_USAGE, EXIT_LOCKED, EXIT_TIMEOUT, EXIT_INTERRUPT = 1, 2, 75, 124, 130
DRY_RUN = VERBOSE = False

HOME = Path.home()
DEFAULT_CATALOG = HOME / "1DEV/notes/my-agent-setup/catalog.md"
BACKUP_ROOT = HOME / ".local/state/harness-sync/backups"
USER_AGENT = "curl/8.0"

PROVIDER_ID = "nutaraline"
BASE_URL = "https://nutaraline.co.uk/v1"
API_KEY_ENV = "NUTARALINE_API_KEY"
REASONING_LEVELS = ["minimal", "low", "medium", "high", "xhigh", "max"]
DEFAULT_CONTEXT_WINDOW, DEFAULT_MAX_TOKENS = 1_000_000, 32_000
NPM_PI_URL = "https://registry.npmjs.org/@earendil-works%2fpi-coding-agent/latest"
PIG_URL = "https://github.com/Pi-in-Go/PiG/releases/latest/download/update.json"

_OC_KNOWN = {
    "name",
    "limit",
    "variants",
    "modalities",
    "tool_call",
    "reasoning",
    "options",
    "capabilities",
    "package",
}
_PI_KNOWN = {
    "id",
    "name",
    "contextWindow",
    "maxTokens",
    "reasoning",
    "input",
    "thinkingLevelMap",
}
_TTY = sys.stderr.isatty() and os.environ.get("TERM") != "dumb"
_COLOR = _TTY and "NO_COLOR" not in os.environ
_LOCK = threading.Lock()
_CTRL_RE = re.compile(
    r"\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)|\x1b\[[0-?]*[ -/]*[@-~]"
    r"|\x1b[@-Z\\-_]|[\x00-\x08\x0b-\x1f\x7f]"
)
_JSONC_RE = re.compile(r'"(?:\\.|[^"\\])*"|//[^\n]*|/\*[\s\S]*?\*/')
_COMMA_RE = re.compile(r'("(?:\\.|[^"\\])*")|,(\s*)(?=[}\]])')
_ROW_RE = re.compile(r"^\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*(?:\|\s*)$")
_VER_RE = re.compile(r"^(\d+(?:\.\d+)*)(?:-([0-9A-Za-z.-]+))?(?:\+[0-9A-Za-z.-]+)?$")


def _paint(code: str, text: str) -> str:
    return f"\033[{code}m{text}\033[0m" if _COLOR else text


OK = _paint("32", "✓" if _TTY else "[ok]")
BAD = _paint("31", "✗" if _TTY else "[fail]")


def emit(text: str = "") -> None:
    with _LOCK:
        if _TTY:
            sys.stderr.write("\r\033[K")
        print(text, file=sys.stderr, flush=True)


@contextlib.contextmanager
def step(label: str) -> Iterator[None]:
    start, stop = time.monotonic(), threading.Event()

    def spin() -> None:
        for f in itertools.cycle("⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"):
            with _LOCK:
                s = f"\r\033[K{_paint('36', f)} {label} {time.monotonic() - start:.0f}s"
                sys.stderr.write(s)
                sys.stderr.flush()
            if stop.wait(0.1):
                return

    t = threading.Thread(target=spin, daemon=True)
    if _TTY:
        t.start()
    try:
        yield
    except BaseException:
        if _TTY:
            stop.set()
            t.join()
        emit(f"{BAD} {label} ({time.monotonic() - start:.1f}s)")
        raise
    if _TTY:
        stop.set()
        t.join()
    emit(f"{OK} {label} ({time.monotonic() - start:.1f}s)")


class ScriptError(Exception):
    def __init__(
        self,
        msg: str,
        *,
        hint: str | None = None,
        code: int = EXIT_FAIL,
        detail: str | None = None,
    ) -> None:
        super().__init__(msg)
        self.hint, self.code, self.detail = hint, code, detail


def require(*commands: str) -> None:
    if missing := [c for c in commands if shutil.which(c) is None]:
        raise ScriptError(
            f"missing command: {', '.join(missing)}", hint="install it first"
        )


def _kill_group(proc: subprocess.Popen[str]) -> None:
    for sig in (signal.SIGTERM, signal.SIGKILL):
        with contextlib.suppress(ProcessLookupError):
            os.killpg(proc.pid, sig)
        try:
            proc.communicate(timeout=3)
            return
        except subprocess.TimeoutExpired:
            continue


def run(
    cmd: Sequence[str | Path], *, timeout: float | None = None
) -> subprocess.CompletedProcess[str]:
    if not cmd:
        raise ScriptError("empty command sequence")
    argv = [str(c) for c in cmd]
    to = DEFAULT_TIMEOUT if timeout is None else timeout
    require(argv[0])
    try:
        proc = subprocess.Popen(
            argv,
            text=True,
            errors="replace",
            start_new_session=True,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
    except OSError as err:
        raise ScriptError(f"cannot run {argv[0]}: {err.strerror}") from err
    try:
        out, err_text = proc.communicate(timeout=to)
    except subprocess.TimeoutExpired:
        _kill_group(proc)
        msg = f"timed out after {to:g}s: {shlex.join(argv)}"
        raise ScriptError(msg, code=EXIT_TIMEOUT, hint="raise with --timeout") from None
    except BaseException:
        _kill_group(proc)
        raise
    return subprocess.CompletedProcess(argv, proc.returncode, out, err_text)


def run_interactive(
    cmd: Sequence[str | Path], *, label: str, timeout: float = UPDATE_TIMEOUT
) -> None:
    argv = [str(c) for c in cmd]
    if DRY_RUN:
        emit(f"{_paint('33', 'dry-run')} {shlex.join(argv)}")
        return
    require(argv[0])
    emit(f"{_paint('36', '->')} {label}")
    try:
        rc = subprocess.run(argv, timeout=timeout, check=False).returncode
    except subprocess.TimeoutExpired:
        msg = f"timed out after {timeout:g}s: {shlex.join(argv)}"
        raise ScriptError(msg, code=EXIT_TIMEOUT, hint="raise with --timeout") from None
    except OSError as err:
        raise ScriptError(f"cannot run {argv[0]}: {err.strerror}") from err
    if rc != 0:
        raise ScriptError(f"{argv[0]} exited with status {rc}")


@contextlib.contextmanager
def single_instance(name: str = PROG) -> Iterator[None]:
    rt = os.environ.get("XDG_RUNTIME_DIR", "")
    use_rt = bool(rt) and Path(rt).is_dir()
    base = Path(rt) if use_rt else Path(tempfile.gettempdir())
    lock = f"{name}.lock" if use_rt else f"{name}-{os.getuid()}.lock"
    fd = os.open(base / lock, os.O_CREAT | os.O_RDWR, 0o600)
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise ScriptError("already running", code=EXIT_LOCKED) from None
        yield
    finally:
        os.close(fd)


def write_atomic(path: Path, text: str, mode: int | None = None) -> None:
    if DRY_RUN:
        emit(f"{_paint('33', 'dry-run')} write {path}")
        return
    if mode is None:
        mode = stat.S_IMODE(path.stat().st_mode) if path.exists() else 0o644
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(text)
            fh.flush()
            os.fsync(fh.fileno())
        os.chmod(tmp, mode)
        os.replace(tmp, path)
    except BaseException:
        with contextlib.suppress(FileNotFoundError):
            os.unlink(tmp)
        raise


@dataclass(slots=True)
class Model:
    id: str
    name: str
    context: int | None = None
    output: int | None = None
    reasoning: bool = False
    tools: bool = False
    inputs: list[str] = field(default_factory=lambda: ["text"])
    efforts: list[str] = field(default_factory=list)
    free: bool = False


@dataclass(slots=True)
class Plan:
    harness: str
    path: Path
    fmt: str
    new_text: str
    old_text: str
    added: int
    removed: int
    added_ids: list[str] = field(default_factory=list)
    removed_ids: list[str] = field(default_factory=list)


@dataclass(slots=True)
class BinaryStatus:
    harness: str
    current: str
    latest: str
    update: bool
    note: str = ""


def _pos_int(v: object) -> int | None:
    return v if isinstance(v, int) and not isinstance(v, bool) and v > 0 else None


def _as_dict(v: object) -> dict:
    return v if isinstance(v, dict) else {}


def _http_json(
    url: str, timeout: float, desc: str, api_key: str | None = None
) -> object:
    hdrs = {
        "User-Agent": USER_AGENT,
        **({"Authorization": f"Bearer {api_key}"} if api_key else {}),
    }
    try:
        req = urllib.request.Request(url, headers=hdrs)
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.load(resp)
    except urllib.error.HTTPError as err:
        body = ""
        with contextlib.suppress(OSError):
            body = err.read(1024).decode("utf-8", "replace").strip()
        with contextlib.suppress(OSError):
            err.close()
        hint = "rerun with -v to see the response body"
        if err.code >= 500:
            hint = "the gateway itself is failing, nothing to fix on your machine"
        elif err.code in (401, 403):
            hint = "its API key looks rejected; check ~/.config/agent-env.sh"
        detail = f"{url} answered HTTP {err.code}" + (f"\n{body}" if body else "")
        raise ScriptError(
            f"could not download {desc}: HTTP {err.code}", hint=hint, detail=detail
        ) from err
    except json.JSONDecodeError as err:
        raise ScriptError(f"{desc} returned invalid JSON", detail=str(err)) from err
    except (urllib.error.URLError, TimeoutError, OSError) as err:
        raise ScriptError(
            f"could not download {desc}",
            hint="check the internet connection",
            detail=str(err),
        ) from err


def _normalize_nutaraline(raw: list[object]) -> list[Model]:
    models, seen = [], set()
    for m in raw:
        if not isinstance(m, dict) or not isinstance(m.get("id"), str) or not m["id"]:
            raise ScriptError(f"{PROVIDER_ID} sent an invalid model entry")
        mid = m["id"]
        if mid in seen:
            continue
        seen.add(mid)
        caps, arch = _as_dict(m.get("caps")), _as_dict(m.get("architecture"))
        top, pr = _as_dict(m.get("top_provider")), _as_dict(m.get("pricing"))
        eff, mod = (
            _as_dict(m.get("reasoning")).get("supported_efforts"),
            arch.get("input_modalities"),
        )
        disc, nm = pr.get("discount_percent"), m.get("name")
        is_num = isinstance(disc, (int, float)) and not isinstance(disc, bool)
        models.append(
            Model(
                id=mid,
                name=nm if isinstance(nm, str) and nm else mid,
                context=_pos_int(caps.get("contextWindow"))
                or _pos_int(top.get("context_length")),
                output=_pos_int(caps.get("maxOutput"))
                or _pos_int(top.get("max_completion_tokens")),
                reasoning=bool(caps.get("reasoning")),
                tools=bool(caps.get("tools", True)),
                inputs=(
                    [x for x in mod if x in ("text", "image")]
                    if isinstance(mod, list)
                    else []
                )
                or ["text"],
                efforts=[str(e) for e in eff] if isinstance(eff, list) else [],
                free=bool(pr.get("free")) or (is_num and disc >= 100),
            )
        )
    return models


def _fetch_models(timeout: float, api_key: str) -> list[Model]:
    payload = _http_json(
        f"{BASE_URL}/models", timeout, f"{PROVIDER_ID} model list", api_key=api_key
    )
    if not isinstance(payload, dict) or not isinstance(payload.get("data"), list):
        raise ScriptError(
            f"{PROVIDER_ID} sent something unexpected", detail='expected a "data" list'
        )
    if not (models := _normalize_nutaraline(payload["data"])):
        raise ScriptError(
            f"{PROVIDER_ID} sent an empty list; stopped so none of your files are emptied"
        )
    return models


def strip_jsonc(text: str) -> str:
    def sub_c(m: re.Match[str]) -> str:
        s = m.group(0)
        return s if s[0] == '"' else (" " if s.startswith("/*") else "")

    clean = _JSONC_RE.sub(sub_c, text)
    return _COMMA_RE.sub(lambda m: m.group(1) if m.group(1) else m.group(2), clean)


def _dump_json(data: dict) -> str:
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


def _load_json_dict(
    text: str, harness: str, path: Path, *, jsonc: bool = False
) -> dict:
    backup = f"{BACKUP_ROOT} (named {harness}-{path.name})"
    if not text.strip():
        raise ScriptError(
            f"{harness} settings file is empty: {path}",
            hint=f"restore a copy from {backup}",
        )
    try:
        data = json.loads(text)
    except json.JSONDecodeError as err:
        if not jsonc:
            raise ScriptError(
                f"{harness} settings file does not parse: {err}",
                hint=f"fix or restore from {backup}",
            ) from err
        try:
            data = json.loads(strip_jsonc(text))
        except json.JSONDecodeError as err2:
            raise ScriptError(
                f"{harness} settings file does not parse: {err2}",
                hint=f"fix or restore from {backup}",
            ) from err2
    if not isinstance(data, dict):
        raise ScriptError(
            f"{harness} settings file must be a JSON object",
            hint=f"restore from {backup}",
        )
    return data


def _opencode_model(m: Model, existing: dict) -> dict:
    entry: dict = {"name": m.name}
    lim = _as_dict(existing.get("limit"))
    ctx, out = m.context or lim.get("context"), m.output or lim.get("output")
    if ctx or out:
        entry["limit"] = {k: v for k, v in (("context", ctx), ("output", out)) if v}
    if m.efforts:
        entry["variants"] = [
            {"id": e, "settings": {"reasoningEffort": e}} for e in m.efforts
        ]
    entry.update(
        reasoning=m.reasoning,
        tool_call=m.tools,
        modalities={"input": m.inputs, "output": ["text"]},
    )
    entry.update({k: v for k, v in existing.items() if k not in _OC_KNOWN})
    return entry


def _pi_model(m: Model, existing: dict) -> dict:
    entry: dict = {
        "id": m.id,
        "name": m.name,
        "contextWindow": m.context
        or existing.get("contextWindow")
        or DEFAULT_CONTEXT_WINDOW,
        "maxTokens": m.output or existing.get("maxTokens") or DEFAULT_MAX_TOKENS,
        "reasoning": m.reasoning,
        "input": m.inputs,
    }
    if m.reasoning:
        prev = existing.get("thinkingLevelMap")
        if len(m.efforts) == 1:
            tmap = {lvl: m.efforts[0] for lvl in REASONING_LEVELS}
        elif m.efforts:
            tmap = {e: e for e in m.efforts}
        else:
            tmap = (
                prev
                if isinstance(prev, dict) and prev
                else {"xhigh": "xhigh", "max": "max"}
            )
        entry["thinkingLevelMap"] = tmap
    entry.update({k: v for k, v in existing.items() if k not in _PI_KNOWN})
    return entry


def _update_models(
    data: dict, models: list[Model], harness: str, path: Path, fmt: str
) -> tuple[dict, int, int, list[str], list[str]]:
    is_oc = fmt == "opencode-jsonc"
    providers = data.setdefault("providers", {})
    if not isinstance(providers, dict):
        raise ScriptError(f"{harness} {path.name}: 'providers' must be an object")
    block = providers.get(PROVIDER_ID)
    if block is None:
        block = providers[PROVIDER_ID] = (
            {
                "name": "Nutaraline",
                "env": [API_KEY_ENV],
                "settings": {"baseURL": BASE_URL},
                "models": {},
                "npm": "@ai-sdk/openai-compatible",
            }
            if is_oc
            else {
                "name": "Nutaraline",
                "baseUrl": BASE_URL,
                "apiKey": f"${{{API_KEY_ENV}}}",
                "api": "openai-completions",
                "models": [],
            }
        )
        emit(f"note: {PROVIDER_ID} was not in {path.name}; added it")
    elif not isinstance(block, dict):
        raise ScriptError(
            f"{harness} {path.name}: provider '{PROVIDER_ID}' must be an object"
        )
    kind = dict if is_oc else list
    entries = block.get("models")
    if entries is None:
        entries = block["models"] = kind()
    elif not isinstance(entries, kind):
        raise ScriptError(
            f"{harness} {path.name}: '{PROVIDER_ID}.models' must be a {kind.__name__}"
        )
    want = {m.id for m in models}
    if isinstance(entries, dict):
        old_ids = set(entries)
        for m in models:
            entries[m.id] = _opencode_model(m, _as_dict(entries.get(m.id)))
        for stale in sorted(old_ids - want):
            del entries[stale]
    else:
        by_id = {
            e["id"]: e
            for e in entries
            if isinstance(e, dict) and isinstance(e.get("id"), str)
        }
        old_ids = set(by_id)
        block["models"] = [_pi_model(m, by_id.get(m.id, {})) for m in models]
    adds = [f"{PROVIDER_ID}/{mid}" for mid in sorted(want - old_ids)]
    rems = [f"{PROVIDER_ID}/{mid}" for mid in sorted(old_ids - want)]
    return data, len(adds), len(rems), adds, rems


def _fix_pi_settings(
    harness: str,
    settings_text: str,
    models_data: dict,
    free: Sequence[tuple[str, str]] = (),
) -> tuple[str | None, list[str]]:
    try:
        settings = json.loads(settings_text)
    except json.JSONDecodeError as err:
        raise ScriptError(f"{harness} settings file does not parse: {err}") from err
    if not isinstance(settings, dict):
        raise ScriptError(f"{harness} settings file must be a JSON object")

    order = {
        pid: [
            m["id"]
            for m in (_as_dict(blk).get("models") or [])
            if isinstance(m, dict) and isinstance(m.get("id"), str) and m["id"]
        ]
        for pid, blk in _as_dict(models_data.get("providers")).items()
    }
    avail = {pid: set(ids) for pid, ids in order.items()}
    notes, changed = [], False

    if isinstance(enabled := settings.get("enabledModels"), list):
        kept, dropped = [], []
        for m in enabled:
            if isinstance(m, str) and m.split("/", 1)[0] == PROVIDER_ID:
                prov, mid = m.split("/", 1) if "/" in m else (m, "")
                (kept if mid in avail.get(prov, set()) else dropped).append(m)
            else:
                kept.append(m)
        if dropped:
            settings["enabledModels"], changed = kept, True
            notes.append(
                f"removed {len(dropped)} outdated models: {', '.join(dropped)}"
            )

    prov, model = settings.get("defaultProvider"), settings.get("defaultModel")
    mid_now = (
        model.split("/", 1)[1] if isinstance(model, str) and "/" in model else model
    )
    cur = (
        f"{prov}/{model}"
        if isinstance(prov, str) and isinstance(model, str)
        else "unset"
    )
    new_pair: tuple[str, str] | None = None
    reason = ""
    if free:
        if (prov, mid_now) not in set(free):
            new_pair, reason = free[0], "not free"
    elif (
        isinstance(prov, str)
        and isinstance(model, str)
        and prov == PROVIDER_ID
        and mid_now not in avail.get(prov, set())
    ):
        ids = order.get(prov, [])
        new_pair = (
            (prov, ids[0])
            if ids
            else next(((p, lst[0]) for p, lst in order.items() if lst), None)
        )
        if new_pair is None:
            raise ScriptError("no models left to choose a default from")
        reason = "gone"
    if new_pair:
        settings["defaultProvider"], settings["defaultModel"] = new_pair
        notes.append(
            f"default {cur} is {reason}; switched to {new_pair[0]}/{new_pair[1]}"
        )
        changed = True
    return (_dump_json(settings), notes) if changed else (None, [])


def _read_targets(catalog_md: Path) -> list[tuple[str, Path, str]]:
    targets: list[tuple[str, Path, str]] = []
    for line in catalog_md.read_text(encoding="utf-8").splitlines():
        if line.lstrip().startswith("#") or not (m := _ROW_RE.match(line)):
            continue
        harness, path_raw, fmt = (g.strip() for g in m.groups())
        if harness != "harness" and not harness.startswith("-"):
            exp = re.sub(
                r"\$\{([A-Za-z_][A-Za-z0-9_]*):-([^}]*)\}",
                lambda g: os.environ.get(g.group(1)) or os.path.expandvars(g.group(2)),
                path_raw.strip('"'),
            )
            target = (harness, Path(os.path.expandvars(exp)).expanduser(), fmt)
            if target not in targets:
                targets.append(target)
    return targets


def _version_key(
    ver: str,
) -> tuple[tuple[int, ...], int, tuple[tuple[int, int | str], ...]] | None:
    if not (m := _VER_RE.match(ver.strip().lstrip("v"))):
        return None
    pre = m.group(2)
    pre_toks = (
        tuple((0, int(t)) if t.isdigit() else (1, t) for t in pre.split("."))
        if pre
        else ()
    )
    return (tuple(int(x) for x in m.group(1).split(".")), 0 if pre else 1, pre_toks)


def _is_newer(latest: str, current: str) -> bool:
    lk, ck = _version_key(latest), _version_key(current)
    return (
        lk > ck
        if lk is not None and ck is not None
        else latest.strip().lstrip("v") != current.strip().lstrip("v")
    )


def _pi_fast_version(binary: str) -> str | None:
    with contextlib.suppress(OSError):
        for parent in list(Path(binary).resolve().parents)[:4]:
            with contextlib.suppress(OSError, ValueError):
                ver = _as_dict(
                    json.loads((parent / "package.json").read_text(encoding="utf-8"))
                ).get("version")
                if isinstance(ver, str) and ver:
                    return ver
    return None


def _read_version(harness: str, timeout: float) -> str:
    try:
        if (binary := shutil.which(harness)) is None:
            return ""
        out = run(
            [binary, "version" if harness == "pig" else "--version"], timeout=timeout
        )
        lines = out.stdout.strip().splitlines()
        if out.returncode != 0 or not lines:
            return ""
        return lines[0].split(":")[-1].strip() if harness == "pig" else lines[0].strip()
    except (ScriptError, OSError, IndexError, ValueError):
        return ""


def _pi_status(timeout: float) -> BinaryStatus:
    if (binary := shutil.which("pi")) is None:
        return BinaryStatus("pi", "not installed", "", False, "pi not on PATH")
    cur = _pi_fast_version(binary) or _read_version("pi", timeout) or "unknown"
    try:
        payload = _http_json(NPM_PI_URL, timeout, "pi version info")
    except ScriptError as err:
        return BinaryStatus("pi", cur, "", False, str(err))
    latest = payload.get("version") if isinstance(payload, dict) else None
    if not isinstance(latest, str) or not latest:
        return BinaryStatus("pi", cur, "", False, "npm gave no version")
    return BinaryStatus("pi", cur, latest, cur != "unknown" and _is_newer(latest, cur))


def _pig_status(timeout: float) -> BinaryStatus:
    receipt, cur, url = HOME / ".pig/install-receipt", "unknown", PIG_URL
    if receipt.is_file():
        for line in receipt.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.startswith("pig-version="):
                cur = line.split("=", 1)[1].strip() or "unknown"
            elif line.startswith("update-source="):
                url = line.split("=", 1)[1].strip() or url
    binary = shutil.which("pig")
    if cur == "unknown" and binary is not None:
        cur = _read_version("pig", timeout) or "unknown"
    if binary is None and cur == "unknown":
        return BinaryStatus("pig", "not installed", "", False, "pig not on PATH")
    try:
        payload = _http_json(url, timeout, "pig version info")
    except ScriptError as err:
        return BinaryStatus("pig", cur, "", False, str(err))
    latest: str | None = None
    if isinstance(payload, dict):
        latest = next(
            (
                str(payload[k]).lstrip("v")
                for k in ("version", "tag", "latest")
                if payload.get(k)
            ),
            None,
        )
        if latest is None:
            burl = str(
                _as_dict(_as_dict(payload.get("binaries")).get("linux/amd64")).get(
                    "url"
                )
                or ""
            )
            if m := (
                re.search(r"/v?(\d+\.\d+\.\d+)/", burl)
                or re.search(r"pig-(\d+\.\d+\.\d+)-", burl)
            ):
                latest = m.group(1)
    if not latest:
        return BinaryStatus("pig", cur, "", False, "release feed gave no version")
    return BinaryStatus("pig", cur, latest, cur != "unknown" and _is_newer(latest, cur))


def _upgrade_binaries(statuses: list[BinaryStatus], timeout: float) -> dict[str, str]:
    outcomes: dict[str, str] = {}
    for st in statuses:
        if st.current in ("not installed", "unknown"):
            outcomes[st.harness] = f"skipped ({st.note or st.current})"
        elif not st.update:
            outcomes[st.harness] = "current"
        else:
            try:
                flags = ["--self"] if st.harness == "pi" else []
                run_interactive(
                    [shutil.which(st.harness) or st.harness, "update", *flags],
                    label=f"{st.harness}: upgrade",
                )
                if DRY_RUN:
                    outcomes[st.harness] = "dry-run"
                elif not (after := _read_version(st.harness, timeout)):
                    outcomes[st.harness] = (
                        f"FAILED: no version after upgrading ({st.harness} looks broken)"
                    )
                else:
                    outcomes[st.harness] = (
                        f"updated to {after}" if st.current != after else "current"
                    )
            except ScriptError as err:
                outcomes[st.harness] = f"FAILED: {err}"
    return outcomes


def _extension_versions_fast(harness: str) -> dict[str, str] | None:
    agent_dir = HOME / f".{harness}/agent"
    try:
        settings = json.loads((agent_dir / "settings.json").read_text(encoding="utf-8"))
        pkgs = settings.get("packages") if isinstance(settings, dict) else None
        if pkgs == []:
            return {}
        if not isinstance(pkgs, list) or not all(
            isinstance(p, str) and p.startswith("npm:") for p in pkgs
        ):
            return None
        npm_dir = agent_dir / "npm"
        deps = json.loads((npm_dir / "package.json").read_text(encoding="utf-8")).get(
            "dependencies"
        )
        if not isinstance(deps, dict) or len(deps) < len(pkgs):
            return None
        found: dict[str, str] = {}
        for dep in deps:
            meta = json.loads(
                (npm_dir / "node_modules" / dep / "package.json").read_text(
                    encoding="utf-8"
                )
            )
            found[str(meta["name"])] = str(meta["version"])
        return found
    except (OSError, ValueError, KeyError):
        return None


def _extension_versions(harness: str, timeout: float) -> dict[str, str]:
    if (fast := _extension_versions_fast(harness)) is not None:
        return fast
    if (binary := shutil.which(harness)) is None:
        return {}
    try:
        out = run([binary, "list"], timeout=timeout)
    except ScriptError:
        return {}
    if out.returncode != 0:
        return {}
    found: dict[str, str] = {}
    for line in out.stdout.splitlines():
        if line.startswith("    "):
            with contextlib.suppress(OSError, ValueError, KeyError):
                meta = json.loads(
                    (Path(line.strip()) / "package.json").read_text(encoding="utf-8")
                )
                found[str(meta["name"])] = str(meta["version"])
    return found


def _update_extensions(timeout: float) -> dict[str, str]:
    outcomes: dict[str, str] = {}
    for h in ("pi", "pig"):
        if (binary := shutil.which(h)) is None:
            outcomes[h] = "skipped (not installed)"
            continue
        try:
            if DRY_RUN:
                run_interactive(
                    [binary, "update", "--extensions"], label=f"{h}: extensions"
                )
                outcomes[h] = "dry-run"
                continue
            before = _extension_versions(h, timeout)
            run_interactive(
                [binary, "update", "--extensions"], label=f"{h}: extensions"
            )
            after = _extension_versions(h, timeout)
        except ScriptError as err:
            outcomes[h] = f"FAILED: {err}"
            continue
        changed = [
            f"{n} {before[n]}->{v}" if n in before else f"{n} +{v}"
            for n, v in sorted(after.items())
            if before.get(n) != v
        ]
        outcomes[h] = f"updated: {', '.join(changed)}" if changed else "current"
    return outcomes


def _plan_target(harness: str, path: Path, fmt: str, models: list[Model]) -> list[Plan]:
    if fmt not in ("opencode-jsonc", "pi-models"):
        raise ScriptError(
            f"{harness} has a settings type I don't know: {fmt}",
            hint="use one of: opencode-jsonc, pi-models",
        )
    old_text = path.read_text(encoding="utf-8")
    data = _load_json_dict(old_text, harness, path, jsonc=(fmt == "opencode-jsonc"))
    new_data, added, removed, adds, rems = _update_models(
        data, models, harness, path, fmt
    )
    plans = [
        Plan(
            harness,
            path,
            fmt,
            _dump_json(new_data),
            old_text,
            added,
            removed,
            adds,
            rems,
        )
    ]
    if fmt == "pi-models" and (sp := path.parent / "settings.json").is_file():
        old_s = sp.read_text(encoding="utf-8")
        fixed, notes = _fix_pi_settings(
            harness, old_s, new_data, [(PROVIDER_ID, m.id) for m in models if m.free]
        )
        for note in notes:
            emit(f"note: {harness} settings: {note}")
        if fixed is not None:
            plans.append(Plan(harness, sp, "pi-settings", fixed, old_s, 0, 0))
    return plans


def _short_label(p: Plan) -> str:
    if p.fmt == "pi-settings":
        return "settings fixed"
    bits = ([f"+{p.added}"] if p.added else []) + (
        [f"-{p.removed}"] if p.removed else []
    )
    return " ".join(bits) if bits else "refreshed"


def _unique_backup_dir() -> Path:
    stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    cand, i = BACKUP_ROOT / stamp, 1
    while cand.exists():
        cand, i = BACKUP_ROOT / f"{stamp}-{i}", i + 1
    return cand


def _print_model_summary(todo: list[Plan], show_diff: bool) -> None:
    if not todo:
        print("Models are up to date.")
        return
    verb = "Would update" if DRY_RUN else "Updated"
    m_plans, changed_h = (
        [p for p in todo if p.fmt != "pi-settings"],
        sorted({p.harness for p in todo}),
    )
    if not m_plans:
        print(f"{verb} settings in: {', '.join(changed_h)}.")
    elif (
        len(sigs := {(tuple(p.added_ids), tuple(p.removed_ids)) for p in m_plans}) == 1
    ):
        adds, rems = next(iter(sigs))
        bits = ([f"+{len(adds)}"] if adds else []) + ([f"-{len(rems)}"] if rems else [])
        delta = f" ({' '.join(bits)})" if bits else ""
        model_h = sorted({p.harness for p in m_plans})
        print(f"{verb} models in: {', '.join(model_h)}{delta}.")
        for sign, mids in (("+", adds), ("-", rems)):
            for mid in mids:
                print(f"  {sign} {mid}")
        if settings_only := sorted(
            {p.harness for p in todo if p.fmt == "pi-settings"} - set(model_h)
        ):
            print(f"{verb} settings in: {', '.join(settings_only)}.")
    else:
        parts = [
            f"{p.harness} ({_short_label(p)})" if p.added or p.removed else p.harness
            for p in m_plans
        ]
        parts.extend(
            f"{h} (settings)" for h in changed_h if all(p.harness != h for p in m_plans)
        )
        print(f"{verb} models in: {', '.join(parts)}.")
        for sign, attr in (("+", "added_ids"), ("-", "removed_ids")):
            owners: dict[str, list[str]] = {}
            for p in m_plans:
                for mid in getattr(p, attr):
                    owners.setdefault(mid, []).append(p.harness)
            for mid, hs in owners.items():
                print(
                    f"  {sign} {mid}{'' if len(hs) == len(m_plans) else f' ({', '.join(hs)})'}"
                )
    if DRY_RUN:
        if show_diff:
            for p in todo:
                d = difflib.unified_diff(
                    p.old_text.splitlines(True),
                    p.new_text.splitlines(True),
                    f"{p.path} (current)",
                    f"{p.path} (new)",
                )
                print("".join(d), end="")
        print("Rerun without --dry-run to apply.\nNothing was changed.")


def _report_outcome(
    kind: str, outcomes: dict[str, str], items: list[str], sep: str
) -> None:
    if DRY_RUN and any(o == "dry-run" for o in outcomes.values()):
        print(
            f"Would also update {kind.lower()}: {', '.join(sorted(h for h, o in outcomes.items() if o == 'dry-run'))}."
        )
    elif items:
        print(f"Updated {kind.lower()}: {sep.join(items)}.")
    elif all(o.startswith("skipped") for o in outcomes.values()):
        print(f"{kind}: all skipped.")
    else:
        print(f"{kind} are up to date.")


def _fetch_and_check(
    timeout: float, api_key: str
) -> tuple[list[Model], list[BinaryStatus]]:
    pool = concurrent.futures.ThreadPoolExecutor(max_workers=3)
    try:
        m_fut = pool.submit(_fetch_models, timeout, api_key)
        b_futs = {
            n: pool.submit(fn, timeout)
            for n, fn in (
                ("pi", _pi_status),
                ("pig", _pig_status),
            )
        }
        models = m_fut.result()
        statuses: list[BinaryStatus] = []
        for name, fut in b_futs.items():
            try:
                statuses.append(fut.result())
            except (ScriptError, OSError, IndexError, ValueError) as err:
                statuses.append(
                    BinaryStatus(name, "unknown", "", False, f"check failed: {err}")
                )
    except BaseException:
        pool.shutdown(wait=False, cancel_futures=True)
        raise
    pool.shutdown(wait=True)
    return models, statuses


def work(args: argparse.Namespace) -> None:
    catalog_md = Path(args.catalog).expanduser()
    if not catalog_md.is_file():
        raise ScriptError(
            f"program list not found: {catalog_md}",
            hint="pass the right path with --catalog",
        )

    with step("Read the program list"):
        if not (targets := _read_targets(catalog_md)):
            raise ScriptError(
                f"{catalog_md} lists no programs",
                hint="it should hold: harness | config file | format",
            )
        for harness, path, _fmt in targets:
            if not path.is_file():
                hint = f"a previous copy may be in {BACKUP_ROOT} (named {harness}-{path.name})"
                raise ScriptError(
                    f"{harness}: settings file not found: {path}", hint=hint
                )
        if not (api_key := os.environ.get(API_KEY_ENV, "")):
            raise ScriptError(
                f"{API_KEY_ENV} is not set", hint="add it to ~/.config/agent-env.sh"
            )

    with step("Check online models and versions"):
        models, statuses = _fetch_and_check(args.timeout, api_key)

    with step("Compare online lists with your files"):
        plans = [
            p for h, path, fmt in targets for p in _plan_target(h, path, fmt, models)
        ]

    detail = [f"{'catalog':<8}  {PROVIDER_ID} {len(models)}"]
    vw = max(len(st.current) for st in statuses)
    for st in statuses:
        state = (
            (st.note or "missing")
            if st.current in ("not installed", "unknown")
            else (
                "check failed"
                if st.note and not st.latest and not st.update
                else (f"-> {st.latest}" if st.update and st.latest else "current")
            )
        )
        detail.append(f"{st.harness:<8}  {st.current:<{vw}}  {state}")

    todo = [p for p in plans if p.new_text != p.old_text]
    detail.append(f"{'files':<8}  {len(todo)}/{len(plans)} changed")
    detail.extend(f"{p.harness:<8}  {_short_label(p)}  {p.path}" for p in todo)

    if todo and not DRY_RUN:
        backup_dir = _unique_backup_dir()
        with step("Save updated configs"):
            backup_dir.mkdir(parents=True, exist_ok=True)
            for p in todo:
                shutil.copy2(p.path, backup_dir / f"{p.harness}-{p.path.name}")
                write_atomic(p.path, p.new_text)
        backups = (
            sorted(p for p in BACKUP_ROOT.iterdir() if p.is_dir())
            if BACKUP_ROOT.is_dir()
            else []
        )
        for old in backups[:-10]:
            shutil.rmtree(old, ignore_errors=True)
        detail.append(f"{'backups':<8}  {backup_dir}")

    _print_model_summary(todo, args.diff)
    outcomes, extensions = (
        _upgrade_binaries(statuses, args.timeout),
        _update_extensions(args.timeout),
    )
    failed = {h: o for h, o in outcomes.items() if o.startswith("FAILED")}
    failed.update(
        {f"{h} extensions": o for h, o in extensions.items() if o.startswith("FAILED")}
    )
    if failed:
        raise ScriptError(
            f"could not update: {', '.join(failed)}",
            detail="; ".join(f"{h}: {o}" for h, o in failed.items()),
        )

    detail.append(
        f"{'upgrades':<8}  " + ", ".join(f"{h} {o}" for h, o in outcomes.items())
    )
    _report_outcome(
        "Programs",
        outcomes,
        sorted(h for h, o in outcomes.items() if o.startswith("updated")),
        ", ",
    )
    detail.append(
        f"{'plugins':<8}  " + ", ".join(f"{h} {o}" for h, o in extensions.items())
    )
    _report_outcome(
        "Extensions",
        extensions,
        [
            f"{h} ({o[9:]})"
            for h, o in sorted(extensions.items())
            if o.startswith("updated")
        ],
        "; ",
    )
    if VERBOSE:
        print("--- details ---")
        print("\n".join(detail))


def parse_args(argv: Sequence[str] | None) -> argparse.Namespace:
    p = argparse.ArgumentParser(prog=PROG, description=(__doc__ or "").splitlines()[0])
    p.add_argument(
        "-n", "--dry-run", action="store_true", help="show changes without making them"
    )
    p.add_argument(
        "-t",
        "--timeout",
        type=float,
        default=DEFAULT_TIMEOUT,
        metavar="SEC",
        help="per-command time limit",
    )
    p.add_argument(
        "--catalog",
        default=str(DEFAULT_CATALOG),
        metavar="PATH",
        help="catalog.md target table path",
    )
    p.add_argument(
        "--diff", action="store_true", help="with --dry-run, show unified diffs"
    )
    p.add_argument(
        "-v", "--verbose", action="store_true", help="show full details and tracebacks"
    )
    args = p.parse_args(argv)
    if not math.isfinite(args.timeout) or args.timeout <= 0:
        p.error("--timeout must be a finite number greater than 0")
    return args


def _on_sigterm(signum: int, frame: object) -> None:
    raise KeyboardInterrupt


def main(argv: Sequence[str] | None = None) -> int:
    global DRY_RUN, VERBOSE, DEFAULT_TIMEOUT
    args = parse_args(argv)
    DRY_RUN, VERBOSE, DEFAULT_TIMEOUT = args.dry_run, args.verbose, args.timeout
    signal.signal(signal.SIGTERM, _on_sigterm)
    if DRY_RUN:
        emit(f"{_paint('33', 'preview')} nothing will change")
    try:
        with single_instance():
            work(args)
    except ScriptError as err:
        emit(f"{_paint('31', 'error:')} {err}")
        if err.hint:
            emit(f"{_paint('2', 'hint:')}  {err.hint}")
        if VERBOSE and err.detail:
            emit(_CTRL_RE.sub("", err.detail))
        return err.code
    except KeyboardInterrupt:
        emit(_paint("33", "interrupted"))
        return EXIT_INTERRUPT
    except BrokenPipeError:
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        return 0
    except Exception as err:
        emit(f"{_paint('31', 'error:')} unexpected {type(err).__name__}: {err}")
        hint = f"{_paint('2', 'hint:')}  rerun with -v for the traceback"
        emit(traceback.format_exc().rstrip() if VERBOSE else hint)
        return EXIT_FAIL
    return 0


if __name__ == "__main__":
    sys.exit(main())
