"""Tests for safe_grid.files path guards (stdlib unittest)."""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from safe_grid.files import UnsafePathError, resolve_safe_path, verify_syntax, write_text


class TestSafeFiles(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = os.path.join(self.tmp.name, "work")
        os.makedirs(self.root)

    def tearDown(self):
        self.tmp.cleanup()

    def test_normal_write(self):
        path = write_text(self.root, "sub/out.txt", "hello")
        self.assertTrue(path.startswith(os.path.realpath(self.root)))
        with open(path) as fh:
            self.assertEqual(fh.read(), "hello")

    def test_traversal_rejected(self):
        for bad in ("../escape.txt", "sub/../../escape.txt", "/etc/passwd"):
            with self.assertRaises(UnsafePathError, msg=bad):
                resolve_safe_path(self.root, bad)

    def test_env_rejected(self):
        with self.assertRaises(UnsafePathError):
            resolve_safe_path(self.root, ".env")
        with self.assertRaises(UnsafePathError):
            resolve_safe_path(self.root, "sub/.env")

    def test_secret_like_rejected(self):
        for bad in ("api.key", "id_rsa.pem", "my-secret.txt"):
            with self.assertRaises(UnsafePathError, msg=bad):
                resolve_safe_path(self.root, bad)

    def test_symlink_escape_rejected(self):
        outside = os.path.join(self.tmp.name, "outside.txt")
        with open(outside, "w") as fh:
            fh.write("x")
        os.symlink(outside, os.path.join(self.root, "link.txt"))
        with self.assertRaises(UnsafePathError):
            resolve_safe_path(self.root, "link.txt")

    def test_verify_syntax(self):
        ok, _ = verify_syntax("a.py", "x = 1\n")
        self.assertTrue(ok)
        ok, msg = verify_syntax("a.py", "def broken(:\n")
        self.assertFalse(ok)
        ok, _ = verify_syntax("a.json", '{"a": 1}')
        self.assertTrue(ok)
        ok, _ = verify_syntax("a.json", "{bad")
        self.assertFalse(ok)


if __name__ == "__main__":
    unittest.main()
