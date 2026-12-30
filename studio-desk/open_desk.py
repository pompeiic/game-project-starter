"""Open Studio Desk like an app: no console, its own window.

Runs with the standard library only, so it also works before anything is downloaded:
uvw run --no-project --python 3.12 open_desk.py [--background]
"""

import ctypes
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser
from pathlib import Path

BASE = Path(__file__).resolve().parent
PORT = int(os.getenv("STUDIO_PORT", "45831"))
URL = f"http://127.0.0.1:{PORT}/"
HOME = Path(os.getenv("STUDIO_HOME") or Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "StudioDesk")
FLAGS = getattr(subprocess, "CREATE_NO_WINDOW", 0)
BROWSERS = (
    r"%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe",
    r"%ProgramFiles%\Microsoft\Edge\Application\msedge.exe",
    r"%ProgramFiles%\Google\Chrome\Application\chrome.exe",
    r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe",
)
_http = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def answers():
    try:
        with _http.open(URL, timeout=2) as r:
            return b"<title>Studio Desk</title>" in r.read(4000)
    except OSError:
        return False


def start_server():
    """The server without a window. What it prints goes into a file."""
    uv = shutil.which("uv") or str(Path.home() / ".local/bin/uv.exe")
    HOME.mkdir(parents=True, exist_ok=True)
    env = {**os.environ, "STUDIO_NO_OPEN": "1", "STUDIO_APP": "1"}
    env.pop("VIRTUAL_ENV", None)
    with open(HOME / "desk.log", "wb") as log:
        return subprocess.Popen(
            [uv, "run", "--locked", "--no-dev", "python", "studio.py"],
            cwd=BASE, env=env, stdin=subprocess.DEVNULL, stdout=log, stderr=log, close_fds=True, creationflags=FLAGS,
        )


def is_ours(title, kind):
    """The app window. A browser tab carries the browser's name behind the title."""
    return kind.startswith("Chrome_WidgetWin") and bool(re.fullmatch(r"(?:Studio Desk - )?(?:\(\d+\) )?Studio Desk", title))


def focus():
    """Bring an open app window to the front. False when there is none."""
    if os.name != "nt":
        return False
    user, found = ctypes.windll.user32, []

    @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    def look(hwnd, _):
        title, kind = ctypes.create_unicode_buffer(300), ctypes.create_unicode_buffer(100)
        user.GetWindowTextW(ctypes.c_void_p(hwnd), title, 300)
        user.GetClassNameW(ctypes.c_void_p(hwnd), kind, 100)
        if user.IsWindowVisible(ctypes.c_void_p(hwnd)) and is_ours(title.value, kind.value):
            found.append(hwnd)
        return True

    user.EnumWindows(look, None)
    if not found:
        return False
    if user.IsIconic(ctypes.c_void_p(found[0])):
        user.ShowWindow(ctypes.c_void_p(found[0]), 9)
    user.SetForegroundWindow(ctypes.c_void_p(found[0]))
    return True


def default_browser():
    """chrome or msedge, whichever opens web links. Links from the app then find your sign-ins."""
    try:
        import winreg
    except ImportError:
        return "msedge"
    base = r"Software\Microsoft\Windows\Shell\Associations\UrlAssociations\https"
    # Newer versions of Windows 11 keep the choice in the first place, and the second one is out of date.
    for place in (r"\UserChoiceLatest\ProgId", r"\UserChoice"):
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, base + place) as key:
                return "chrome" if winreg.QueryValueEx(key, "ProgId")[0].startswith("ChromeHTML") else "msedge"
        except OSError:
            continue
    return "msedge"


def open_window():
    if focus():
        return
    first = default_browser() + ".exe"
    exe = next((p for b in sorted(BROWSERS, key=lambda x: not x.endswith(first)) if Path(p := os.path.expandvars(b)).is_file()), "")
    if exe:
        subprocess.Popen([exe, "--app=" + URL, "--window-size=1480,940"], close_fds=True)
    else:
        webbrowser.open(URL)


def wait(server, seconds=600):
    """'' once it answers, else what went wrong."""
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if answers():
            return ""
        if server.poll() is not None:
            # A second start at the same moment may have won.
            time.sleep(1)
            return "" if answers() else "Studio Desk couldn't start."
        time.sleep(0.4)
    return "Studio Desk didn't start in time."


def splash(work):
    """A small window while it starts. Shown only when that takes a moment."""
    result = []
    worker = threading.Thread(target=lambda: result.append(work()), daemon=True)
    worker.start()
    worker.join(1.5)
    if not worker.is_alive():
        return result[0]
    try:
        import tkinter as tk

        win = tk.Tk()
    except Exception:
        worker.join()
        return result[0]
    win.title("Studio Desk is starting")
    win.configure(bg="#11151b")
    win.resizable(False, False)
    win.geometry(f"420x130+{(win.winfo_screenwidth() - 420) // 2}+{(win.winfo_screenheight() - 130) // 2}")
    tk.Label(win, text="Studio Desk is starting…", font=("Segoe UI", 15), fg="#f2f4f6", bg="#11151b").pack(pady=(28, 6))
    tk.Label(win, text="The first start downloads what it needs.", font=("Segoe UI", 10), fg="#a1adba", bg="#11151b").pack()

    def tick():
        win.destroy() if not worker.is_alive() else win.after(200, tick)

    tick()
    win.mainloop()
    # Closing the small window doesn't stop the start.
    worker.join()
    return result[0]


def complain(text):
    try:
        lines = (HOME / "desk.log").read_text("utf8", "replace").strip().splitlines()[-6:]
    except OSError:
        lines = []
    message = text + "\n\n" + "\n".join(lines) + f"\n\nThe whole text is in {HOME / 'desk.log'}"
    if os.name == "nt":
        ctypes.windll.user32.MessageBoxW(None, message, "Studio Desk", 0x10)
    else:
        print(message)


def main(args):
    # The updater starts the new version without opening anything.
    background = "--background" in args or bool(os.getenv("STUDIO_NO_OPEN"))
    if not answers():
        server = start_server()
        problem = wait(server) if background else splash(lambda: wait(server))
        if problem:
            return background or complain(problem)
    if not background:
        open_window()


if __name__ == "__main__":
    main(sys.argv[1:])