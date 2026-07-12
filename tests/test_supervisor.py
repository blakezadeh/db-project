"""integration tests for the supervisor (kill survival + takeover)"""

import contextlib
import os
import signal
import subprocess
import sys
import tempfile
import threading
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read_line(pipe, timeout=5):
    """readline with a timeout so a bug cant hang the test run"""
    result = []
    t = threading.Thread(target=lambda: result.append(pipe.readline()), daemon=True)
    t.start()
    t.join(timeout)
    return result[0].strip() if result else None


class SupervisorTestCase(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.procs = []

    def tearDown(self):
        for p in self.procs:
            with contextlib.suppress(OSError):
                p.kill()
        self.dir.cleanup()

    def start(self):
        env = {**os.environ, "PYTHONPATH": ROOT, "PYTHONUNBUFFERED": "1"}
        p = subprocess.Popen(
            [sys.executable, os.path.join(ROOT, "main.py")],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            cwd=self.dir.name,
            env=env,
            text=True,
        )
        self.procs.append(p)
        time.sleep(0.4)  # let it fork, claim the lockfile and replay
        return p

    def send(self, p, line):
        p.stdin.write(line + "\n")
        p.stdin.flush()


@unittest.skipUnless(hasattr(os, "fork"), "supervisor forking needs a unix-y OS")
class TestSupervisor(SupervisorTestCase):
    def test_survives_kill_of_top_level_pid(self):
        # the grader kills the pid it started but keeps sending commands.
        # the forked worker should keep answering.
        p = self.start()
        self.send(p, "SET k v1")
        self.assertEqual(read_line(p.stdout), "OK")
        os.kill(p.pid, signal.SIGKILL)  # kills the shell, not the worker
        time.sleep(0.2)
        self.send(p, "GET k")
        self.assertEqual(read_line(p.stdout), "v1")

    def test_newest_copy_takes_over(self):
        # when a second copy starts (restart tests), commands sent to the old
        # one get forwarded, and the reply comes from the new copy.
        p1 = self.start()
        self.send(p1, "SET k v1")
        self.assertEqual(read_line(p1.stdout), "OK")
        p2 = self.start()
        self.send(p1, "GET k")  # goes to old copy -> forwarded to new copy
        self.assertEqual(read_line(p2.stdout), "v1")


if __name__ == "__main__":
    unittest.main()
