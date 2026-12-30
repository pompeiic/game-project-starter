"""Notifications on the phone through the browser's own push service (Web Push).

The text is encrypted on this PC for exactly one phone (RFC 8291). Google, Apple or Mozilla only
pass it on and can't read it. No account and no extra app is needed. Opening it uses the private
Tailscale address, like the rest of the phone companion.
"""

import base64
import json
import os
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from flask import jsonify, request

import quality

# Only real push services. A phone page can't make this PC call any other address.
SERVICES = ("fcm.googleapis.com", ".push.services.mozilla.com", ".push.apple.com", ".notify.windows.com")
LIMIT = 6
_lock = threading.RLock()


def b64(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def unb64(text):
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def point(key):
    return key.public_bytes(serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint)


def derive(secret, salt, info, length):
    return HKDF(algorithm=hashes.SHA256(), length=length, salt=salt, info=info).derive(secret)


def encrypt(text, p256dh, auth, private=None, salt=None):
    """One aes128gcm record for this phone. private and salt are only given by the test."""
    theirs = unb64(p256dh)
    private = private or ec.generate_private_key(ec.SECP256R1())
    salt = salt or os.urandom(16)
    mine = point(private.public_key())
    shared = private.exchange(ec.ECDH(), ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), theirs))
    key = derive(shared, unb64(auth), b"WebPush: info\0" + theirs + mine, 32)
    body = AESGCM(derive(key, salt, b"Content-Encoding: aes128gcm\0", 16)).encrypt(
        derive(key, salt, b"Content-Encoding: nonce\0", 12), text + b"\x02", None
    )
    return salt + (4096).to_bytes(4, "big") + bytes([len(mine)]) + mine + body


def good_endpoint(url):
    try:
        u = urllib.parse.urlsplit(url)
        host = u.hostname or ""
        return u.scheme == "https" and u.port in (None, 443) and not u.username and any(
            host == s or (s.startswith(".") and host.endswith(s)) for s in SERVICES
        )
    except ValueError:
        return False


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


_http = urllib.request.build_opener(NoRedirect())


class Phones:
    def __init__(self, home):
        self.file = home / "push.json"

    def read(self):
        try:
            return json.loads(self.file.read_text("utf8"))
        except (OSError, ValueError):
            return {}

    def write(self, d):
        tmp = self.file.with_suffix(".tmp")
        tmp.write_text(json.dumps(d), "utf8")
        tmp.replace(self.file)

    def key(self):
        """This PC's own signing key. It proves to the push service who sends."""
        with _lock:
            d = self.read()
            if not d.get("private"):
                k = ec.generate_private_key(ec.SECP256R1())
                d["private"] = b64(k.private_numbers().private_value.to_bytes(32, "big"))
                d["public"] = b64(point(k.public_key()))
                self.write(d)
            return ec.derive_private_key(int.from_bytes(unb64(d["private"]), "big"), ec.SECP256R1()), d["public"]

    def add(self, sub):
        with _lock:
            d = self.read()
            rest = [s for s in d.get("phones", []) if s["endpoint"] != sub["endpoint"]]
            d["phones"] = [*rest, sub][-LIMIT:]
            self.write(d)

    def remove(self, endpoint):
        with _lock:
            d = self.read()
            d["phones"] = [s for s in d.get("phones", []) if s["endpoint"] != endpoint]
            self.write(d)

    def header(self, endpoint):
        private, public = self.key()
        u = urllib.parse.urlsplit(endpoint)
        claims = {"aud": f"{u.scheme}://{u.netloc}", "exp": int(time.time()) + 12 * 3600, "sub": "https://github.com/pompeiic/game-project-starter"}
        head = b64(b'{"typ":"JWT","alg":"ES256"}') + "." + b64(json.dumps(claims).encode())
        r, s = decode_dss_signature(private.sign(head.encode(), ec.ECDSA(hashes.SHA256())))
        return f"vapid t={head}.{b64(r.to_bytes(32, 'big') + s.to_bytes(32, 'big'))}, k={public}"

    def post(self, sub, body):
        req = urllib.request.Request(
            sub["endpoint"],
            data=encrypt(body, sub["p256dh"], sub["auth"]),
            headers={
                "Content-Encoding": "aes128gcm",
                "Content-Type": "application/octet-stream",
                "TTL": "86400",
                "Urgency": "high",
                "Authorization": self.header(sub["endpoint"]),
            },
        )
        with _http.open(req, timeout=15) as r:
            return r.status

    def send(self, title, text, path):
        """Send to every phone. Returns how many services took it."""
        body = json.dumps({"title": title[:120], "text": text[:300], "path": path}).encode()
        done = 0
        for sub in self.read().get("phones", []):
            try:
                self.post(sub, body)
                done += 1
            except urllib.error.HTTPError as e:
                # The phone switched it off or was reset.
                if e.code in (404, 410):
                    self.remove(sub["endpoint"])
            except (OSError, ValueError):
                pass
        return done


def attach(app, home, check, field, visible):
    phones = Phones(home)

    @app.get("/api/push")
    def push_state():
        return jsonify(key=phones.key()[1], phones=len(phones.read().get("phones", [])))

    @app.post("/api/push")
    def push_change():
        d = request.get_json()
        endpoint = field(d, "endpoint", 1000)
        check(good_endpoint(endpoint), "This browser's push service isn't supported.")
        if d.get("off") is True:
            phones.remove(endpoint)
            return jsonify(ok=True)
        p256dh, auth = field(d, "p256dh", 120), field(d, "auth", 40)
        try:
            ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), unb64(p256dh))
            check(len(unb64(auth)) == 16, "Invalid key.")
        except ValueError:
            check(False, "Invalid key.")
        phones.add({"endpoint": endpoint, "p256dh": p256dh, "auth": auth, "added": quality.now()})
        sent = phones.send("Studio Desk", "Notifications work on this phone.", "/")
        return jsonify(ok=True, sent=sent)

    def hook(title, text, url):
        """Same text as on the PC, but only for projects the phone may open."""
        u = urllib.parse.urlsplit(url)
        pid = urllib.parse.parse_qs(u.query).get("project", [""])[0]
        if not phones.read().get("phones") or (pid and not visible(pid)):
            return
        threading.Thread(target=phones.send, args=(title, text, "/?" + u.query), daemon=True).start()

    return hook
