import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import app

SPEC = importlib.util.spec_from_file_location(
    "stickman_runner", ROOT / "motores" / "stickman_ricks" / "run_factory_test.py"
)
runner = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(runner)


class StickmanDeliveryTests(unittest.TestCase):
    def test_delivery_uses_ready_videos_folder_contract(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            source = base / "demo.mp4"
            source.write_bytes(b"x" * 150_000)
            projects = base / "projetos"
            (projects / "randomizando").mkdir(parents=True)
            folder, mp4 = runner.create_delivery(
                projects, "randomizando", "Teste de humor", "job-123", source, "humor"
            )
            self.assertTrue(mp4.is_file())
            self.assertTrue((folder / "roteiro.json").is_file())
            self.assertTrue((folder / "publicacao.txt").is_file())
            metadata = json.loads((folder / "roteiro.json").read_text(encoding="utf-8"))
            self.assertEqual(metadata["titulo"], "Teste de humor")
            with patch.object(app, "PROJETOS", projects):
                videos = app.lista_videos("randomizando")
            self.assertEqual(len(videos), 1)
            self.assertTrue(videos[0]["pronto"])
            self.assertIn("9x16", videos[0]["videos"])
            self.assertEqual(videos[0]["titulo"], "Teste de humor")

    def test_rejects_invalid_channel_and_missing_mp4(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "projetos"
            root.mkdir()
            with self.assertRaises(ValueError):
                runner.create_delivery(root, "../fora", "Teste", "job", Path("missing.mp4"))
            with self.assertRaises(ValueError):
                runner.create_delivery(root, "randomizando", "Teste", "job", Path("missing.mp4"))


if __name__ == "__main__":
    unittest.main()
