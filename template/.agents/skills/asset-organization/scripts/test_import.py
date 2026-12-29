"""Exercise the import guard on placeholder files outside the project."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).with_name("check_import.py").resolve()


class ImportTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        (self.root / "Test.uproject").touch()
        self.content = self.root / "Content"
        self.content.mkdir()

    def invoke(self, *args, status=0):
        result = subprocess.run([sys.executable, "-B", str(SCRIPT), *args], cwd=self.root,
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, status, result.stdout + result.stderr)
        return result.stdout.strip()

    def add(self, name):
        path = self.content / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"fixture")
        return path

    def test_vendor_import_and_strays(self):
        self.add("Meshes/SM_Old.uasset")
        batch = self.invoke("--vendor", "Office", "Rooms")
        self.add("ThirdParty/Office/Vendor chair.uasset")
        self.add("ThirdParty/Rooms/Preview.umap")
        self.invoke("--check", batch)
        for stray in ("ThirdParty/OfficeExtra/Chair.uasset", "Meshes/SM_New.uasset",
                      "Orchard/Lobby/SM_New.uasset", "Other/Map.umap"):
            self.add(stray)
            self.assertIn(stray, self.invoke("--check", batch, status=1))

    def test_vendor_edit_and_removal(self):
        item = self.add("ThirdParty/Office/Chair.uasset")
        batch = self.invoke("--vendor", "Office")
        item.write_bytes(b"overwritten")
        self.assertIn("Vendor original changed", self.invoke("--check", batch, status=1))
        item.unlink()
        self.assertIn("Removed", self.invoke("--check", batch, status=1))

    def test_new_studio_names_only(self):
        old = self.add("Orchard/Lobby/Legacy.uasset")
        batch = self.invoke("--project", "Orchard", "--feature", "Lobby")
        self.add("Orchard/Lobby/Materials/MI_Chair_Green_02.uasset")
        self.add("Orchard/Lobby/L_Lobby.umap")
        self.invoke("--check", batch)
        bad = self.add("Orchard/Lobby/New Material.uasset")
        self.assertIn(bad.name, self.invoke("--check", batch, status=1))
        self.assertEqual(old.read_bytes(), b"fixture")

    def test_invalid_destinations(self):
        self.invoke("--vendor", "../Office", status=2)
        self.invoke("--feature", "Lobby", "--project", "thirdparty", status=2)
        self.invoke("--feature", "bad name", "--project", "Orchard", status=2)
        self.assertFalse((self.root / "Saved").exists())


if __name__ == "__main__":
    unittest.main()
