"""Which AI models may work on a project, and which one gets which kind of work.

The director ticks models. From those, every kind of work gets its best fit. A project without a
choice uses the recommended mix. Names carry no version: the newest version in T3 is taken.
"""

import re
import subprocess
from pathlib import Path

from flask import jsonify, request

import desk_tools as desk
from coord_t3 import NativeError, catalog

# Prices and the timing come from our own comparison on 30 December 2026: six small jobs, one run
# each. Terra took 29 s, Grok 49 s, Haiku 51 s and Luna 65 s. The bigger models weren't timed.
FAMILIES = {
    "astra": ("GPT Astra", "ChatGPT", r"gpt-([\d.]+)-astra", "Plans, designs and judges how things look", "High"),
    "opus": ("Claude Opus", "Claude", r"claude-opus-([\d-]+)", "Writes the hardest code", "High"),
    "sol": ("GPT Sol", "ChatGPT", r"gpt-([\d.]+)-sol", "Everyday work", "Medium"),
    "sonnet": ("Claude Sonnet", "Claude", r"claude-sonnet-([\d-]+)", "Everyday work and code", "Medium"),
    "grok": ("Grok", "Grok", r"grok-([\d.]+)", "Everyday work", "Medium"),
    "terra": ("GPT Terra", "ChatGPT", r"gpt-([\d.]+)-terra", "Quick, clearly defined jobs", "Low"),
    "haiku": ("Claude Haiku", "Claude", r"claude-haiku-([\d-]+)", "Small jobs that a test can check", "Very low"),
    "luna": ("GPT Luna", "ChatGPT", r"gpt-([\d.]+)-luna", "Small jobs that a test can check", "Very low"),
}
STRONG = ("astra", "opus")
SMALL = ("terra", "haiku", "luna")
# First choice first. The keys are the routes of lead_plan.py, plus the coordinator itself.
ORDER = {
    "coordinator": ("astra", "opus", "sol", "sonnet", "grok", "terra", "haiku", "luna"),
    "astra-ultra": ("astra", "opus", "sol", "sonnet", "grok", "terra", "haiku", "luna"),
    "opus": ("opus", "astra", "sonnet", "sol", "grok", "terra", "haiku", "luna"),
    "standard": ("sol", "sonnet", "grok", "astra", "opus", "terra", "haiku", "luna"),
    "small": ("haiku", "luna", "terra", "grok", "sol", "sonnet", "astra", "opus"),
}
EFFORT = {("coordinator", "astra"): "high", ("astra-ultra", "astra"): "ultra", ("standard", "astra"): "high",
          ("small", "astra"): "high", ("small", "haiku"): "medium", ("small", "luna"): "high"}


def order(version):
    return tuple(int(x) for x in re.findall(r"\d+", version))


def available(agents, recent=()):
    """{family: [provider id, model id]}: the newest version, from a provider this project uses if possible."""
    recent = [x[0] for x in recent]
    out = {}
    for key, row in FAMILIES.items():
        found = [
            (order(m.group(1)), a["id"], slug)
            for a in agents
            for slug, _ in a["models"]
            if (m := re.fullmatch(row[2], slug))
        ]
        if not found:
            continue
        newest = max(x[0] for x in found)
        # A general-purpose app that also offers a model comes after the model's own service.
        found = [x for x in found if x[0] == newest]
        found.sort(key=lambda x: (x[1] == "cursor" and key != "grok", recent.index(x[1]) if x[1] in recent else 99))
        out[key] = [found[0][1], found[0][2]]
    return out


def first(keys, have):
    return next((k for k in keys if k in have), "")


def presets(have):
    everyday, small = first(("sol", "sonnet", "grok"), have), first(ORDER["small"][:3], have)
    strong = [k for k in STRONG if k in have]
    return {
        "recommended": [k for k in FAMILIES if k in {*strong, everyday, small}],
        "best": strong or [first(ORDER["coordinator"], have)],
        "low": [k for k in FAMILIES if k in {everyday, small}],
    }


def allowed(p, have):
    """What the director ticked. If none of it is available now, the recommended mix."""
    chosen = [k for k in p.get("models") or [] if k in have]
    return chosen or (presets(have)["recommended"] if have else [])


def routes(p, have):
    chosen = allowed(p, have)
    out = {}
    for route, keys in ORDER.items():
        if key := first(keys, chosen):
            out[route] = {"key": key, "name": FAMILIES[key][0], "provider": have[key][0], "model": have[key][1],
                          "effort": EFFORT.get((route, key), "")}
    return out


def tags(have):
    out = {}
    for name, key in (
        ("Best", first(STRONG, have)),
        ("Best for code", "opus" if "opus" in have and "astra" in have else ""),
        ("Recommended", first(("sol", "sonnet", "grok"), have)),
        ("Fastest", first(("terra", "grok", "haiku", "luna"), have)),
        ("Cheapest", first(("haiku", "luna", "terra"), have)),
    ):
        if key:
            out.setdefault(key, []).append(name)
    return out


def message(rows):
    """What the coordinator reads after a change."""
    words = {"astra-ultra": "important and visual work", "opus": "code", "standard": "everyday work", "small": "small jobs with an automatic check"}
    return "\n".join([
        "The creative director chose the AI models for this project in Studio Desk. Use only these for new agents:",
        *(f"- {text}: {rows[k]['name']} ({rows[k]['provider']} / {rows[k]['model']}{', effort ' + rows[k]['effort'] if rows[k]['effort'] else ''})" for k, text in words.items() if k in rows),
        "Record this in docs/decisions.md if it changes an earlier rule. Agents that already work keep their model. No other reply than one short sentence is needed.",
    ])


def attach(app, projects, get, check, lock, save):
    def look(p):
        try:
            recent = desk.models(desk.threads(p["path"]))
        except (OSError, ValueError, subprocess.SubprocessError):
            recent = []
        try:
            return available(catalog(), recent)
        except (NativeError, KeyError, TypeError):
            return {}

    def default(p, route):
        """[provider, model] for a new agent, or None for T3's own default."""
        row = routes(p, look(p)).get(route)
        return [row["provider"], row["model"]] if row else None

    def known(p, pair):
        return pair in look(p).values()

    def view(p):
        have = look(p)
        on, mark = allowed(p, have), tags(have)
        return {
            "online": bool(have),
            "own": bool(p.get("models")),
            "list": [
                {"key": k, "name": f[0], "account": f[1], "text": f[3], "cost": f[4], "tags": mark.get(k, []), "on": k in on,
                 "pair": have.get(k), "version": ".".join(map(str, order(re.fullmatch(f[2], have[k][1]).group(1)))) if k in have else ""}
                for k, f in FAMILIES.items()
            ],
            "presets": presets(have) if have else {},
            "routes": routes(p, have),
            "order": ORDER,
        }

    @app.get("/api/<pid>/models")
    def models(pid):
        return jsonify(view(get(pid)))

    @app.post("/api/<pid>/models")
    def choose(pid):
        p = get(pid)
        check(not request.environ.get("desk.mobile"), "Choose the models on your PC.")
        keys = request.get_json().get("keys")
        check(isinstance(keys, list) and keys and all(isinstance(k, str) and k in FAMILIES for k in keys), "Choose at least one model.")
        have = look(p)
        check(any(k in have for k in keys), "None of these models is ready in T3.")
        with lock:
            p["models"] = [k for k in FAMILIES if k in keys]
            save()
        told = False
        if p.get("coordinator"):
            try:
                desk.send(p["path"], desk.thread_id(p["coordinator"]), message(routes(p, have)))
                told = True
            except (OSError, ValueError, subprocess.SubprocessError):
                pass
        return jsonify(**view(p), told=told, coordinator=bool(p.get("coordinator")))

    @app.get("/api/agents/models")
    def for_agents():
        """For coordinators: the model for every route of lead_plan.py in this project."""
        folder = request.args.get("project", "")
        p = next((x for x in projects().values() if folder and Path(x["path"]).resolve() == Path(folder).resolve()), None)
        check(p, "No Studio Desk project for that folder.")
        have = look(p)
        check(have, "T3 can't be reached right now.")
        return jsonify(chosenByDirector=bool(p.get("models")), allowed=allowed(p, have), routes=routes(p, have))

    return default, known