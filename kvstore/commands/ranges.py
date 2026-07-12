"""RANGE - lexicographic key range queries.

output is the matching keys one per line followed by END so the reader
knows the list is done. "" (empty quotes) as a bound means unbounded on
that side, e.g. RANGE "" c is everything up to c.
"""

from .. import resp
from ..resp import KVError


def _unquote(token):
    """turn "" (and "abc") into the actual string without the quotes"""
    if len(token) >= 2 and token[0] == '"' and token[-1] == '"':
        return token[1:-1]
    return token


class RangeCommands:
    """range query commands"""

    def _cmd_range(self, line):
        parts = line.split()
        if len(parts) != 3:
            raise KVError("RANGE requires a start key and an end key")
        start = _unquote(parts[1])
        end = _unquote(parts[2])
        out = []
        for key, _value in self._data.range(start, None if end == "" else end):
            if not self._purge_if_expired(key):
                out.append(key)
        out.append(resp.END)
        return out
