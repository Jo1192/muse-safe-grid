"""Tests for safe_grid.queue (stdlib unittest)."""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from safe_grid.queue import Queue


class TestQueue(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.q = Queue(os.path.join(self.tmp.name, "data"))

    def tearDown(self):
        self.tmp.cleanup()

    def test_submit_and_get(self):
        task = self.q.submit("hello", "out.txt")
        self.assertEqual(task.status, "pending")
        found = self.q.get(task.id)
        self.assertIsNotNone(found)
        self.assertEqual(found.prompt, "hello")

    def test_empty_prompt_rejected(self):
        with self.assertRaises(ValueError):
            self.q.submit("   ")

    def test_status_flow(self):
        task = self.q.submit("work")
        task.status = "running"
        self.q.update(task)
        self.assertEqual(self.q.get(task.id).status, "running")
        task.status = "done"
        task.result_path = "/tmp/x"
        self.q.update(task)
        self.assertEqual(self.q.get(task.id).result_path, "/tmp/x")

    def test_next_pending_order(self):
        a = self.q.submit("first")
        b = self.q.submit("second")
        self.assertEqual(self.q.next_pending().id, a.id)
        a.status = "done"
        self.q.update(a)
        self.assertEqual(self.q.next_pending().id, b.id)

    def test_persistence(self):
        task = self.q.submit("persist me")
        q2 = Queue(os.path.join(self.tmp.name, "data"))
        self.assertEqual(q2.get(task.id).prompt, "persist me")


if __name__ == "__main__":
    unittest.main()
