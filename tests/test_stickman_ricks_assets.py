import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KIT = ROOT / "motores" / "stickman_ricks" / "original"


class StickmanRicksAssetsTests(unittest.TestCase):
    def test_catalog_keeps_stickman_unavailable_until_full_pipeline(self):
        catalog = json.loads((ROOT / "motores" / "catalogo.json").read_text(encoding="utf-8"))
        engine = next(item for item in catalog["engines"] if item["id"] == "stickman")
        self.assertEqual(engine["status"], "planned")
        self.assertFalse(engine.get("adapter"))

    def test_original_kit_core_files_are_present(self):
        required = [
            "LICENSE", "THIRD_PARTY_NOTICES.md", "RULEBOOK.md",
            "characters/rick.js", "engine/web/main_template.js",
            "engine/web/motion.js", "engine/web/paint.js",
            "blender/build.py", "tools/new_project.py",
            "tools/build_toon.py", "tools/render_pc.mjs",
            "docs/01_STYLE_BIBLE.md", "docs/04_PIPELINE.md",
        ]
        missing = [name for name in required if not (KIT / name).is_file()]
        self.assertEqual(missing, [], f"Arquivos originais ausentes: {missing}")

    def test_original_readme_and_rulebook_are_not_empty(self):
        for name in ("README.md", "RULEBOOK.md", "docs/01_STYLE_BIBLE.md"):
            self.assertGreater((KIT / name).stat().st_size, 1000, name)


if __name__ == "__main__":
    unittest.main()
