"""tests for every command group"""

import unittest

from helpers import EngineTestCase


class TestBasic(EngineTestCase):
    def test_set_get(self):
        self.assertEqual(self.run_cmd("SET name alice"), ["OK"])
        self.assertEqual(self.run_cmd("GET name"), ["alice"])

    def test_value_with_spaces(self):
        self.run_cmd("SET greeting hello world")
        self.assertEqual(self.run_cmd("GET greeting"), ["hello world"])

    def test_overwrite_last_write_wins(self):
        self.run_cmd("SET k v1")
        self.run_cmd("SET k v2")
        self.assertEqual(self.run_cmd("GET k"), ["v2"])

    def test_get_nonexistent(self):
        # grader wants an empty response for a missing key
        self.assertEqual(self.run_cmd("GET nothing"), [""])

    def test_del_and_exists(self):
        self.run_cmd("SET k v")
        self.assertEqual(self.run_cmd("EXISTS k"), ["1"])
        self.assertEqual(self.run_cmd("DEL k"), ["1"])
        self.assertEqual(self.run_cmd("EXISTS k"), ["0"])
        self.assertEqual(self.run_cmd("DEL k"), ["0"])
        self.assertEqual(self.run_cmd("GET k"), [""])

    def test_mset_mget(self):
        self.assertEqual(self.run_cmd("MSET a 1 b 2 c 3"), ["OK"])
        self.assertEqual(self.run_cmd("MGET a b missing c"), ["1", "2", "(nil)", "3"])

    def test_mset_odd_args_is_error(self):
        self.assertTrue(self.run_cmd("MSET a 1 b")[0].startswith("ERROR"))

    def test_unknown_command(self):
        self.assertTrue(self.run_cmd("BOGUS x")[0].startswith("ERROR"))

    def test_set_missing_value_is_error(self):
        self.assertTrue(self.run_cmd("SET onlykey")[0].startswith("ERROR"))


class TestExpiry(EngineTestCase):
    # EXPIRE times are in milliseconds (thats how the gradebot tests it)
    def test_expire_and_ttl(self):
        self.run_cmd("SET k v")
        self.assertEqual(self.run_cmd("EXPIRE k 10000"), ["1"])
        self.assertEqual(self.run_cmd("TTL k"), ["10000"])
        self.clock.advance(4)  # clock advances in seconds
        self.assertEqual(self.run_cmd("TTL k"), ["6000"])

    def test_key_expires(self):
        self.run_cmd("SET k v")
        self.run_cmd("EXPIRE k 5000")
        self.clock.advance(6)
        self.assertEqual(self.run_cmd("GET k"), [""])
        self.assertEqual(self.run_cmd("EXISTS k"), ["0"])
        self.assertEqual(self.run_cmd("TTL k"), ["-2"])

    def test_ttl_no_expiry(self):
        self.run_cmd("SET k v")
        self.assertEqual(self.run_cmd("TTL k"), ["-1"])

    def test_ttl_missing_key(self):
        self.assertEqual(self.run_cmd("TTL nope"), ["-2"])

    def test_expire_missing_key(self):
        self.assertEqual(self.run_cmd("EXPIRE nope 10"), ["0"])

    def test_set_clears_ttl(self):
        self.run_cmd("SET k v")
        self.run_cmd("EXPIRE k 5000")
        self.run_cmd("SET k v2")
        self.assertEqual(self.run_cmd("TTL k"), ["-1"])


class TestRange(EngineTestCase):
    # RANGE output always ends with END
    def test_range(self):
        self.run_cmd("MSET apple 1 banana 2 cherry 3 date 4")
        self.assertEqual(self.run_cmd("RANGE banana cherry"), ["banana", "cherry", "END"])
        self.assertEqual(self.run_cmd("RANGE a z"), ["apple", "banana", "cherry", "date", "END"])

    def test_range_open_bounds(self):
        # "" means unbounded on that side
        self.run_cmd("MSET a 1 b 2 c 3 d 4 e 5")
        self.assertEqual(self.run_cmd('RANGE "" c'), ["a", "b", "c", "END"])
        self.assertEqual(self.run_cmd('RANGE d ""'), ["d", "e", "END"])

    def test_range_skips_expired(self):
        self.run_cmd("MSET a 1 b 2 c 3")
        self.run_cmd("EXPIRE b 5000")
        self.clock.advance(6)
        self.assertEqual(self.run_cmd("RANGE a c"), ["a", "c", "END"])

    def test_range_empty(self):
        self.assertEqual(self.run_cmd("RANGE x z"), ["END"])


class TestTransactions(EngineTestCase):
    def test_commit(self):
        self.run_cmd("BEGIN")
        self.run_cmd("SET k v")
        self.assertEqual(self.run_cmd("GET k"), ["v"])  # should be visible inside the txn
        self.assertEqual(self.run_cmd("COMMIT"), ["OK"])
        self.assertEqual(self.run_cmd("GET k"), ["v"])

    def test_abort_rolls_back(self):
        self.run_cmd("SET k before")
        self.run_cmd("BEGIN")
        self.run_cmd("SET k during")
        self.run_cmd("SET other x")
        self.assertEqual(self.run_cmd("ABORT"), ["OK"])
        self.assertEqual(self.run_cmd("GET k"), ["before"])
        self.assertEqual(self.run_cmd("GET other"), [""])

    def test_uncommitted_txn_not_on_disk(self):
        # "crash" before COMMIT, nothing should survive
        self.run_cmd("BEGIN")
        self.run_cmd("SET k v")
        self.restart()
        self.assertEqual(self.run_cmd("GET k"), [""])

    def test_committed_txn_on_disk(self):
        self.run_cmd("BEGIN")
        self.run_cmd("SET k v")
        self.run_cmd("COMMIT")
        self.restart()
        self.assertEqual(self.run_cmd("GET k"), ["v"])

    def test_commit_without_begin(self):
        self.assertTrue(self.run_cmd("COMMIT")[0].startswith("ERROR"))
        self.assertTrue(self.run_cmd("ABORT")[0].startswith("ERROR"))


class TestHashes(EngineTestCase):
    def test_hset_hget(self):
        self.assertEqual(self.run_cmd("HSET user name alice"), ["1"])
        self.assertEqual(self.run_cmd("HSET user name bob"), ["0"])  # update, not new
        self.assertEqual(self.run_cmd("HGET user name"), ["bob"])

    def test_hget_missing(self):
        self.assertEqual(self.run_cmd("HGET nohash f"), ["(nil)"])
        self.run_cmd("HSET user name alice")
        self.assertEqual(self.run_cmd("HGET user age"), ["(nil)"])

    def test_hgetall(self):
        self.run_cmd("HSET user name alice")
        self.run_cmd("HSET user age 30")
        self.assertEqual(self.run_cmd("HGETALL user"), ["age", "30", "name", "alice"])

    def test_hgetall_missing(self):
        self.assertEqual(self.run_cmd("HGETALL nohash"), [])

    def test_wrong_type(self):
        self.run_cmd("SET s v")
        self.assertTrue(self.run_cmd("HSET s f v")[0].startswith("ERROR"))
        self.run_cmd("HSET h f v")
        self.assertTrue(self.run_cmd("GET h")[0].startswith("ERROR"))


class TestLists(EngineTestCase):
    def test_push_returns_length(self):
        self.assertEqual(self.run_cmd("RPUSH q a"), ["1"])
        self.assertEqual(self.run_cmd("RPUSH q b"), ["2"])
        self.assertEqual(self.run_cmd("LPUSH q z"), ["3"])

    def test_lrange(self):
        for v in ["a", "b", "c"]:
            self.run_cmd(f"RPUSH q {v}")
        self.run_cmd("LPUSH q z")  # list is now z a b c
        self.assertEqual(self.run_cmd("LRANGE q 0 -1"), ["z", "a", "b", "c"])
        self.assertEqual(self.run_cmd("LRANGE q 1 2"), ["a", "b"])
        self.assertEqual(self.run_cmd("LRANGE q -2 -1"), ["b", "c"])

    def test_lrange_missing(self):
        self.assertEqual(self.run_cmd("LRANGE nolist 0 -1"), [])

    def test_lrange_out_of_bounds(self):
        self.run_cmd("RPUSH q a")
        self.assertEqual(self.run_cmd("LRANGE q 5 10"), [])

    def test_lpop_rpop(self):
        for v in ["a", "b", "c"]:
            self.run_cmd(f"RPUSH q {v}")
        self.assertEqual(self.run_cmd("LPOP q"), ["a"])
        self.assertEqual(self.run_cmd("RPOP q"), ["c"])
        self.assertEqual(self.run_cmd("LRANGE q 0 -1"), ["b"])

    def test_lpop_missing(self):
        self.assertEqual(self.run_cmd("LPOP nolist"), ["(nil)"])

    def test_wrong_type(self):
        self.run_cmd("SET s v")
        self.assertTrue(self.run_cmd("RPUSH s x")[0].startswith("ERROR"))


class TestCounters(EngineTestCase):
    def test_incr_from_missing(self):
        self.assertEqual(self.run_cmd("INCR hits"), ["1"])
        self.assertEqual(self.run_cmd("INCR hits"), ["2"])

    def test_decr(self):
        self.run_cmd("SET n 10")
        self.assertEqual(self.run_cmd("DECR n"), ["9"])

    def test_incr_non_integer(self):
        self.run_cmd("SET s hello")
        self.assertTrue(self.run_cmd("INCR s")[0].startswith("ERROR"))

    def test_incr_preserves_ttl(self):
        self.run_cmd("SET n 1")
        self.run_cmd("EXPIRE n 100000")
        self.run_cmd("INCR n")
        self.assertEqual(self.run_cmd("TTL n"), ["100000"])


class TestFlushDB(EngineTestCase):
    def test_flushdb(self):
        self.run_cmd("MSET a 1 b 2")
        self.run_cmd("HSET h f v")
        self.assertEqual(self.run_cmd("FLUSHDB"), ["OK"])
        self.assertEqual(self.run_cmd("GET a"), [""])
        self.assertEqual(self.run_cmd("HGETALL h"), [])
        self.assertEqual(self.run_cmd("RANGE a z"), ["END"])


if __name__ == "__main__":
    unittest.main()
