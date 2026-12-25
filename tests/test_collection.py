"""Collection-level checks for the Animation Movie Test Skills catalog.

This suite covers the whole collection (not a single skill module): it runs the
offline catalog checker and verifies that every module registered under
`skills/` is complete enough to be installed and discovered by Codex.

Run from the collection root (no extra dependencies required):

    python -m unittest discover -s tests -v
"""
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"


class CollectionTests(unittest.TestCase):
    def setUp(self):
        self.modules = sorted(p for p in SKILLS.iterdir() if p.is_dir() and not p.name.startswith("."))

    def test_catalog_checker_passes(self):
        """tools/check_collection.py must exit 0 and report the module count."""
        result = subprocess.run(
            [sys.executable, str(ROOT / "tools" / "check_collection.py")],
            capture_output=True, text=True, cwd=ROOT,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("OK:", result.stdout)

    def test_every_module_has_required_files(self):
        """Each skill ships SKILL.md, README.md, agents/openai.yaml and a script entry."""
        self.assertTrue(self.modules, "no modules under skills/")
        for module in self.modules:
            with self.subTest(module=module.name):
                self.assertTrue((module / "SKILL.md").is_file())
                self.assertTrue((module / "README.md").is_file())
                self.assertTrue((module / "agents" / "openai.yaml").is_file())
                self.assertTrue((module / "install.py").is_file())

    def test_every_module_names_itself_in_frontmatter(self):
        """SKILL.md frontmatter name must equal the module directory name."""
        for module in self.modules:
            with self.subTest(module=module.name):
                text = (module / "SKILL.md").read_text(encoding="utf-8-sig")
                parts = text.split("---", 2)
                self.assertEqual(len(parts), 3, "frontmatter must be fenced by ---")
                header = parts[1]
                self.assertIn(f"name: {module.name}", header)

    def test_every_module_ships_tests(self):
        """Each module keeps its own offline tests directory."""
        for module in self.modules:
            with self.subTest(module=module.name):
                tests_dir = module / "tests"
                self.assertTrue(tests_dir.is_dir(), f"{module.name} has no tests/")
                self.assertTrue(list(tests_dir.glob("test_*.py")), f"{module.name} tests/ is empty")

    def test_modules_have_no_nested_skills(self):
        """A skill must not hide another SKILL.md inside its own tree."""
        for module in self.modules:
            with self.subTest(module=module.name):
                nested = [p for p in module.rglob("SKILL.md") if p != module / "SKILL.md"]
                self.assertEqual(nested, [], f"nested SKILL.md in {module.name}: {nested}")


if __name__ == "__main__":
    unittest.main()
