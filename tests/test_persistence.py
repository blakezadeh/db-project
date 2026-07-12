"""persistence tests - state has to come back after a restart"""

import os
import unittest

from helpers import EngineTestCase


class TestPersistence(EngineTestCase):
    def test_data_file_created_on_startup(self):
        self.assertTrue(os.path.exists(self.path))

    def test_set_survives_restart(self):
        self.run_cmd("SET k v")
        self.restart()
        self.assertEqual(self.run_cmd("GET k"), ["v"])

    def test_last_write_wins_after_restart(self):
        self.run_cmd("SET k v1")
        self.run_cmd("SET k v2")
        self.restart()
        self.assertEqual(self.run_cmd("GET k"), ["v2"])

    def test_del_survives_restart(self):
        self.run_cmd("SET k v")
        self.run_cmd("DEL k")
        self.restart()
        self.assertEqual(self.run_cmd("GET k"), [""])

    def test_hash_and_list_survive_restart(self):
        self.run_cmd("HSET user name alice")
        self.run_cmd("RPUSH q a")
        self.run_cmd("RPUSH q b")
        self.restart()
        self.assertEqual(self.run_cmd("HGET user name"), ["alice"])
        self.assertEqual(self.run_cmd("LRANGE q 0 -1"), ["a", "b"])

    def test_counter_survives_restart(self):
        self.run_cmd("INCR n")
        self.run_cmd("INCR n")
        self.run_cmd("DECR n")
        self.restart()
        self.assertEqual(self.run_cmd("GET n"), ["1"])

    def test_expiry_survives_restart(self):
        self.run_cmd("SET k v")
        self.run_cmd("EXPIRE k 10000")
        self.restart()
        self.assertEqual(self.run_cmd("TTL k"), ["10000"])
        self.clock.advance(11)
        self.restart()
        self.assertEqual(self.run_cmd("GET k"), [""])

    def test_pop_survives_restart(self):
        for v in ["a", "b", "c"]:
            self.run_cmd(f"RPUSH q {v}")
        self.run_cmd("LPOP q")
        self.restart()
        self.assertEqual(self.run_cmd("LRANGE q 0 -1"), ["b", "c"])

    def test_flushdb_empties_file(self):
        self.run_cmd("SET k v")
        self.run_cmd("FLUSHDB")
        self.restart()
        self.assertEqual(self.run_cmd("GET k"), [""])
        self.assertEqual(os.path.getsize(self.path), 0)

    def test_torn_final_record_is_tolerated(self):
        # fake a crash mid-write: partial record with no newline at the end
        self.run_cmd("SET good value")
        self.engine.close()
        with open(self.path, "a", encoding="utf-8") as fh:
            fh.write("SET half")
        self.restart()
        self.assertEqual(self.run_cmd("GET good"), ["value"])

    def test_writes_are_on_disk_immediately(self):
        self.run_cmd("SET k v")
        with open(self.path, encoding="utf-8") as fh:
            self.assertIn("SET k v", fh.read())


if __name__ == "__main__":
    unittest.main()
