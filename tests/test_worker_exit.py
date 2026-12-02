"""The worker leaves soon after its input closes, also when a tool's library left a thread running (Fiji waited 10 s,
then killed it: exit 137, found with LabConstrictor-CAREamics on a GPU)."""

import time
import unittest
from pathlib import Path

import _paths  # noqa: F401  (must come first)

from labconstrictor_tools import worker
from labconstrictor_tools.client import WorkerProcess

APP = Path(__file__).resolve().parent / "lingering_app"


class WorkerExit(unittest.TestCase):
    def test_a_thread_left_running_by_a_tool_does_not_keep_the_worker_alive(self) -> None:
        worker_ = WorkerProcess(module="tools", pythonpath=[str(APP)])
        try:
            task = worker_.task("leaves_a_thread", {"seconds": 120.0})
            task.wait()
            self.assertEqual(task.status, "COMPLETE")
            started = time.monotonic()
            worker_.proc.stdin.close()
            returncode = worker_.proc.wait(timeout=60)
            waited = time.monotonic() - started
            self.assertEqual(returncode, 0)
            self.assertLess(waited, worker.EXIT_GRACE_S + 3.0, "the worker waited for the tool's thread")
            self.assertTrue(
                any("lingering-library-thread" in line for line in worker_.stderr), list(worker_.stderr)
            )
        finally:
            worker_.kill()


if __name__ == "__main__":
    unittest.main()
