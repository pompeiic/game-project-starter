"""Narrow T3 RPC adapter for coordinator requests, model overrides and attachments.

Only the local T3 CLI issues sessions. No bearer, websocket ticket, signed upload
URL or raw projection is returned to the browser or written to disk.
"""

import contextlib
import json
import mimetypes
import os
import re
import subprocess
import threading
import time
import urllib.parse
import urllib.request
from pathlib import Path
from uuid import uuid4

from websockets.exceptions import WebSocketException
from websockets.sync.client import connect

import desk_tools as desk


class NativeError(Exception):
    """No detail from the underlying transport is safe for the client."""


class Rejected(NativeError):
    """T3 answered no, so nothing was sent."""


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


_http = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
_session_lock = threading.Lock()
_read_session = None
_cache_lock = threading.Lock()
_catalog = None


def _origin():
    home = Path(os.environ.get("T3CODE_HOME") or Path.home() / ".t3")
    marker = json.loads((home / "userdata/server-runtime.json").read_bytes())
    origin = marker["origin"]
    if not re.fullmatch(r"http://127\.0\.0\.1:\d{1,5}", origin):
        raise NativeError
    return origin


def _session(origin, write):
    global _read_session
    with _session_lock:
        if not write and _read_session:
            server, expires, token = _read_session
            if server == origin and time.monotonic() < expires:
                return token
        cli = desk.cli()
        if not cli:
            raise NativeError
        scopes = ["--scope", "orchestration:read"]
        if write:
            scopes.extend(["--scope", "orchestration:operate"])
        token = (
            subprocess.check_output(
                [
                    cli,
                    "auth",
                    "session",
                    "issue",
                    "--ttl",
                    "1m" if write else "5m",
                    *scopes,
                    "--label",
                    "StudioDesk",
                    "--token-only",
                ],
                timeout=10,
                creationflags=desk.FLAGS,
                stderr=subprocess.DEVNULL,
            )
            .decode()
            .strip()
        )
        if not write:
            _read_session = (origin, time.monotonic() + 240, token)
        return token


def _ticket(origin, write):
    global _read_session
    auth = {"Authorization": "Bearer " + _session(origin, write)}
    request = urllib.request.Request(
        origin + "/api/auth/websocket-ticket/rpc", data=b"", headers=auth
    )
    try:
        with _http.open(request, timeout=6) as result:
            return urllib.parse.quote(json.load(result)["ticket"], safe="")
    except OSError:
        if not write:
            _read_session = None
        raise


@contextlib.contextmanager
def _connection(write=False):
    try:
        origin = _origin()
        url = (
            "ws"
            + origin[4:]
            + "/ws?orchestrationProtocol=2&wsTicket="
            + _ticket(origin, write)
        )
        with connect(
            url, proxy=None, open_timeout=6, close_timeout=1, max_size=24 << 20
        ) as ws:

            def call(method, payload):
                key = uuid4().hex
                ws.send(
                    json.dumps(
                        {
                            "_tag": "Request",
                            "id": key,
                            "tag": method,
                            "payload": payload,
                            "headers": [],
                        }
                    )
                )
                deadline = time.monotonic() + 20
                while True:
                    packet = json.loads(
                        ws.recv(timeout=max(0, deadline - time.monotonic()))
                    )
                    if packet.get("requestId") != key:
                        continue
                    outcome = packet.get("exit", {})
                    if outcome.get("_tag") != "Success":
                        raise Rejected
                    return outcome.get("value")

            yield origin, call
    except (
        OSError,
        ValueError,
        TypeError,
        KeyError,
        AttributeError,
        WebSocketException,
        subprocess.SubprocessError,
    ):
        raise NativeError from None


def catalog():
    """Keep only public picker fields. Never expose the server configuration."""
    global _catalog
    with _cache_lock:
        if _catalog and _catalog[0] > time.monotonic():
            return _catalog[1]
        result = []
        with _connection() as (_, call):
            for provider in call("server.getConfig", {})["providers"]:
                if not (
                    provider["enabled"]
                    and provider["installed"]
                    and provider["status"] == "ready"
                ):
                    continue
                instance = provider["instanceId"]
                if not desk.TOKEN.fullmatch(instance):
                    continue
                models = [
                    [m["slug"], m["name"][:100]]
                    for m in provider["models"]
                    if desk.TOKEN.fullmatch(m["slug"])
                ]
                commands = [
                    [c["name"], c.get("description", "")[:240]]
                    for c in provider.get("slashCommands", [])
                    if re.fullmatch(r"[a-zA-Z0-9._:-]{1,100}", c["name"])
                ]
                if models:
                    result.append(
                        {
                            "id": instance,
                            "name": provider["displayName"][:100],
                            "models": models,
                            "commands": commands,
                        }
                    )
        _catalog = (time.monotonic() + 60, result)
        return result


def projection(tid, *, cards=True):
    # T3 keeps pending question cards in the bounded transcript even after the
    # run ends. Request tool cards only if there is an open user question.
    with _connection() as (_, call):
        method = "orchestration.getThreadProjection"
        fields = (
            ["runtimeRequests", "providerThreads"] if cards else ["runtimeRequests"]
        )
        data = call(method, {"threadId": tid, "fields": fields})
        if cards:
            fields = ["messages"]
            if any(
                r["status"] == "pending" and r["kind"] == "user_input"
                for r in data["runtimeRequests"]
            ):
                fields.append("turnItems")
            transcript = call(
                method,
                {
                    "threadId": tid,
                    "fields": fields,
                    "acceptPrunedOffWindowMessages": True,
                    "omitCheckpointFiles": True,
                },
            )
            data["turnItems"] = transcript["turnItems"]
            data["messages"] = transcript["messages"]
        if data["thread"]["id"] != tid:
            raise NativeError
        return data


def respond(tid, request_id, answers):
    with _connection(write=True) as (_, call):
        call(
            "orchestration.dispatchCommand",
            {
                "type": "runtime-request.respond",
                "commandId": uuid4().hex,
                "threadId": tid,
                "requestId": request_id,
                "answers": answers,
            },
        )


def _upload(origin, url, body):
    if not re.fullmatch(r"/api/attachments/upload/[A-Za-z0-9._-]+", url):
        raise NativeError
    req = urllib.request.Request(
        origin + url, data=body, headers={"Content-Type": "application/octet-stream"}
    )
    with _http.open(req, timeout=30) as result:
        if result.status != 204:
            raise NativeError


def file_info(name, size):
    mime = mimetypes.guess_type(name)[0] or "application/octet-stream"
    image = mime in ("image/png", "image/jpeg", "image/gif", "image/webp")
    return {
        "type": "image" if image else "file",
        "name": name,
        "mimeType": mime,
        "sizeBytes": size,
    }


def speak(tid, text):
    """Say something to a thread right away: a working agent reads it between two steps.

    The T3 CLI only queues, and one turn can last for hours. Returns False when nothing was sent,
    so the caller may use the CLI. NativeError means it may have arrived: never send it twice.
    """
    sending = False
    try:
        with _connection(write=True) as (_, call):
            sending = True
            call("orchestration.dispatchCommand", _message(tid, text, [], now=True))
        return True
    except Rejected:
        return False
    except NativeError:
        if sending:
            raise
        return False


def _message(tid, text, attachments, now):
    return {
        "type": "message.dispatch",
        "commandId": uuid4().hex,
        "messageId": uuid4().hex,
        "threadId": tid,
        "text": text,
        "attachments": attachments,
        # T3 refuses a message without its sender.
        "createdBy": "user",
        "creationSource": "web",
        # "auto" starts an idle thread and steers a working one, like typing into T3 itself.
        **({"dispatchMode": {"type": "start_immediately"}, "deliveryIntent": "auto"} if now else {"dispatchMode": {"type": "queue_after_active"}}),
    }


def dispatch(tid, text, model, files):
    with _connection(write=True) as (origin, call):
        attachments = []
        try:
            for name, body in files:
                info = file_info(name, len(body))
                upload = call("attachments.createUploadUrl", info)
                attachments.append(dict(info, id=upload["attachmentId"]))
                _upload(origin, upload["relativeUrl"], body)
        except Exception:
            # Only unsubmitted uploads are ours to discard. A lost dispatch
            # acknowledgement does not mean that T3 rejected the message.
            for attachment in attachments:
                with contextlib.suppress(Exception):
                    call("attachments.delete", {"attachmentId": attachment["id"]})
            raise
        # A command or another model only makes sense for a turn of its own.
        payload = _message(tid, text, attachments, now=not model and not text.startswith("/"))
        if model:
            payload["modelSelection"] = {"instanceId": model[0], "model": model[1]}
        call("orchestration.dispatchCommand", payload)
