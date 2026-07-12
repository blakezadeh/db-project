"""tests for the SortedIndex"""

import unittest

from kvstore.index import SortedIndex


class TestSortedIndex(unittest.TestCase):
    def setUp(self):
        self.idx = SortedIndex()

    def test_set_and_get(self):
        self.idx.set("a", 1)
        self.assertEqual(self.idx.get("a"), 1)
        self.assertIsNone(self.idx.get("missing"))
        self.assertEqual(self.idx.get("missing", "dflt"), "dflt")

    def test_last_write_wins(self):
        self.idx.set("a", 1)
        self.idx.set("a", 2)
        self.assertEqual(self.idx.get("a"), 2)
        self.assertEqual(len(self.idx), 1)

    def test_keys_stay_sorted(self):
        for key in ["pear", "apple", "mango", "banana"]:
            self.idx.set(key, key)
        self.assertEqual(self.idx.keys(), ["apple", "banana", "mango", "pear"])

    def test_delete(self):
        self.idx.set("a", 1)
        self.assertTrue(self.idx.delete("a"))
        self.assertFalse(self.idx.delete("a"))
        self.assertFalse(self.idx.contains("a"))

    def test_range_inclusive(self):
        for key in ["a", "b", "c", "d", "e"]:
            self.idx.set(key, key.upper())
        result = self.idx.range("b", "d")
        self.assertEqual([k for k, _ in result], ["b", "c", "d"])

    def test_range_empty(self):
        self.idx.set("a", 1)
        self.assertEqual(self.idx.range("x", "z"), [])

    def test_clone_is_independent(self):
        # changing the clone shouldnt touch the original
        self.idx.set("a", 1)
        copy = self.idx.clone()
        copy.set("a", 2)
        copy.set("b", 3)
        self.assertEqual(self.idx.get("a"), 1)
        self.assertFalse(self.idx.contains("b"))

    def test_clear(self):
        self.idx.set("a", 1)
        self.idx.clear()
        self.assertEqual(len(self.idx), 0)


if __name__ == "__main__":
    unittest.main()
