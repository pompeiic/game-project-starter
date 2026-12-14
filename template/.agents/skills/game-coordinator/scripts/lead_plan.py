"""Plan ready leads. Read one ephemeral snapshot from stdin, returning assignments in input order.

Example:
{"hosts":[{"id":"local","capabilities":["code"],"slots":2,"busy":1,"cpu":50,"freeGB":8}],
 "active":["Source/HUD"],"done":["brief"],
 "jobs":[{"id":"ui","needs":["code"],"writes":["Source/HUD/Menu.cpp"],"after":["brief"]}]}

Slots are available concurrency including busy workers. Exclude unreachable or unauthorized
hosts. Use pressure "none", "elevated" or "severe" for the worst observed pressure.
"""
import json
import math
import sys
from pathlib import PurePosixPath


def require(condition):
    if not condition:
        raise ValueError("Invalid lead placement snapshot")


def names(items):
    require(isinstance(items, list))
    require(all(isinstance(x, str) and x.strip() for x in items))
    return set(items)


def paths(items):
    result = set()
    for item in names(items):
        path = PurePosixPath(item.replace("\\", "/").casefold())
        require(path.parts and not path.is_absolute() and ".." not in path.parts and ":" not in item)
        result.add(path)
    return result


def plan(data):
    require(isinstance(data, dict))
    hosts, jobs = data.get("hosts"), data.get("jobs")
    require(isinstance(hosts, list) and isinstance(jobs, list))
    for group in (hosts, jobs):
        require(all(isinstance(x, dict) for x in group))
        require(len(names([x.get("id") for x in group])) == len(group))
    occupied = paths(data.get("active", []))
    done = names(data.get("done", []))
    capacity = {}
    for h in hosts:
        slots, busy = h.get("slots"), h.get("busy")
        require(type(slots) is int and slots > 0 and type(busy) is int and busy >= 0)
        require(all(type(h.get(k)) in (int, float) and math.isfinite(h[k]) for k in ("cpu", "freeGB")))
        require(0 <= h["cpu"] <= 100 and h["freeGB"] >= 0)
        require(h.get("pressure", "none") in ("none", "elevated", "severe"))
        names(h.get("capabilities"))
        capacity[h["id"]] = busy

    result = []
    for job in jobs:
        writes = paths(job.get("writes"))
        needs = names(job.get("needs"))
        missing = names(job.get("after", [])) - done
        eligible = [h for h in hosts if needs <= set(h["capabilities"])]
        ready = [h for h in eligible if capacity[h["id"]] < h["slots"]
                 and h.get("pressure") != "severe" and h["freeGB"] > 0]
        record = {"id": job["id"]}
        if job["id"] in done:
            record["skip"] = "completed"
        elif missing:
            record["queue"] = "waiting for " + ", ".join(sorted(missing))
        elif any(a == b or a in b.parents or b in a.parents for a in writes for b in occupied):
            record["queue"] = "overlapping ownership"
        elif not ready:
            record["queue"] = "capacity" if eligible else "missing capability"
        else:
            def load(h):
                return (capacity[h["id"]] / h["slots"] + h["cpu"] / 100
                        + (h.get("pressure") == "elevated"), -h["freeGB"], h["id"])
            host = min(ready, key=load)["id"]
            record["host"] = host
            capacity[host] += 1
            occupied.update(writes)
        result.append(record)
    return result


if __name__ == "__main__":
    print(json.dumps(plan(json.load(sys.stdin))))
