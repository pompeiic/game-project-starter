"""How busy this PC is: CPU, memory and GPU load and GPU temperature.

Heavy agent work (queued starts) waits while the PC is over its limits, and coordinators ask
GET /api/load before builds, cooks or long test runs. Limits come from `loadLimits` in
sources.json (top level), for example {"cpu": 85, "ram": 90, "gpu": null, "gpuTemp": 83};
null turns a limit off. The PC counts as busy only after two readings in a row over a limit,
so a short spike doesn't hold anything.

Windows only (CPU and memory via the Win32 API). The GPU needs NVIDIA's nvidia-smi; without it
the GPU values are simply missing.
"""

import ctypes
import shutil
import subprocess
import sys
import threading
import time

LIMITS = {"cpu": 85, "ram": 90, "gpu": None, "gpuTemp": 83}
NAMES = {"cpu": "CPU", "ram": "memory", "gpu": "GPU", "gpuTemp": "GPU temperature"}
EVERY = 10

_state = {"reading": {}, "over": {}, "busy": [], "date": 0.0}
_lock = threading.Lock()
_started = False


class _FileTime(ctypes.Structure):
    _fields_ = [("low", ctypes.c_uint32), ("high", ctypes.c_uint32)]

    def value(self):
        return (self.high << 32) | self.low


class _Memory(ctypes.Structure):
    _fields_ = [
        ("length", ctypes.c_uint32),
        ("load", ctypes.c_uint32),
        ("total", ctypes.c_uint64),
        ("free", ctypes.c_uint64),
        ("pageTotal", ctypes.c_uint64),
        ("pageFree", ctypes.c_uint64),
        ("virtualTotal", ctypes.c_uint64),
        ("virtualFree", ctypes.c_uint64),
        ("extended", ctypes.c_uint64),
    ]


def _cpu_times():
    idle, kernel, user = _FileTime(), _FileTime(), _FileTime()
    if not ctypes.windll.kernel32.GetSystemTimes(
        ctypes.byref(idle), ctypes.byref(kernel), ctypes.byref(user)
    ):
        return None
    # Kernel time includes idle time.
    return idle.value(), kernel.value() + user.value()


def _ram():
    m = _Memory()
    m.length = ctypes.sizeof(_Memory)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):
        return None
    return int(m.load)


def _gpu():
    exe = shutil.which("nvidia-smi")
    if not exe:
        return {}
    try:
        out = subprocess.run(
            [
                exe,
                "--query-gpu=name,utilization.gpu,temperature.gpu",
                "--format=csv,noheader,nounits",
            ],
            capture_output=True,
            check=False,
            text=True,
            timeout=5,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        ).stdout
        name, util, temp = [x.strip() for x in out.splitlines()[0].split(",")[:3]]
        return {"gpuName": name, "gpu": int(util), "gpuTemp": int(temp)}
    except (OSError, ValueError, IndexError, subprocess.SubprocessError):
        return {}


def read(pause=1.0):
    """One reading. CPU load is measured over `pause` seconds."""
    if sys.platform != "win32":
        return {}
    first = _cpu_times()
    time.sleep(pause)
    second = _cpu_times()
    out = {"ram": _ram(), **_gpu()}
    if first and second:
        idle, total = second[0] - first[0], second[1] - first[1]
        out["cpu"] = round(100 * (1 - idle / total)) if total > 0 else None
    return {k: v for k, v in out.items() if v is not None}


def limits(config):
    raw = (config or {}).get("loadLimits") or {}
    out = dict(LIMITS)
    for key in LIMITS:
        value = raw.get(key, out[key]) if isinstance(raw, dict) else out[key]
        out[key] = (
            value
            if value is None
            or (isinstance(value, (int, float)) and not isinstance(value, bool))
            else out[key]
        )
    return out


def judge(reading, limit, over):
    """Which limits the PC is over, counting only those also over at the last reading."""
    now = {
        k: reading[k] >= v for k, v in limit.items() if v is not None and k in reading
    }
    busy = [k for k, hit in now.items() if hit and over.get(k)]
    return busy, now


def sample(config):
    reading = read()
    with _lock:
        busy, now = judge(reading, limits(config), _state["over"])
        _state.update(reading=reading, over=now, busy=busy, date=time.time())


def status(config):
    with _lock:
        reading = dict(_state["reading"])
        busy = list(_state["busy"])
        date = _state["date"]
    limit = limits(config)
    return {
        **reading,
        "limits": limit,
        "busy": bool(busy),
        "reasons": [
            NAMES[k] + " " + str(reading[k]) + ("°C" if k == "gpuTemp" else "%")
            for k in busy
            if k in reading
        ],
        "age": round(time.time() - date) if date else None,
    }


def busy(config):
    """True while the PC is over a limit; heavy work waits. False when unknown."""
    with _lock:
        return bool(_state["busy"]) and time.time() - _state["date"] < 5 * EVERY


def start(config_getter):
    """Read the load every few seconds on a daemon thread."""
    global _started
    if _started or sys.platform != "win32":
        return
    _started = True

    def loop():
        while True:
            try:
                sample(config_getter())
            except Exception:  # noqa: BLE001, S110 - a failed reading must never stop the server
                pass
            time.sleep(EVERY)

    threading.Thread(target=loop, daemon=True).start()
