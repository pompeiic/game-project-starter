"""Plan ready leads. Read one ephemeral snapshot from stdin, returning assignments in input order.

Example:
{"hosts":[{"id":"local","capabilities":["code"],"slots":2,"busy":1,"cpu":50,"freeGB":8}],
 "active":["Source/HUD"],"done":["brief"],
 "jobs":[{"id":"ui","needs":["code"],"writes":["Source/HUD/Menu.cpp"],"after":["brief"]}]}

Hosts may list available routes, e.g. ["small", "standard", "opus", "astra-ultra"].
Routes from cheap to expensive: small, standard, opus (code) or astra-ultra (important).
Jobs can set easy, important, codingOnly or an explicit route. easy also needs check: the
command that proves the result without a person or a model judging it, and its own writes.
failed counts attempts whose check failed: every one moves the job one level up. Missing host routes require a live check.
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


def model_route(job):
    require(all(type(job.get(k, False)) is bool for k in ("codingOnly", "important", "easy")))
    failed = job.get("failed", 0)
    require(type(failed) is int and failed >= 0)
    if "route" in job:
        route = job["route"]
        require(isinstance(route, str) and route and route.strip() == route)
        return route
    top = "opus" if job.get("codingOnly") else "astra-ultra"
    if job.get("easy"):
        # Cheap models report success on work they got wrong. Only a real check makes them usable.
        check = job.get("check")
        require(not job.get("important") and isinstance(check, str) and check.strip() and job.get("writes"))
        return ("small", "standard", top)[min(failed, 2)]
    return top if job.get("important") or job.get("codingOnly") or failed else "standard"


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
        if "routes" in h:
            names(h["routes"])
        capacity[h["id"]] = busy

    result = []
    for job in jobs:
        writes = paths(job.get("writes"))
        needs = names(job.get("needs"))
        missing = names(job.get("after", [])) - done
        eligible = [h for h in hosts if needs <= set(h["capabilities"])]
        route = model_route(job)
        matched = [h for h in eligible if "routes" not in h or route in h["routes"]]
        ready = [h for h in matched if capacity[h["id"]] < h["slots"]
                 and h.get("pressure") != "severe" and h["freeGB"] > 0]
        record = {"id": job["id"], "route": route}
        if job["id"] in done:
            record["skip"] = "completed"
        elif missing:
            record["queue"] = "waiting for " + ", ".join(sorted(missing))
        elif any(a == b or a in b.parents or b in a.parents for a in writes for b in occupied):
            record["queue"] = "overlapping ownership"
        elif eligible and not matched:
            record["queue"] = "missing model route"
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
