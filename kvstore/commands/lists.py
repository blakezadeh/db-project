"""LPUSH / RPUSH / LPOP / RPOP / LRANGE"""

from .. import entry, resp
from ..resp import KVError


class ListCommands:
    """list commands"""

    def _list_payload(self, key):
        """get the list at key (or None). raises if key isnt a list"""
        item = self._live_entry(key)
        if item is None:
            return None
        kind, payload = item
        if kind != entry.LIST:
            raise KVError(f"key holds a {kind}, not a list")
        return payload

    def _cmd_lpush(self, line):
        return self._push(line, "LPUSH")

    def _cmd_rpush(self, line):
        return self._push(line, "RPUSH")

    def _push(self, line, op):
        parts = line.split(maxsplit=2)
        if len(parts) < 3:
            raise KVError(f"{op} requires a key and a value")
        _, key, value = parts
        length = self._apply_push(key, value, left=(op == "LPUSH"))
        self._commit_record(f"{op} {key} {value}")
        return [str(length)]

    def _cmd_lpop(self, line):
        return self._pop(line, "LPOP")

    def _cmd_rpop(self, line):
        return self._pop(line, "RPOP")

    def _pop(self, line, op):
        parts = line.split()
        if len(parts) != 2:
            raise KVError(f"{op} requires exactly one key")
        key = parts[1]
        self._purge_if_expired(key)
        value = self._apply_pop(key, left=(op == "LPOP"))
        if value is None:
            return [resp.NIL]
        self._commit_record(f"{op} {key}")
        return [value]

    def _cmd_lrange(self, line):
        parts = line.split()
        if len(parts) != 4:
            raise KVError("LRANGE requires a key, a start and a stop index")
        try:
            start, stop = int(parts[2]), int(parts[3])
        except ValueError:
            raise KVError("LRANGE indexes must be integers") from None
        payload = self._list_payload(parts[1])
        if payload is None:
            return []
        n = len(payload)
        if start < 0:
            start = max(n + start, 0)
        if stop < 0:
            stop = n + stop
        stop = min(stop, n - 1)
        if start > stop:
            return []
        return list(payload[start : stop + 1])
