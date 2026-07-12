"""shared test helpers"""

import os
import tempfile
import unittest

from kvstore.engine import Engine


class FakeClock:
    """fake clock so ttl tests dont have to actually sleep"""

    def __init__(self, start=1_000_000.0):
        self.now = start

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds


class EngineTestCase(unittest.TestCase):
    """base class - gives each test a fresh engine with a temp data file"""

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.dir.name, "data.db")
        self.clock = FakeClock()
        self.engine = Engine(self.path, clock=self.clock)

    def tearDown(self):
        self.engine.close()
        self.dir.cleanup()

    def run_cmd(self, line):
        return self.engine.execute(line)

    def restart(self):
        """simulate a restart - close and replay the log"""
        self.engine.close()
        self.engine = Engine(self.path, clock=self.clock)
