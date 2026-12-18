"""Summarise in-game feedback reports (format playtest-feedback/1).

  py -3 -B .agents/skills/playtest-triage/scripts/feedback_digest.py --latest 10
  py -3 -B .agents/skills/playtest-triage/scripts/feedback_digest.py --dir Saved/Playtest/Feedback
  py -3 -B .agents/skills/playtest-triage/scripts/feedback_digest.py path/to/report.zip
  py -3 -B .agents/skills/playtest-triage/scripts/feedback_digest.py --json
  py -3 -B .agents/skills/playtest-triage/scripts/feedback_digest.py --self-test

Reads the report zips written by the PlaytestFeedback plugin, newest first. The default folder is
Saved/Playtest/Feedback under the current project root (the nearest folder at or above the working
directory that holds a .uproject file or .git).

Zips are untrusted input. Nothing is extracted to disk: members are read in memory, report.json is
refused above 8 MiB, text members are capped, member names outside [A-Za-z0-9_.-] are ignored,
unknown fields are ignored and any schema other than playtest-feedback/1 is rejected for that zip
only. Displayed text has user-profile paths and e-mail addresses masked again.

Python 3.9 or later, standard library only. Other scripts can import read_report, iter_reports,
summarize and render from this file.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
import time
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Iterator

SCHEMA = "playtest-feedback/1"
JSON_LIMIT = 8 * 1024 * 1024        # report.json and JSON attachments
TEXT_LIMIT = 4 * 1024 * 1024        # text members are cut here (the plugin writes at most 4 MiB of log)
ZIP_LIMIT = 512 * 1024 * 1024       # whole zip file
MEMBER_LIMIT = 1024                 # entries in one zip
MESSAGE_SHOWN = 600                 # characters of message in the human output
INPUTS_SHOWN = 6
DEFAULT_SUBDIR = Path("Saved") / "Playtest" / "Feedback"
SAFE_NAME = re.compile(r"^[A-Za-z0-9_.-]{1,64}$")
UUID = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")
STEM_TIME = re.compile(r"^(\d{8}-\d{6})")
SHOTS = ("screenshot.png", "screenshot.jpg")
CLEAN_SHOT = "screenshot_clean.png"
DESK_FIELDS = ("id", "created_utc", "category", "message", "build.sha", "state.map")

# Display-time masking. The plugin scrubs at write time; this repeats the generic part so that a
# report from an older or misconfigured build does not leak a profile path into a terminal or a task.
_PROFILE_WIN = re.compile(r"([A-Za-z]):([\\/]+)Users([\\/]+)(?!<user>)[^\\/\s\"'<>|]+", re.IGNORECASE)
_PROFILE_NIX = re.compile(r"(?<![A-Za-z0-9_.-])/(home|Users)/(?!<user>)[^/\s\"'<>|]+")
_EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_CONTROL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f\x1b]")


class ReportError(Exception):
    """A report that cannot be read. The message is safe to print."""


# --- helpers -----------------------------------------------------------------------------------------------------------------

def scrub_text(text: str) -> str:
    """Mask user-profile paths and e-mail addresses, and drop terminal control characters."""
    out = _PROFILE_WIN.sub(lambda m: f"{m.group(1)}:{m.group(2)}Users{m.group(3)}<user>", text)
    out = _PROFILE_NIX.sub(lambda m: f"/{m.group(1)}/<user>", out)
    out = _EMAIL.sub("<email>", out)
    return _CONTROL.sub("?", out)


def _show(value: Any, limit: int = 200) -> str:
    """A field value as a short, single-line, masked string."""
    if value is None:
        return ""
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
    text = scrub_text(text.replace("\r", " ").replace("\n", " "))
    return text if len(text) <= limit else text[:limit - 1] + "…"


def get_path(obj: Any, dotted: str) -> Any:
    """obj['a']['b'] for 'a.b', or None when any step is missing or not an object."""
    for part in dotted.split("."):
        if not isinstance(obj, dict):
            return None
        obj = obj.get(part)
    return obj


def _number(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value)


def parse_utc(value: Any) -> float | None:
    """Seconds since the epoch for an ISO 8601 UTC time such as 2026-01-31T12:00:00.250Z."""
    if not isinstance(value, str):
        return None
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):(\d{2})(?:\.(\d{1,9}))?(Z|[+-]00:?00)?$", value.strip())
    if not m:
        return None
    try:
        moment = datetime(*(int(m.group(i)) for i in range(1, 7)), tzinfo=timezone.utc)
    except ValueError:
        return None
    fraction = float("0." + m.group(7)) if m.group(7) else 0.0
    return moment.timestamp() + fraction


def stem_time(name: str) -> float | None:
    """Local time encoded in a report file name (yyyyMMdd-HHmmss_...), as epoch seconds."""
    m = STEM_TIME.match(name)
    if not m:
        return None
    try:
        return time.mktime(time.strptime(m.group(1), "%Y%m%d-%H%M%S"))
    except (ValueError, OverflowError):
        return None


def project_root(start: Path | None = None) -> Path:
    """The nearest folder at or above start (default: working directory) with a .uproject or .git."""
    here = (start or Path.cwd()).resolve()
    for folder in (here, *here.parents):
        try:
            if any(folder.glob("*.uproject")) or (folder / ".git").exists():
                return folder
        except OSError:
            continue
    return here


def default_dir() -> Path:
    return project_root() / DEFAULT_SUBDIR


# --- zip reading -------------------------------------------------------------------------------------------------------------

def _members(zf: zipfile.ZipFile) -> dict[str, zipfile.ZipInfo]:
    infos = zf.infolist()
    if len(infos) > MEMBER_LIMIT:
        raise ReportError(f"more than {MEMBER_LIMIT} entries")
    found: dict[str, zipfile.ZipInfo] = {}
    for info in infos:
        if info.is_dir() or not SAFE_NAME.match(info.filename) or info.filename in found:
            continue  # nested, absolute, traversing, odd or repeated names are never read
        found[info.filename] = info
    return found


def _read_bytes(zf: zipfile.ZipFile, info: zipfile.ZipInfo, limit: int, cut: bool) -> tuple[bytes, bool]:
    """Read at most limit bytes. With cut=False a larger member is refused. Returns (data, truncated)."""
    if info.file_size > limit and not cut:
        raise ReportError(f"{info.filename} is larger than {limit // (1024 * 1024)} MiB")
    try:
        with zf.open(info) as stream:
            data = stream.read(limit + 1)  # the header size may lie: never trust it alone
    except (zipfile.BadZipFile, NotImplementedError, RuntimeError, OSError, EOFError, ValueError) as error:
        raise ReportError(f"{info.filename} cannot be read: {error}") from error
    if len(data) > limit:
        if not cut:
            raise ReportError(f"{info.filename} is larger than {limit // (1024 * 1024)} MiB")
        return data[:limit], True
    return data, False


def _open_zip(path: Path) -> zipfile.ZipFile:
    try:
        size = path.stat().st_size
    except OSError as error:
        raise ReportError(f"cannot open: {error.strerror or error}") from error
    if size > ZIP_LIMIT:
        raise ReportError(f"zip is larger than {ZIP_LIMIT // (1024 * 1024)} MiB")
    try:
        return zipfile.ZipFile(path)
    except (zipfile.BadZipFile, OSError) as error:
        raise ReportError(f"not a readable zip: {error}") from error


def _decode_json(data: bytes, name: str) -> Any:
    try:
        return json.loads(data.decode("utf-8-sig"))
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError) as error:
        raise ReportError(f"{name} is not valid JSON: {error}") from error


def read_member_text(path: Path | str, name: str, limit: int = TEXT_LIMIT) -> tuple[str, bool] | None:
    """(text, truncated) for a member of a report zip, or None when absent. Text is cut at limit bytes."""
    with _open_zip(Path(path)) as zf:
        info = _members(zf).get(name)
        if info is None:
            return None
        data, truncated = _read_bytes(zf, info, limit, cut=True)
    return data.decode("utf-8", errors="replace"), truncated


def read_member_json(path: Path | str, name: str, limit: int = JSON_LIMIT) -> Any:
    """Parsed JSON member of a report zip, or None when absent. Refused above limit bytes."""
    with _open_zip(Path(path)) as zf:
        info = _members(zf).get(name)
        if info is None:
            return None
        data, _ = _read_bytes(zf, info, limit, cut=False)
    return _decode_json(data, name)


def desk_problems(report: dict) -> list[str]:
    """Fields Studio Desk needs that are missing or malformed."""
    problems = []
    for field in DESK_FIELDS:
        value = get_path(report, field)
        if field == "id":
            if not (isinstance(value, str) and UUID.match(value)):
                problems.append("id is not a lower-case UUID")
        elif field == "created_utc":
            if parse_utc(value) is None:
                problems.append("created_utc is not ISO 8601 UTC")
        elif field == "message":
            if not isinstance(value, str):
                problems.append("message missing")
        elif not (isinstance(value, str) and value.strip()):
            problems.append(f"{field} missing")
    return problems


def read_report(path: Path | str, texts: Iterable[str] = (), jsons: Iterable[str] = ()) -> dict:
    """Read one report zip.

    Returns {"path", "file", "report" (report.json as a dict), "members" ({name: bytes}),
    "text" ({name: str} for requested text members that exist), "json" ({name: value} likewise),
    "truncated" (names cut at TEXT_LIMIT), "time" (epoch seconds), "warnings"}.
    Raises ReportError when the zip, report.json or its schema cannot be accepted.
    """
    path = Path(path)
    with _open_zip(path) as zf:
        members = _members(zf)
        info = members.get("report.json")
        if info is None:
            raise ReportError("no report.json")
        data, _ = _read_bytes(zf, info, JSON_LIMIT, cut=False)
        report = _decode_json(data, "report.json")
        if not isinstance(report, dict):
            raise ReportError("report.json is not an object")
        schema = report.get("schema")
        if schema != SCHEMA:
            shown = _show(schema, 60) if schema is not None else "(none)"
            raise ReportError(f"unsupported schema {shown}; this reader understands {SCHEMA} only")
        result: dict[str, Any] = {
            "path": str(path), "file": path.name, "report": report,
            "members": {name: i.file_size for name, i in members.items()},
            "text": {}, "json": {}, "truncated": [], "warnings": [],
        }
        for name in texts:
            if name in members:
                raw, cut = _read_bytes(zf, members[name], TEXT_LIMIT, cut=True)
                result["text"][name] = raw.decode("utf-8", errors="replace")
                if cut:
                    result["truncated"].append(name)
        for name in jsons:
            if name in members:
                try:
                    raw, _ = _read_bytes(zf, members[name], JSON_LIMIT, cut=False)
                    result["json"][name] = _decode_json(raw, name)
                except ReportError as error:
                    result["warnings"].append(str(error))
    warnings = result["warnings"]
    warnings.extend(f"Desk: {p}" for p in desk_problems(report))
    if not any(s in members for s in SHOTS):
        warnings.append("no screenshot")
    if CLEAN_SHOT not in members:
        warnings.append(f"no {CLEAN_SHOT} (tolerated: capture off, timed out or excluded)")
    listed = report.get("attachments")
    if isinstance(listed, list):
        for row in listed:
            name = row.get("name") if isinstance(row, dict) else None
            if isinstance(name, str) and name not in members:
                warnings.append(f"attachment {_show(name, 64)} listed but not in the zip")
    result["time"] = parse_utc(report.get("created_utc")) or stem_time(path.name) or _mtime(path)
    return result


def _mtime(path: Path) -> float:
    try:
        return path.stat().st_mtime
    except OSError:
        return 0.0


def iter_reports(directory: Path | str, texts: Iterable[str] = (), jsons: Iterable[str] = ()) -> Iterator[dict]:
    """Every *.zip in directory, newest first. Unreadable zips yield {"path", "file", "time", "error"}."""
    directory = Path(directory)
    if not directory.is_dir():
        return
    texts, jsons = tuple(texts), tuple(jsons)
    entries = []
    for path in directory.glob("*.zip"):
        if not path.is_file():
            continue
        try:
            entries.append(read_report(path, texts, jsons))
        except ReportError as error:
            entries.append({"path": str(path), "file": path.name, "error": str(error),
                            "time": stem_time(path.name) or _mtime(path)})
    entries.sort(key=lambda e: (e["time"], e["file"]), reverse=True)
    yield from entries


# --- summary -----------------------------------------------------------------------------------------------------------------

def summarize(entry: dict) -> dict:
    """The fields a triager reads first, as plain JSON-safe values. Text is masked and capped."""
    if "error" in entry:
        return {"file": entry["file"], "error": _show(entry["error"], 300)}
    report, members = entry["report"], entry["members"]
    tags = report.get("tags")
    perf = report.get("perf") if isinstance(report.get("perf"), dict) else {}
    inputs = report.get("inputs") if isinstance(report.get("inputs"), list) else []
    message = report.get("message") if isinstance(report.get("message"), str) else ""
    last_inputs = []
    for row in inputs[-INPUTS_SHOWN:]:
        if isinstance(row, dict):
            last_inputs.append({"key": _show(row.get("key"), 40), "ago_s": _number(row.get("ago_s"))})
    return {
        "file": entry["file"],
        "id": _show(report.get("id"), 64),
        "created_utc": _show(report.get("created_utc"), 40),
        "category": _show(report.get("category"), 50),
        "severity": _show(report.get("severity"), 50),
        "tags": [_show(t, 64) for t in tags[:32]] if isinstance(tags, list) else [],
        "source": _show(report.get("source"), 40),
        "build_sha": _show(get_path(report, "build.sha"), 64),
        "branch": _show(get_path(report, "build.branch"), 80),
        "config": _show(get_path(report, "build.config"), 40),
        "map": _show(get_path(report, "state.map"), 120),
        "match_time_s": _number(get_path(report, "state.match_time_s")),
        "message": scrub_text(message[:4000]),
        "screenshot": any(s in members for s in SHOTS),
        "screenshot_clean": CLEAN_SHOT in members,
        "attachments": [{"name": n, "bytes": b} for n, b in members.items() if n != "report.json"],
        "worst_frame_ms": _number(perf.get("worst_frame_ms")),
        "hitches_50": _number(perf.get("hitches_50")),
        "inputs": last_inputs,
        "warnings": [_show(w, 200) for w in entry.get("warnings", [])],
    }


def _fmt(value: float | None, digits: int = 2) -> str:
    return "?" if value is None else f"{value:.{digits}f}".rstrip("0").rstrip(".")


def render(s: dict) -> str:
    """Human-readable Markdown block for one summary."""
    if "error" in s:
        return f"## {s['file']}\n\n- NOT READ: {s['error']}"
    message = s["message"].replace("\r", " ").replace("\n", " ").strip()
    if len(message) > MESSAGE_SHOWN:
        message = message[:MESSAGE_SHOWN - 1] + "…"
    clean = "yes" if s["screenshot_clean"] else "missing (tolerated)"
    out = [f"## {s['file']}", ""]
    out.append(f"- id {s['id'] or '?'}, created {s['created_utc'] or '?'}, source {s['source'] or '?'}")
    out.append(f"- {s['category'] or '?'} / {s['severity'] or '?'}; tags: {', '.join(s['tags']) or 'none'}")
    out.append(f"- build.sha {s['build_sha'] or '?'}" + (f" ({s['branch']}, {s['config']})" if s['branch'] or s['config'] else ""))
    out.append(f"- map {s['map'] or '?'} at match_time_s {_fmt(s['match_time_s'], 3)}")
    out.append(f"- message: {message or '(none)'}")
    out.append(f"- screenshot.png {'yes' if s['screenshot'] else 'MISSING'}; screenshot_clean.png {clean}")
    out.append("- attachments: " + (", ".join(f"{a['name']} ({a['bytes']} B)" for a in s["attachments"]) or "none"))
    out.append(f"- perf: worst_frame_ms {_fmt(s['worst_frame_ms'])}, hitches_50 {_fmt(s['hitches_50'], 0)}")
    out.append("- last inputs: " + (", ".join(f"{i['key']} ({_fmt(i['ago_s'])} s ago)" for i in s["inputs"]) or "none"))
    for warning in s["warnings"]:
        out.append(f"- note: {warning}")
    return "\n".join(out)


# --- self-test ---------------------------------------------------------------------------------------------------------------

def fixture_report(**changes: Any) -> dict:
    """A complete, valid report.json object for tests. Keyword arguments replace top-level fields."""
    report = {
        "schema": SCHEMA,
        "id": "0f8e2b7c-4d1a-4c3b-9a6e-1b2c3d4e5f60",
        "created_utc": "2026-01-31T12:00:00.250Z",
        "category": "bug", "severity": "major", "tags": ["visual_glitch"],
        "message": "Enemy health bar stays after defeat",
        "source": "hotkey",
        "build": {"sha": "a" * 40, "branch": "main", "date": "2026-01-31", "version": "1.0", "config": "Development"},
        "install_id": "11111111-2222-4333-8444-555555555555",
        "session_id": "66666666-7777-4888-9999-000000000000",
        "platform": {"os": "Windows", "rhi": "D3D12", "ram_gb": 32},
        "state": {"map": "L_Arena", "match_time_s": 42.5, "map_seed": None, "mygame": {"version": 1}},
        "perf": {"fps": [60, 59], "frame_ms": [16.6, 17.0], "hitches_50": 2, "worst_frame_ms": 81.25},
        "inputs": [{"key": "W", "ago_s": 1.5}, {"key": "SpaceBar", "ago_s": 0.25}],
        "privacy": {"scrubbed": True, "consent_version": 0},
    }
    report.update(changes)
    return report


def write_fixture(path: Path, report: Any, members: dict[str, bytes] | None = None, raw_json: bytes | None = None) -> Path:
    """Write a report zip the way the plugin lays it out (report.json first, deflated)."""
    members = {"screenshot.png": b"\x89PNG\r\n\x1a\nfixture", CLEAN_SHOT: b"\x89PNG\r\n\x1a\nclean",
               "recent.log": b"-0.500 f100 LogTemp: Combat hit\n"} if members is None else members
    body = raw_json if raw_json is not None else json.dumps(report).encode("utf-8")
    if isinstance(report, dict) and raw_json is None:
        report = dict(report, attachments=[{"name": n, "bytes": len(b)} for n, b in members.items()])
        body = json.dumps(report).encode("utf-8")
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("report.json", body)
        for name, data in members.items():
            zf.writestr(name, data)
    return path


def self_test() -> int:
    passed = 0

    def check(ok: bool, what: str) -> None:
        nonlocal passed
        if not ok:
            print(f"feedback_digest self-test FAILED {what}")
            sys.exit(1)
        passed += 1

    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        good = write_fixture(root / "20260131-120000_0f8e2b7c.zip", fixture_report(extra_field={"future": 1}))
        entry = read_report(good, texts=("recent.log",))
        report = entry["report"]
        check(UUID.match(report["id"]) is not None and desk_problems(report) == [], "Desk fields present")
        check(get_path(report, "build.sha") == "a" * 40 and get_path(report, "state.map") == "L_Arena"
              and report["category"] == "bug" and report["message"].startswith("Enemy"), "Desk field values")
        check("extra_field" not in summarize(entry) and summarize(entry)["worst_frame_ms"] == 81.25, "unknown fields ignored")
        check(entry["text"]["recent.log"].startswith("-0.500 f100"), "recent.log read in memory")

        broken = fixture_report(id="NOT-A-UUID", build={"sha": ""})
        del broken["state"]
        problems = desk_problems(broken)
        check(len(problems) == 3, "missing Desk fields flagged")

        big = root / "20260131-110000_bigjson0.zip"
        padding = b" " * (JSON_LIMIT + 16)
        write_fixture(big, None, raw_json=b'{"schema":"' + SCHEMA.encode() + b'","pad":"' + padding + b'"}')
        check(big.stat().st_size < 1024 * 1024, "8 MiB fixture compresses small")
        try:
            read_report(big)
            check(False, "8 MiB JSON limit enforced")
        except ReportError as error:
            check("8 MiB" in str(error), "8 MiB JSON limit enforced")

        newer = write_fixture(root / "20260131-130000_newer000.zip", fixture_report(schema="playtest-feedback/2"))
        unversioned = fixture_report()
        del unversioned["schema"]
        write_fixture(root / "20260131-130500_noschema.zip", unversioned)
        try:
            read_report(newer)
            check(False, "schema playtest-feedback/2 rejected")
        except ReportError as error:
            check("playtest-feedback/2" in str(error) and SCHEMA in str(error), "schema playtest-feedback/2 rejected")

        no_clean = write_fixture(root / "20260131-090000_noclean0.zip",
                                 fixture_report(created_utc="2026-01-31T09:00:00.000Z"),
                                 members={"screenshot.png": b"\x89PNG\r\n\x1a\nshot"})
        nc = summarize(read_report(no_clean))
        check(nc["screenshot"] and not nc["screenshot_clean"] and "missing (tolerated)" in render(nc)
              and any("tolerated" in w for w in nc["warnings"]), "missing screenshot_clean.png tolerated")

        # File names in one order, created_utc in another: ordering follows created_utc.
        write_fixture(root / "20260131-080000_late0000.zip", fixture_report(created_utc="2026-01-31T14:00:00.000Z",
                                                                             id="22222222-2222-4222-8222-222222222222"))
        evil = root / "20260131-070000_evil0000.zip"
        with zipfile.ZipFile(evil, "w") as zf:
            zf.writestr("report.json", json.dumps(fixture_report(created_utc="2026-01-31T07:00:00.000Z")))
            zf.writestr("../escape.txt", "x")
            zf.writestr("nested/inner.txt", "y")
        listing = list(iter_reports(root))
        ok = [e for e in listing if "error" not in e]
        failed = {e["file"] for e in listing if "error" in e}
        check(failed == {big.name, newer.name, "20260131-130500_noschema.zip"} and len(ok) == 4,
              "gated zips reported, others still read")
        check([e["file"] for e in ok] == ["20260131-080000_late0000.zip", good.name, no_clean.name, evil.name],
              "ordering newest first")
        evil_entry = next(e for e in ok if e["file"] == evil.name)
        check(set(evil_entry["members"]) == {"report.json"} and sorted(p.name for p in root.iterdir() if not p.suffix == ".zip") == [],
              "unsafe member names ignored, nothing extracted")

        long_log = root / "20260131-060000_longlog0.zip"
        write_fixture(long_log, fixture_report(created_utc="2026-01-31T06:00:00.000Z"),
                      members={"screenshot.png": b"x", "recent.log": b"a" * (TEXT_LIMIT + 10)})
        ll = read_report(long_log, texts=("recent.log",))
        check(len(ll["text"]["recent.log"]) == TEXT_LIMIT and ll["truncated"] == ["recent.log"], "text members capped")

        profile = "%s:%sUsers%s%s%sMyGame" % ("D", "\\", "\\", "tester", "\\")
        mail = "%s@%s" % ("alice", "example.com")
        leaky = scrub_text(f"crash in {profile}\\Saved and {'/'.join(('', 'home', 'tester', 'x'))}, mail {mail}\x1b[2J")
        check("tester" not in leaky and mail not in leaky and "<user>" in leaky and "<email>" in leaky
              and "\x1b" not in leaky, "display masks profile paths, e-mail and control characters")

        text = render(summarize(entry))
        check(all(part in text for part in ("0f8e2b7c-4d1a", "2026-01-31T12:00:00.250Z", "bug / major", "build.sha " + "a" * 40,
                                            "map L_Arena at match_time_s 42.5", "worst_frame_ms 81.25", "hitches_50 2",
                                            "SpaceBar (0.25 s ago)", "screenshot_clean.png yes")), "human output fields")
        dumped = {d["file"]: d for d in json.loads(json.dumps([summarize(e) for e in listing]))}
        check(len(dumped) == 7 and "error" in dumped[big.name] and dumped[good.name]["build_sha"] == "a" * 40,
              "JSON output serialisable")
    print(f"feedback_digest self-test PASS {passed}")
    return 0


# --- command line ------------------------------------------------------------------------------------------------------------

def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("zips", nargs="*", help="report zips to read instead of a folder")
    parser.add_argument("--dir", help="report folder (default: <project>/Saved/Playtest/Feedback)")
    parser.add_argument("--latest", type=int, default=10, help="newest N reports (0 = all; default 10)")
    parser.add_argument("--json", action="store_true", help="print summaries as JSON")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)
    if args.self_test:
        return self_test()
    if args.zips:
        entries = []
        for name in args.zips:
            try:
                entries.append(read_report(name))
            except ReportError as error:
                entries.append({"path": name, "file": Path(name).name, "error": str(error), "time": 0.0})
        entries.sort(key=lambda e: e["time"], reverse=True)
    else:
        folder = Path(args.dir) if args.dir else default_dir()
        entries = list(iter_reports(folder))
        if not entries:
            print(f"No feedback reports found in {scrub_text(str(folder))}.")
            return 0
    if args.latest > 0:
        entries = entries[:args.latest]
    summaries = [summarize(e) for e in entries]
    for s in summaries:
        if "error" in s:
            print(f"{s['file']}: {s['error']}", file=sys.stderr)
    if args.json:
        print(json.dumps(summaries, indent=2, ensure_ascii=False))
    else:
        print("\n\n".join(render(s) for s in summaries))
    return 1 if any("error" in s for s in summaries) else 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(errors="replace")
        except (AttributeError, ValueError):
            pass
    sys.exit(main())
