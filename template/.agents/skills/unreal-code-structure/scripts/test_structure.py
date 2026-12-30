"""Self-check for check_structure.py: a clean project passes, each planted fault is found."""

import json
import tempfile
from pathlib import Path

from check_structure import check


def put(root, path, text=""):
    f = root / path
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(text, "utf8")


def module(root, name, uses=(), extra="", folder=None):
    names = ", ".join(f'"{x}"' for x in uses)
    put(root, f"Source/{folder or name}/{name}.Build.cs", "PrivateDependencyModuleNames.AddRange(new[] { " + names + " });\n" + extra)


def project(root, *modules):
    put(root, "Orchard.uproject", json.dumps({"Modules": [{"Name": n, "Type": t} for n, t in modules]}))
    put(root, "Source/Orchard/Orchard.cpp", 'IMPLEMENT_PRIMARY_GAME_MODULE(FDefaultGameModuleImpl, Orchard, "Orchard");')
    for folder in ("Orchard/Racing", "ThirdParty/OfficePack"):
        (root / "Content" / folder).mkdir(parents=True, exist_ok=True)


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp) / "good"
    project(root, ("Orchard", "Runtime"), ("OrchardRules", "Runtime"), ("OrchardEditor", "Editor"))
    module(root, "Orchard", ["Core", "OrchardRules"], 'if (Target.bBuildEditor) { PrivateDependencyModuleNames.Add("UnrealEd"); }\n// "OrchardEditor"\n')
    module(root, "OrchardRules", ["Core"])
    module(root, "OrchardEditor", ["Orchard", "UnrealEd"])
    assert check(root) == [], check(root)

    root = Path(tmp) / "bad"
    project(root, ("Orchard", "Runtime"), ("Rules", "Runtime"), ("Tools", "Editor"))
    module(root, "Orchard", ["Rules", "Tools", "UnrealEd"])
    module(root, "Rules", ["Orchard"], folder="Wrong")
    module(root, "Tools")
    module(root, "Forgotten")
    put(root, "Source/Tools/Tools.cpp", "IMPLEMENT_PRIMARY_GAME_MODULE(A, Tools, x);")
    put(root, "Content/Loose.uasset")
    put(root, "Content/OldPack/a.uasset")
    found = "\n".join(check(root))
    for text in ("should be called Rules", "Forgotten is missing", "editor module Tools", "editor module UnrealEd", "circle: Orchard > Rules > Orchard", "found 2", "Loose.uasset", "Content/OldPack"):
        assert text in found, (text, found)
    assert len(check(root)) == 8, found
    put(root, "Data/StructureExceptions.json", '{"content": ["OldPack"]}')
    assert "OldPack" not in "\n".join(check(root))
print("PASS")
