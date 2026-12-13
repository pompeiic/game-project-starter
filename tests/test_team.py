import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import connect_dashboard
import team_portal as team


class PortalTests(unittest.TestCase):
    def test_private_identity(self):
        valid = dict(
            id=42,
            full_name="org/reviews",
            private=True,
            visibility="private",
            default_branch="main",
            permissions={"push": True},
        )
        for change in (
            dict(id=11),
            dict(private=False),
            dict(visibility="public"),
            dict(full_name="different/repo"),
            dict(archived=True),
            dict(fork=True),
            dict(permissions={}),
        ):
            with (
                patch.object(team, "api", return_value=valid | change),
                self.assertRaises(ValueError),
            ):
                team.identify("org/reviews", 42, True)

    def test_shared_fields(self):
        for text in [
            "https://example.com",
            r"D:\work\data",
            "user@example.com",
            "token=test",
            "ghp_example",
            "/home/name/saved",
            "",
        ]:
            with self.assertRaises(ValueError):
                team.prepare("Title", "Accepted", text, [])
        files = team.prepare("Title", "Retest", "<em>literal</em>\n# sample", [])
        self.assertEqual(list(files), ["README.md"])
        self.assertIn(b"    # sample", files["README.md"])

    def test_isolation(self):
        with (
            tempfile.TemporaryDirectory() as folder,
            patch.dict(os.environ, LOCALAPPDATA=folder),
        ):
            root = Path(folder)
            other = root / "other"
            other.mkdir()
            with patch.object(
                team, "identify", return_value=dict(repo="org/reviews", id=42)
            ):
                team.connect(root, "org/reviews")
            self.assertIsNone(team.mapping(other))
            self.assertEqual(team.mapping(root)["id"], 42)
            with (
                patch.object(
                    team, "identify", return_value=dict(repo="org/other", id=43)
                ),
                self.assertRaises(ValueError),
            ):
                team.connect(root, "org/other")
            for name in ("index.html", "core.js", "projects.js"):
                (other / name).touch()
            (root / "sources.json").write_text('{"keep": 1}')
            connect_dashboard.configure(root, root, other)
            self.assertEqual(json.loads((root / "sources.json").read_text())["keep"], 1)
            self.assertEqual(list(other.glob("*.json")), [])

    def test_no_forced_updates(self):
        dest = {"repo": "org/reviews", "id": 9}
        with (
            patch.object(team, "identify", return_value=dest) as verify,
            patch.object(
                team,
                "api",
                side_effect=[
                    {"object": {"sha": "base"}},
                    {"tree": {"sha": "start"}},
                    {"sha": "blob"},
                    {"sha": "tree"},
                    {"sha": "commit"},
                    {},
                ],
            ) as api,
        ):
            team.publish(dest, team.prepare("Task", "Retest", "Example", []))
            self.assertEqual(verify.call_count, 2)
            self.assertEqual(api.call_args.args[-1], {"sha": "commit", "force": False})
