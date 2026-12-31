import hashlib
import importlib.util
from pathlib import Path
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / 'scripts/android-sandbox-guard.py'
spec = importlib.util.spec_from_file_location('android_sandbox_guard', SCRIPT)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class SandboxGuardOverlayTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.path = self.root / module.FILE
        self.path.parent.mkdir(parents=True)
        self.original_hash = module.PINNED_SHA256
        self.addCleanup(lambda: setattr(module, 'PINNED_SHA256', self.original_hash))

    def put(self, text):
        self.path.write_text(text)
        module.PINNED_SHA256 = hashlib.sha256(text.encode()).hexdigest()

    def test_guard_applies_only_on_android_and_rejects_missing_required_sandbox(self):
        self.put(module.OLD + '\n')
        module.transform(self.root)
        patched = self.path.read_text()
        self.assertIn('#[cfg(target_os = "android")]', patched)
        self.assertIn('self.should_sandbox(request.permissions, preference, enforce_managed_network)', patched)
        self.assertEqual(patched.count('return Err(SandboxTransformError::SandboxUnavailable);'), 2)
        with self.assertRaises(ValueError):
            module.transform(self.root)

    def test_hash_or_context_mismatch_does_not_modify_source(self):
        self.put('source without matching context\n')
        with self.assertRaises(ValueError):
            module.transform(self.root)
        self.assertEqual(self.path.read_text(), 'source without matching context\n')
        self.path.write_text('different source\n')
        with self.assertRaises(ValueError):
            module.transform(self.root)
        self.assertEqual(self.path.read_text(), 'different source\n')


if __name__ == '__main__':
    unittest.main()
