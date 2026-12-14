"""Live playtest data from the project's own playtest backend (Supabase), on Studio Desk's pages.

Studio Desk signs in with your dashboard account and keeps only the sign-in's refresh token,
encrypted for this Windows user. Rows are read on this PC. Screenshots and files pass through
this server, so the page never sees a token or a storage link.

sources.json, per project:
  "playtest": {"url": "https://<ref>.supabase.co", "key": "<publishable key>",
               "adminCheck": "is_dashboard_admin", "crashes": "https://<org>.sentry.io/...",
               "replayHint": "How to watch a replay."}
"""

import base64
import ctypes
import hashlib
import http.client
import io
import json
import os
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
from pathlib import PurePosixPath

from flask import Response, abort, jsonify, request, send_file
from PIL import Image

PAGE = 1000
MAX_ROWS = 20000
# Rows stay fresh this long. Refresh reads them again.
TTL = 300
MAX_FILE = 60_000_000
MAX_IMAGE = 25_000_000
MATCH_COLS = (
    "id,session_id,install_id,build_sha,started_at,ended_at,map,mode,map_seed,faction,"
    "difficulty,teams,outcome,decision,duration_s,sim_time_s,fps_p1,fps_p5,fps_p50,fps_p95,"
    "frame_ms_avg,gt_ms_p50,rt_ms_p50,rhi_ms_p50,gpu_ms_p50,gpu_ms_p95,hitches_50,hitches_100,"
    "worst_frame_ms,cpu_pct_avg,ram_peak_mb,vram_peak_mb,max_soldiers,max_buildings,"
    "overhead_ms,received_at"
)
FEEDBACK_COLS = (
    "id,session_id,install_id,build_sha,created_at,category,message,map,match_time_s,"
    "zip_path,screenshot_path,received_at"
)
# Table: (columns, newest first by, tie-breaker for stable pages). Big columns load on demand.
TABLES = {
    "sessions": ("*", "started_at", "id"),
    "session_ends": ("*", "ended_at", "session_id"),
    "matches": (MATCH_COLS, "started_at", "id"),
    "feedback": (FEEDBACK_COLS, "created_at", "id"),
    "uploads": ("*", "created_at", "id"),
}
# Largest screenshot decoded for a thumbnail: an 8K capture is about 33 million pixels.
MAX_PIXELS = 40_000_000
# After a failed reload, old rows are served this long before the backend is asked again.
BACKOFF = 60
# File types a download may keep. Anything else is saved as .bin, so nothing runs on a click.
SAFE_TYPES = (
    ".zip",
    ".rtsreplay",
    ".replay",
    ".log",
    ".txt",
    ".json",
    ".png",
    ".jpg",
    ".jpeg",
)
UUID = re.compile(r"[0-9a-fA-F]{8}-(?:[0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}")
FILE_KEY = re.compile(r"[0-9a-f]{20}")
ORIGIN = re.compile(r"https://[A-Za-z0-9.-]{1,200}(?::\d{1,5})?")
NAME = re.compile(r"[a-z_][a-z0-9_]{0,62}")


class BackendError(Exception):
    def __init__(self, message, status=0):
        super().__init__(message)
        self.status = status


class SignedOut(BackendError):
    def __init__(self, message):
        super().__init__(message, 401)


def backend(opts):
    """The project's playtest backend from sources.json, or None when it isn't set up."""
    c = opts.get("playtest") if isinstance(opts, dict) else None
    if not isinstance(c, dict):
        return None
    url = str(c.get("url", "")).rstrip("/")
    key = c.get("key")
    admin = c.get("adminCheck", "")
    crashes = c.get("crashes", "")
    if (
        not ORIGIN.fullmatch(url)
        or not isinstance(key, str)
        or not 0 < len(key) <= 400
        or not isinstance(admin, str)
        or (admin and not NAME.fullmatch(admin))
    ):
        return None
    return {
        "url": url,
        "key": key,
        "adminCheck": admin,
        "ref": urllib.parse.urlsplit(url).hostname,
        "crashes": crashes
        if isinstance(crashes, str) and ORIGIN.match(crashes) and len(crashes) < 500
        else "",
        "replayHint": str(c.get("replayHint", ""))[:300],
    }


def http(method, url, headers, body=None, timeout=25, stream=False):
    """One call to the backend. Errors come back as BackendError with a readable message."""
    data = None if body is None else json.dumps(body).encode()
    if data is not None:
        headers = {**headers, "Content-Type": "application/json"}
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        r = urllib.request.urlopen(req, timeout=timeout)
    except urllib.error.HTTPError as e:
        try:
            info = json.loads(e.read(4000) or b"{}")
        except ValueError:
            info = {}
        if not isinstance(info, dict):
            info = {}
        message = (
            info.get("error_description")
            or info.get("msg")
            or info.get("message")
            or info.get("error")
            or f"The playtest backend answered {e.code}."
        )
        raise BackendError(str(message)[:300], e.code) from None
    except (OSError, ValueError, http.client.HTTPException):
        raise BackendError(OFFLINE) from None
    if stream:
        return r
    try:
        with r:
            return r.read(MAX_FILE + 1)
    except (OSError, ValueError, http.client.HTTPException):
        raise BackendError(OFFLINE) from None


OFFLINE = "Can't reach the playtest backend. Check the internet connection."


def read_stream(r, size):
    """Read a streamed download; a dropped connection becomes a BackendError."""
    try:
        return r.read(size)
    except (OSError, ValueError, http.client.HTTPException):
        raise BackendError(OFFLINE) from None


# --- the sign-in, kept as an encrypted refresh token -------------------------------------------


class _Blob(ctypes.Structure):
    _fields_ = [("size", ctypes.c_uint32), ("data", ctypes.POINTER(ctypes.c_ubyte))]


def _dpapi(data, protect):
    """Encrypt or decrypt for the signed-in Windows user. Other systems keep plain bytes."""
    if os.name != "nt":
        return data
    crypt = ctypes.WinDLL("crypt32")
    kernel = ctypes.WinDLL("kernel32")
    fn = crypt.CryptProtectData if protect else crypt.CryptUnprotectData
    fn.argtypes = [
        ctypes.POINTER(_Blob),
        ctypes.c_void_p,
        ctypes.c_void_p,
        ctypes.c_void_p,
        ctypes.c_void_p,
        ctypes.c_uint32,
        ctypes.POINTER(_Blob),
    ]
    fn.restype = ctypes.c_int
    kernel.LocalFree.argtypes = [ctypes.c_void_p]
    kernel.LocalFree.restype = ctypes.c_void_p
    buf = ctypes.create_string_buffer(data, len(data))
    src = _Blob(len(data), ctypes.cast(buf, ctypes.POINTER(ctypes.c_ubyte)))
    out = _Blob()
    # 1 = never show a prompt.
    if not fn(ctypes.byref(src), None, None, None, None, 1, ctypes.byref(out)):
        raise OSError("Windows couldn't read the saved sign-in.")
    try:
        return ctypes.string_at(out.data, out.size)
    finally:
        kernel.LocalFree(ctypes.cast(out.data, ctypes.c_void_p))


class Store:
    """Saved sign-ins per backend: the email and the refresh token, encrypted."""

    def __init__(self, path):
        self.path = path
        self.lock = threading.RLock()
        self.access = {}

    def _read(self):
        try:
            data = json.loads(self.path.read_text("utf8"))
            return data if isinstance(data, dict) else {}
        except (OSError, ValueError):
            return {}

    def _write(self, data):
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=1), "utf8")
        tmp.replace(self.path)

    def get(self, ref):
        with self.lock:
            entry = self._read().get(ref)
            if not isinstance(entry, dict):
                return None
            try:
                raw = base64.b64decode(entry["token"])
                token = (_dpapi(raw, False) if entry.get("dpapi") else raw).decode()
            except (KeyError, TypeError, ValueError, OSError):
                return None
            return {"email": str(entry.get("email", "")), "refresh": token}

    def put(self, ref, email, refresh):
        with self.lock:
            protected = os.name == "nt"
            raw = refresh.encode()
            data = self._read()
            data[ref] = {
                "email": email,
                "dpapi": protected,
                "token": base64.b64encode(
                    _dpapi(raw, True) if protected else raw
                ).decode(),
            }
            self._write(data)

    def drop(self, ref):
        with self.lock:
            self.access.pop(ref, None)
            data = self._read()
            if data.pop(ref, None) is not None:
                self._write(data)


def _auth(b, grant, body):
    raw = http(
        "POST",
        b["url"] + "/auth/v1/token?grant_type=" + grant,
        {"apikey": b["key"]},
        body,
    )
    try:
        data = json.loads(raw)
        assert isinstance(data["access_token"], str)
        assert isinstance(data["refresh_token"], str)
        return data
    except (ValueError, KeyError, TypeError, AssertionError):
        raise BackendError("The playtest backend sent an unexpected answer.") from None


def _remember(b, store, data, email):
    store.access[b["ref"]] = (
        data["access_token"],
        time.time() + max(60, int(data.get("expires_in") or 3600)),
    )
    store.put(b["ref"], email, data["refresh_token"])


def token(b, store, fresh=False):
    """A valid access token, refreshed when needed. SignedOut when there is no usable sign-in."""
    with store.lock:
        known = store.access.get(b["ref"])
        if known and not fresh and known[1] > time.time() + 60:
            return known[0]
        saved = store.get(b["ref"])
        if not saved:
            raise SignedOut("Sign in to see live playtest data.")
        try:
            data = _auth(b, "refresh_token", {"refresh_token": saved["refresh"]})
        except BackendError as e:
            if e.status in (400, 401, 403):
                store.drop(b["ref"])
                raise SignedOut(
                    "Your playtest sign-in expired. Sign in again."
                ) from None
            raise
        _remember(b, store, data, saved["email"])
        return data["access_token"]


def _headers(b, access):
    return {
        "apikey": b["key"],
        "Authorization": "Bearer " + access,
        "Accept": "application/json",
    }


def authed(b, store, call):
    """Run call(access token); after a 401 the token is refreshed once and the call repeated."""
    try:
        return call(token(b, store))
    except BackendError as e:
        if e.status != 401:
            raise
    return call(token(b, store, fresh=True))


def sign_in(b, store, email, password):
    try:
        data = _auth(b, "password", {"email": email, "password": password})
    except BackendError as e:
        if e.status in (400, 401):
            raise BackendError("Wrong email or password.", e.status) from None
        raise
    if b["adminCheck"]:
        try:
            allowed = json.loads(
                http(
                    "POST",
                    b["url"] + "/rest/v1/rpc/" + b["adminCheck"],
                    _headers(b, data["access_token"]),
                    {},
                )
            )
        except ValueError:
            allowed = False
        if allowed is not True:
            raise BackendError(
                "This account can’t read playtest data. Ask the backend owner to add it as a dashboard admin."
            )
    with store.lock:
        _remember(b, store, data, email)


def sign_out(b, store):
    """End the session on the backend too, so a copied token stops working. True when it did."""
    ended = False
    try:
        # After a restart or an idle hour there is no live token: refresh one first.
        access = token(b, store)
        http(
            "POST",
            b["url"] + "/auth/v1/logout?scope=local",
            _headers(b, access),
            {},
            timeout=8,
        )
        ended = True
    except BackendError:
        pass
    store.drop(b["ref"])
    return ended


# --- rows, cached per backend ------------------------------------------------------------------


def file_key(bucket, path):
    return hashlib.sha256((str(bucket) + "/" + str(path)).encode()).hexdigest()[:20]


def _read_table(b, store, name):
    cols, order, tie = TABLES[name]
    rows = []
    for offset in range(0, MAX_ROWS, PAGE):
        query = urllib.parse.urlencode(
            {
                "select": cols,
                "order": order + ".desc," + tie + ".asc",
                "limit": PAGE,
                "offset": offset,
            }
        )
        raw = authed(
            b,
            store,
            lambda access, q=query: http(
                "GET", b["url"] + "/rest/v1/" + name + "?" + q, _headers(b, access)
            ),
        )
        try:
            page = json.loads(raw)
        except ValueError:
            raise BackendError("The playtest backend sent unreadable rows.") from None
        if not isinstance(page, list):
            raise BackendError("The playtest backend sent unreadable rows.")
        rows.extend(x for x in page if isinstance(x, dict))
        if len(page) < PAGE:
            break
    return rows


def read_all(b, store):
    token(b, store)
    with ThreadPoolExecutor(max_workers=len(TABLES)) as pool:
        tables = dict(zip(TABLES, pool.map(lambda n: _read_table(b, store, n), TABLES)))
    files = {}
    for u in tables["uploads"]:
        if u.get("bucket") and u.get("path"):
            files[file_key(u["bucket"], u["path"])] = (u["bucket"], u["path"])
    for f in tables["feedback"]:
        if f.get("zip_path"):
            files[file_key("feedback", f["zip_path"])] = ("feedback", f["zip_path"])
    return {
        "tables": tables,
        "feedback": {str(f.get("id")): f for f in tables["feedback"]},
        "matches": {str(m.get("id")) for m in tables["matches"]},
        "files": files,
    }


def page_rows(cache):
    """What the pages need. Storage paths stay here; files are named by a key."""
    t = cache["tables"]
    return {
        "sessions": t["sessions"],
        "ends": t["session_ends"],
        "matches": t["matches"],
        "feedback": [
            {
                **{
                    k: f.get(k)
                    for k in (
                        "id",
                        "session_id",
                        "install_id",
                        "build_sha",
                        "created_at",
                        "category",
                        "message",
                        "map",
                        "match_time_s",
                    )
                },
                "shot": bool(f.get("screenshot_path")),
                "zip": file_key("feedback", f["zip_path"]) if f.get("zip_path") else "",
            }
            for f in t["feedback"]
        ],
        "uploads": [
            {
                "key": file_key(u.get("bucket"), u.get("path")),
                "session_id": u.get("session_id"),
                "kind": u.get("kind"),
                "size_bytes": u.get("size_bytes"),
                "created_at": u.get("created_at"),
                "name": str(u.get("path") or "").rsplit("/", 1)[-1][:120],
            }
            for u in t["uploads"]
            if u.get("bucket") and u.get("path")
        ],
    }


class Rows:
    def __init__(self, store):
        self.store = store
        self.data = {}
        self.locks = {}
        self.failed = {}
        self.guard = threading.Lock()

    def get(self, b, refresh=False):
        """(cache, loaded time, problem). Old rows stay visible when a reload fails.

        After a failure the old rows are served for BACKOFF seconds without asking again, so a
        backend that stopped answering can't tie up every server thread.
        """
        with self.guard:
            lock = self.locks.setdefault(b["ref"], threading.Lock())
        with lock:
            have = self.data.get(b["ref"])
            if have and not refresh and time.time() - have[1] < TTL:
                return have[0], have[1], ""
            last = self.failed.get(b["ref"])
            if have and last and time.time() - last[0] < BACKOFF:
                return have[0], have[1], last[1]
            try:
                cache = read_all(b, self.store)
            except BackendError as e:
                self.failed[b["ref"]] = (time.time(), str(e))
                if have:
                    return have[0], have[1], str(e)
                raise
            self.failed.pop(b["ref"], None)
            self.data[b["ref"]] = (cache, time.time())
            return cache, self.data[b["ref"]][1], ""

    def known(self, b):
        have = self.data.get(b["ref"])
        return have[0] if have else None

    def drop(self, b):
        self.data.pop(b["ref"], None)
        self.failed.pop(b["ref"], None)


# --- pages -------------------------------------------------------------------------------------


def attach(app, home, get, settings, check, field):
    """Register the playtest endpoints. Returns known(p, report_id) for report triage."""
    store = Store(home / "playtest-auth.json")
    rows = Rows(store)
    shots = OrderedDict()
    shots_lock = threading.Lock()

    def current(pid):
        p = get(pid)
        b = backend(settings(p))
        if not b:
            abort(404)
        return p, b

    def loaded(b):
        """Rows for file and picture lookups: the ones already read, else read them once."""
        cache = rows.known(b)
        if cache:
            return cache
        try:
            return rows.get(b)[0]
        except BackendError as e:
            abort(400, description=str(e))

    def download(b, bucket, path):
        quoted = urllib.parse.quote(path, safe="/")
        return authed(
            b,
            store,
            lambda access: http(
                "GET",
                b["url"] + "/storage/v1/object/authenticated/" + bucket + "/" + quoted,
                _headers(b, access),
                stream=True,
                timeout=60,
            ),
        )

    @app.get("/api/<pid>/playtest")
    def playtest(pid):
        p = get(pid)
        b = backend(settings(p))
        if not b:
            return jsonify(configured=False)
        info = {
            "configured": True,
            "crashes": b["crashes"],
            "replayHint": b["replayHint"],
        }
        saved = store.get(b["ref"])
        if not saved:
            return jsonify({**info, "signedIn": False})
        try:
            cache, at, problem = rows.get(b, "refresh" in request.args)
        except SignedOut as e:
            return jsonify({**info, "signedIn": False, "problem": str(e)})
        except BackendError as e:
            return jsonify(
                {**info, "signedIn": True, "email": saved["email"], "problem": str(e)}
            )
        return jsonify(
            {
                **info,
                "signedIn": True,
                "email": saved["email"],
                "loadedAt": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(at)),
                "problem": problem,
                **page_rows(cache),
            }
        )

    @app.post("/api/<pid>/playtest/signin")
    def playtest_signin(pid):
        d = request.get_json()
        _, b = current(pid)
        email = field(d, "email", 320)
        password = d.get("password")
        check(
            "@" in email and isinstance(password, str) and 0 < len(password) <= 500,
            "Enter your email and password.",
        )
        try:
            sign_in(b, store, email, password)
        except BackendError as e:
            abort(400, description=str(e))
        rows.drop(b)
        return jsonify(signedIn=True, email=email)

    @app.post("/api/<pid>/playtest/signout")
    def playtest_signout(pid):
        _, b = current(pid)
        ended = sign_out(b, store)
        rows.drop(b)
        with shots_lock:
            shots.clear()
        return jsonify(signedIn=False, ended=ended)

    @app.get("/api/<pid>/playtest/shot/<fid>")
    def playtest_shot(pid, fid):
        _, b = current(pid)
        check(bool(UUID.fullmatch(fid)), "Unknown report.")
        large = "full" in request.args
        key = (b["ref"], fid, large)
        with shots_lock:
            if key in shots:
                shots.move_to_end(key)
                return send_file(io.BytesIO(shots[key]), mimetype="image/jpeg")
        f = loaded(b)["feedback"].get(fid)
        if not f or not f.get("screenshot_path"):
            abort(404)
        try:
            with download(b, "screenshots", f["screenshot_path"]) as r:
                blob = read_stream(r, MAX_IMAGE + 1)
        except BackendError:
            abort(404)
        if len(blob) > MAX_IMAGE:
            abort(404)
        size = (1600, 1000) if large else (400, 245)
        try:
            # Anyone with the game's public key can upload, so only plain screenshots of a sane
            # size are decoded.
            with Image.open(io.BytesIO(blob), formats=("PNG", "JPEG")) as img:
                if img.width * img.height > MAX_PIXELS:
                    abort(404)
                if img.format == "JPEG":
                    img.draft("RGB", size)
                img.thumbnail(size)
                out = io.BytesIO()
                img.convert("RGB").save(out, "JPEG", quality=88)
        except (OSError, ValueError, MemoryError, Image.DecompressionBombError):
            abort(404)
        with shots_lock:
            shots[key] = out.getvalue()
            while len(shots) > 300:
                shots.popitem(last=False)
        return send_file(io.BytesIO(out.getvalue()), mimetype="image/jpeg")

    @app.get("/api/<pid>/playtest/file/<key>")
    def playtest_file(pid, key):
        _, b = current(pid)
        check(bool(FILE_KEY.fullmatch(key)), "Unknown file.")
        where = loaded(b)["files"].get(key)
        if not where:
            abort(404)
        bucket, path = where
        try:
            r = download(b, bucket, path)
        except BackendError as e:
            abort(400, description=str(e))
        # Uploaders choose paths. Keep only known file types, so a download never runs anything.
        stored = PurePosixPath(path)
        kind = stored.suffix.lower() if stored.suffix.lower() in SAFE_TYPES else ".bin"
        name = (re.sub(r"[^A-Za-z0-9_-]", "_", stored.stem)[:100] or "file") + kind

        def chunks():
            with r:
                sent = 0
                while sent <= MAX_FILE:
                    try:
                        part = read_stream(r, 65536)
                    except BackendError:
                        # Too late for an error page: the download just ends early.
                        break
                    if not part:
                        break
                    sent += len(part)
                    yield part

        return Response(
            chunks(),
            mimetype="application/octet-stream",
            headers={"Content-Disposition": 'attachment; filename="' + name + '"'},
        )

    def one(b, table, column, rid):
        check(bool(UUID.fullmatch(rid)), "Unknown row.")
        query = urllib.parse.urlencode({"select": column, "id": "eq." + rid})
        try:
            raw = authed(
                b,
                store,
                lambda access: http(
                    "GET",
                    b["url"] + "/rest/v1/" + table + "?" + query,
                    _headers(b, access),
                ),
            )
            found = json.loads(raw)
        except BackendError as e:
            abort(400, description=str(e))
        except ValueError:
            abort(400, description="The playtest backend sent an unreadable row.")
        return found[0].get(column) if isinstance(found, list) and found else None

    @app.get("/api/<pid>/playtest/match/<mid>")
    def playtest_match(pid, mid):
        _, b = current(pid)
        if mid not in loaded(b)["matches"]:
            abort(404)
        return jsonify(timeline=one(b, "matches", "timeline", mid))

    @app.get("/api/<pid>/playtest/state/<fid>")
    def playtest_state(pid, fid):
        _, b = current(pid)
        if fid not in loaded(b)["feedback"]:
            abort(404)
        return jsonify(state=one(b, "feedback", "state", fid))

    def known(p, key):
        b = backend(settings(p))
        cache = rows.known(b) if b else None
        return bool(cache and key in cache["feedback"])

    return known
