import hashlib
import importlib.util
from pathlib import Path
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / 'scripts/android-socket.py'
spec = importlib.util.spec_from_file_location('android_socket', SCRIPT)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

class SocketOverlayTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.original_files = module.FILES.copy()
        self.addCleanup(lambda: setattr(module, 'FILES', self.original_files))
        self.names = list(module.FILES)
        self.sources = [module.SOCKET_OLD + '\n', module.DIR_OLD + '\n']
        for name, source in zip(self.names, self.sources):
            p = self.root / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(source)
            module.FILES[name] = hashlib.sha256(source.encode()).hexdigest()

    def test_android_socket_root_and_atomic_private_permissions(self):
        module.transform(self.root)
        socket = (self.root / self.names[0]).read_text()
        cli = (self.root / self.names[1]).read_text()
        self.assertIn('fs::canonicalize("/data/local/tmp")', socket)
        self.assertIn('#[cfg(not(target_os = "android"))]', socket)
        self.assertIn('Permissions::from_mode(0o700)', cli)
        self.assertIn('#[cfg(all(not(windows), not(target_os = "android")))]', cli)
        with self.assertRaises(ValueError):
            module.transform(self.root)

    def test_mismatched_second_file_does_not_change_first(self):
        (self.root / self.names[1]).write_text('unexpected source')
        with self.assertRaises(ValueError):
            module.transform(self.root)
        self.assertEqual((self.root / self.names[0]).read_text(), self.sources[0])

    def test_missing_context_is_rejected_before_writes(self):
        wrong = 'valid hash, wrong context\n'
        (self.root / self.names[1]).write_text(wrong)
        module.FILES[self.names[1]] = hashlib.sha256(wrong.encode()).hexdigest()
        with self.assertRaises(ValueError):
            module.transform(self.root)
        self.assertEqual((self.root / self.names[0]).read_text(), self.sources[0])

if __name__ == '__main__':
    unittest.main()
