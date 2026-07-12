"""RANGE - lexicographic key range queries."""

from ..resp import KVError


class RangeCommands:
    """range query commands"""

    def _cmd_range(self, line):
        parts = line.split()
        if len(parts) != 3:
            raise KVError("RANGE requires a start key and an end key")
        _, start, end = parts
        out = []
        for key, _value in self._data.range(start, end):
            if not self._purge_if_expired(key):
                out.append(key)
        return out
