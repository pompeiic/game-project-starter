"""Validate the bundled Desk against a blank store, without a project checkout."""

import os, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "studio-desk"))


def run():
    with tempfile.TemporaryDirectory() as folder:
        os.environ["STUDIO_HOME"] = folder
        import studio, reviews

        # A test must never add its folders to the real T3 or look for updates.
        studio.basis.add_project = lambda path: True
        studio.updates.look = lambda base: {"available": False}

        client = studio.app.test_client()
        origin = studio.ORIGIN
        assert client.get("/api/projects", base_url=origin).json["projects"] == []
        response = client.post(
            "/api/projects",
            base_url=origin,
            headers={"Origin": origin},
            json={
                "name": "First game",
                "unreal": "FirstGame",
                "idea": "Find the lost sheep",
                "milestones": "First encounter",
            },
        )
        route = "/api/" + response.json["id"]
        p = client.get(route, base_url=origin).json
        assert (Path(p["path"]) / "FirstGame.uproject").is_file()
        assert client.get(route + "/unreal", base_url=origin).json["config"]["module"] == "FirstGame"
        assert p["milestones"] == ["M0 · Pre-production", "M1 · First encounter"]
        assert len(p["tasks"]) == 10
        import preproduction
        assert preproduction.PLANS[:2] == ["Grey box", "First playable"]
        kit = Path(__file__).resolve().parents[1]
        assert all(preproduction.gate(t) in (kit / "template/docs/gdd.md").read_text("utf8") for t in preproduction.PLANS)
        assert "continue, change or stop" in (Path(p["path"]) / "AGENTS.md").read_text("utf8")
        assert "Find the lost sheep" in (Path(p["path"]) / "docs/gdd.md").read_text("utf8")
        from github_setup import initial_files
        project = Path(p["path"])
        from preproduction import skill_files
        parts = skill_files()
        import json
        catalogue = json.loads((Path(__file__).resolve().parents[1] / "skills.json").read_text("utf8"))
        assert sum(part.endswith("/SKILL.md") for part in parts) == len(catalogue)
        # The page a new director sees first: nothing to play yet, no warnings.
        first = client.get(route + "/today", base_url=origin).json
        assert first["launchers"] == [] and "rules" not in [x["kind"] for x in first["health"]]
        for part, body in parts.items():
            for host in (".agents", ".claude"):
                path = f"{host}/skills/{part}"
                assert (project / path).read_text("utf8") == body and path in initial_files("")
        for path in ("Content/ThirdParty/<Pack>/", "Content/<Project>/<Feature>/"):
            assert path in (project / "AGENTS.md").read_text("utf8"), path
            assert path in parts["asset-pipeline/SKILL.md"], path
        for name in ("research-before-implementation", "unreal-regression", "asset-pipeline", "asset-organization"):
            skill = f"skills/{name}/SKILL.md"
            template = Path(__file__).resolve().parents[1] / "template/.agents" / skill
            assert f".agents/{skill}" in (project / "AGENTS.md").read_text("utf8")
            for host in (".agents", ".claude"):
                assert (project / host / skill).read_text("utf8") == template.read_text("utf8")
                assert f"{host}/{skill}" in initial_files("")
        assert p["tasks"] and p["docs"] and not p["playtest"]
        assert client.get(route + "/feedback", base_url=origin).json["rows"] == []
        for item in (
            "/",
            "/tokens.css",
            "/guide.js",
            "/desk.webmanifest",
            "/desk-icon/192.png",
        ):
            assert client.get(item, base_url=origin).status_code == 200
        root = Path(folder)
        cfg = {
            "root": folder,
            "revision": "a" * 40,
            "engine": str(root / "UnrealEditor.exe"),
        }
        assert not reviews.module_name(cfg)
        (root / "Example.uproject").touch()
        assert reviews.module_name(cfg) == "Example"
        assert not reviews.packet(
            p,
            p["tasks"][0],
            {"previews": {p["tasks"][0].get("code") or p["tasks"][0]["id"]: cfg}},
        )["ready"]
        key = p["tasks"][0].get("code") or p["tasks"][0]["id"]
        studio.config["projects"] = {p["path"]: {"previews": {key: cfg}}}
        for folder_name in (str(root), str(root / "missing")):
            cfg["root"] = folder_name
            result = client.get(route, base_url=origin)
            assert (
                result.status_code == 200
                and not result.json["previewInfo"][p["tasks"][0]["id"]]["ready"]
            )
        print("Desk smoke passed")


if __name__ == "__main__":
    run()
