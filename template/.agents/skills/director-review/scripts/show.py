"""Show the director something in Studio Desk. Only the Python standard library.

    python show.py question.json
    python show.py progress --project D:/Games/Harbour --title "Slam" --say "First dust ring" clip.mp4
    python show.py plan stages.json
    python show.py card CITY35 --project D:/Games/Harbour --say "Patrols are longer." --play "Choose Sky Deck, then Deploy." --look "Do you see enemies early enough?"
    python show.py withdraw <id> --project D:/Games/Harbour
    python show.py state <id>
    python show.py --self-test
"""

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

MEDIA = (".png", ".jpg", ".jpeg", ".webp", ".gif", ".mp4", ".webm")


def absolute(d, base):
    """Paths in a JSON file may be relative to that file. Studio Desk wants absolute ones."""
    for item in [*(d.get("media") or []), *(m for o in d.get("options") or [] for m in o.get("media") or [])]:
        item["path"] = str((base / item["path"]).resolve())
    if d.get("project"):
        d["project"] = str((base / d["project"]).resolve())
    return d


def problems(d):
    """What the director would stumble over. Studio Desk checks the rest."""
    out = []
    kind = d.get("kind")
    files = [m for o in d.get("options") or [] for m in o.get("media") or []] + (d.get("media") or [])
    for m in files:
        if Path(m["path"]).suffix.lower() not in MEDIA:
            out.append(m["path"] + ": use mp4, webm, png, jpg, webp or gif")
        elif not Path(m["path"]).is_file():
            out.append(m["path"] + ": file not found")
    if kind == "question":
        if not d.get("question", "").strip():
            out.append("a question needs the field question")
        if d.get("options") and not any(o.get("pick") for o in d["options"]):
            out.append('recommend one choice with "pick": true')
        if d.get("options") and any(o.get("media") for o in d["options"]) and not all(o.get("media") for o in d["options"]):
            out.append("either every choice has a picture or none")
    if kind == "result" and not d.get("media"):
        out.append("a result needs a picture or a video")
    return out


def plan_problems(d):
    """A stage without something to see is a chore, not a stage."""
    stages = d.get("stages") or []
    out = [] if 2 <= len(stages) <= 6 else ["use 2 to 6 stages and put smaller steps inside them"]
    if not d.get("milestone", "").strip():
        out.append("the plan needs the field milestone, spelled like on the board")
    for n, s in enumerate(stages, 1):
        for key, why in (("title", "a short title"), ("result", "what the director can see or play then"), ("done", "a list of Done when lines")):
            if not s.get(key):
                out.append(f"stage {n} needs {key}: {why}")
    return out


def call(path, data=None):
    port = os.environ.get("STUDIO_PORT", "45831")
    origin = f"http://127.0.0.1:{port}"
    body = None if data is None else json.dumps(data).encode()
    req = urllib.request.Request(origin + path, data=body, headers={"Origin": origin, "Content-Type": "application/json"})
    # Never through a proxy: this stays on the PC.
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(req, timeout=120) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        try:
            why = json.load(e)["error"]
        except (ValueError, KeyError):
            why = f"refused ({e.code}). An older Studio Desk can't show things yet, update it"
        sys.exit("Studio Desk: " + why)
    except OSError:
        sys.exit("Studio Desk isn't running on this PC. Ask in the chat with the pictures embedded instead.")


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("what")
    a.add_argument("files", nargs="*")
    a.add_argument("--project", default=".")
    a.add_argument("--title", default="")
    a.add_argument("--say", default="")
    a.add_argument("--link", default="")
    a.add_argument("--play", default="")
    a.add_argument("--look", action="append", default=[])
    q = a.parse_args()
    if q.what == "state":
        print(json.dumps(call("/api/agents/show/" + q.files[0]), indent=1, ensure_ascii=False))
        return
    if q.what == "withdraw":
        call("/api/agents/show", {"project": str(Path(q.project).resolve()), "withdraw": q.files[0]})
        print("Withdrawn.")
        return
    if q.what == "card":
        call("/api/agents/card", {"project": str(Path(q.project).resolve()), "task": q.files[0], "say": q.say, "play": q.play, "look": q.look})
        print("The card explains itself now.")
        return
    if q.what == "plan":
        source = Path(q.files[0])
        d = absolute(json.loads(source.read_text("utf-8-sig")), source.resolve().parent)
        found = plan_problems(d)
        if found:
            sys.exit("\n".join("FIX " + x for x in found))
        for s in call("/api/agents/plan", d)["stages"]:
            print(s["id"], s["title"])
        return
    if q.what == "progress":
        d = {"project": q.project, "kind": "progress", "title": q.title, "say": q.say, "link": q.link,
             "media": [{"path": f} for f in q.files]}
        base = Path.cwd()
    else:
        d = json.loads(Path(q.what).read_text("utf-8-sig"))
        base = Path(q.what).resolve().parent
    absolute(d, base)
    found = problems(d)
    if found:
        sys.exit("\n".join("FIX " + x for x in found))
    r = call("/api/agents/show", d)
    print(f"Shown. Id {r['id']}, {r.get('anywhere') or r['url']}")
    if r.get("anywhere"):
        print("Give the director this link. It works on all their devices, 127.0.0.1 only on the Studio Desk PC.")


def self_test():
    d = {"kind": "question", "question": "Which?", "options": [{"name": "A", "media": [{"path": "a.png"}]}, {"name": "B"}]}
    assert len(problems(d)) == 3, problems(d)
    assert problems({"kind": "result"}) and not problems({"kind": "progress", "say": "x"})
    d = absolute({"project": "game", "media": [{"path": "x/a.mp4"}]}, Path.cwd())
    assert Path(d["media"][0]["path"]).is_absolute() and Path(d["project"]).is_absolute()
    good = {"title": "Dock", "result": "Land a boat", "done": ["It lands"]}
    assert not plan_problems({"milestone": "M1", "stages": [good, good]})
    assert len(plan_problems({"stages": [{"title": "Refactor"}]})) == 4
    print("PASS")


if __name__ == "__main__":
    self_test() if sys.argv[1:] == ["--self-test"] else main()
