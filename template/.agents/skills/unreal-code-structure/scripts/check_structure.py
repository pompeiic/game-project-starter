"""Check the structure of an Unreal project: modules, dependencies and Content folders. Changes nothing.

    py -3 -B check_structure.py [project folder]
"""

import json
import re
import sys
from pathlib import Path

EDITOR_ONLY = {"UnrealEd", "EditorSubsystem", "EditorFramework", "PropertyEditor", "Blutility", "UMGEditor", "LevelEditor", "BlueprintGraph", "KismetCompiler", "AssetTools", "EditorScriptingUtilities", "EditorStyle", "ContentBrowser"}
EDITOR_TYPES = {"Editor", "EditorNoCommandlet", "EditorAndProgram", "UncookedOnly", "DeveloperTool"}
# Folders the engine or the version control creates by itself.
OWN_CONTENT = {"thirdparty", "developers", "collections", "__externalactors__", "__externalobjects__", "localization", "movies", "splash"}


def code(text):
    """Without comments."""
    return re.sub(r"//[^\n]*|/\*.*?\*/", "", text, flags=re.S)


def without_editor_blocks(text):
    """Drop what only counts for editor builds: if (Target.bBuildEditor) { ... } or one statement."""
    while m := re.search(r"if\s*\(\s*(?:Target\.bBuildEditor(?:\s*==\s*true)?|Target\.Type\s*==\s*TargetType\.Editor)\s*\)\s*", text):
        end = m.end()
        if text[end : end + 1] == "{":
            depth = 0
            while end < len(text):
                depth += {"{": 1, "}": -1}.get(text[end], 0)
                end += 1
                if not depth:
                    break
        else:
            end = text.find(";", end) + 1 or len(text)
        text = text[: m.start()] + text[end:]
    return text


def circles(graph):
    """Each circle of modules once."""
    found = {}

    def walk(name, path):
        if name in path:
            ring = path[path.index(name) :]
            found.setdefault(frozenset(ring), [*ring, name])
            return
        for other in sorted(graph[name]):
            walk(other, [*path, name])

    for name in sorted(graph):
        walk(name, [])
    return list(found.values())


def check(root):
    root = Path(root).resolve()
    projects = list(root.glob("*.uproject"))
    if len(projects) != 1:
        return [f"{root} needs exactly one .uproject file"]
    name = projects[0].stem
    out, types, builds = [], {}, {}
    plugins = [f for f in root.glob("Plugins/**/*.uplugin") if "marketplace" not in {p.lower() for p in f.relative_to(root).parts}]
    for f in [*projects, *plugins]:
        for m in json.loads(f.read_text("utf-8-sig")).get("Modules") or []:
            types[m["Name"]] = m.get("Type", "Runtime")
    for base in [root / "Source", *(f.parent / "Source" for f in plugins)]:
        for f in base.rglob("*.Build.cs"):
            builds[f.name[: -len(".Build.cs")]] = f
    for module, f in builds.items():
        if f.parent.name != module:
            out.append(f"{f.relative_to(root)}: the folder should be called {module}")
        if module not in types:
            out.append(f"{module} is missing in the Modules list of the .uproject or .uplugin file")
    graph = {}
    for module, f in builds.items():
        text = without_editor_blocks(code(f.read_text("utf-8-sig")))
        used = set(re.findall(r'"([A-Za-z0-9_]+)"', text)) - {module}
        graph[module] = used & set(builds)
        if types.get(module) not in EDITOR_TYPES:
            for bad in sorted(used & (EDITOR_ONLY | {m for m, t in types.items() if t in EDITOR_TYPES})):
                out.append(f"{module} is part of the game but needs the editor module {bad}. The packaged game won't build")
    out += ["These modules depend on each other in a circle: " + " > ".join(ring) for ring in circles(graph)]
    source = root / "Source"
    if source.is_dir():
        primary = [f for f in source.rglob("*.cpp") if "IMPLEMENT_PRIMARY_GAME_MODULE" in code(f.read_text("utf-8-sig", "replace"))]
        if len(primary) != 1:
            out.append(f"Exactly one module should use IMPLEMENT_PRIMARY_GAME_MODULE, found {len(primary)}")
    exceptions = root / "Data/StructureExceptions.json"
    agreed = json.loads(exceptions.read_text("utf-8-sig")).get("content", []) if exceptions.is_file() else []
    setup = root / "Data/StudioSetup.json"
    own = {name.lower(), *(x.lower() for x in agreed)} | OWN_CONTENT
    if setup.is_file():
        own.add(str(json.loads(setup.read_text("utf-8-sig")).get("module", "")).lower())
    content = root / "Content"
    for f in sorted(content.iterdir()) if content.is_dir() else []:
        if f.is_dir() and f.name.lower() not in own:
            out.append(f"Content/{f.name} belongs in Content/ThirdParty or Content/{name}")
        elif f.suffix in (".uasset", ".umap"):
            out.append(f"Content/{f.name} lies loose. Put it into a feature folder")
    return out


if __name__ == "__main__":
    problems = check(sys.argv[1] if len(sys.argv) > 1 else ".")
    print("\n".join("FIX " + x for x in problems) or "Structure OK")
    sys.exit(bool(problems))
