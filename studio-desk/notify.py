"""A Windows notification when something needs the director. A click opens it in Studio Desk.

Uses the notification service built into Windows. Turn it off with "notify": false in sources.json.
"""

import os
import subprocess
import threading
import time
from xml.sax.saxutils import escape, quoteattr

FLAGS = getattr(subprocess, "CREATE_NO_WINDOW", 0)
# The script is fixed. Texts travel in an environment variable, never on the command line.
SCRIPT = (
    "$null=[Windows.UI.Notifications.ToastNotificationManager,Windows.UI.Notifications,ContentType=WindowsRuntime];"
    "$null=[Windows.Data.Xml.Dom.XmlDocument,Windows.Data.Xml.Dom,ContentType=WindowsRuntime];"
    "$x=New-Object Windows.Data.Xml.Dom.XmlDocument;$x.LoadXml($env:DESK_TOAST);"
    "$id='{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\\WindowsPowerShell\\v1.0\\powershell.exe';"
    "[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier($id).Show("
    "(New-Object Windows.UI.Notifications.ToastNotification $x))"
)
# The same text again within this time is noise.
REPEAT = 300
_recent = {}
_lock = threading.Lock()
enabled = lambda: True  # noqa: E731 - studio.py replaces it with the setting
# Sends the same text to the phone, when one is set up.
phone = lambda title, text, url: None  # noqa: E731


def toast_xml(title, text, url):
    return (
        '<toast activationType="protocol" launch=' + quoteattr(url) + '><visual><binding template="ToastGeneric">'
        "<text>" + escape(title[:120]) + "</text><text>" + escape(text[:240]) + "</text>"
        '<text placement="attribution">Studio Desk</text></binding></visual></toast>'
    )


def run(xml):
    root = os.environ.get("SystemRoot", r"C:\Windows")
    subprocess.run(
        [
            os.path.join(root, r"System32\WindowsPowerShell\v1.0\powershell.exe"),
            "-NoProfile",
            "-NonInteractive",
            "-Command",
            SCRIPT,
        ],
        env={**os.environ, "DESK_TOAST": xml},
        capture_output=True,
        timeout=20,
        creationflags=FLAGS,
        check=False,
    )


def _quiet(xml):
    try:
        run(xml)
    except (OSError, subprocess.SubprocessError):
        # A missed notification must never stop the work. The page shows the same thing.
        pass


def send(title, text, url):
    """Show it in the background. Returns False when it was left out."""
    key, now = (title, text), time.monotonic()
    with _lock:
        if not enabled() or now - _recent.get(key, -REPEAT) < REPEAT:
            return False
        _recent[key] = now
        if len(_recent) > 200:
            _recent.clear()
    phone(title, text, url)
    if os.name != "nt":
        return True
    threading.Thread(target=_quiet, args=(toast_xml(title, text, url),), daemon=True).start()
    return True
