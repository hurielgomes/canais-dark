import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import engine_registry

class StickmanRicksAdapterTests(unittest.TestCase):
    def test_registered_and_executable(self):
        self.assertTrue(engine_registry.is_engine_executable('stickman'))
        self.assertEqual(engine_registry.get_adapter('stickman').engine_id, 'stickman')

    def test_command_points_to_dynamic_runtime(self):
        adapter = engine_registry.get_adapter('stickman')
        cmd = adapter.build_command({'canal':'randomizando','tema':'Teste de humor','formatos':'9x16','id':'job123'}, ROOT, 'python')
        self.assertIn('run_dynamic_story.py', cmd[2])
        self.assertIn('--canal', cmd)
        self.assertIn('--tema', cmd)
        self.assertIn('--job-id', cmd)

    def test_rejects_horizontal_and_mixed_formats(self):
        adapter = engine_registry.get_adapter('stickman')
        for fmt in ('16x9', '9x16,16x9'):
            with self.assertRaises(ValueError):
                adapter.validate_job({'canal':'randomizando','tema':'Teste','formatos':fmt})

if __name__ == '__main__':
    unittest.main()
