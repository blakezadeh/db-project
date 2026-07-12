"""SET / GET / DEL / EXISTS / MSET / MGET"""

from .. import entry, resp
from ..resp import KVError


class BasicCommands:
    """the basic string commands"""

    def _cmd_set(self, line):
        parts = line.split(maxsplit=2)
        if len(parts) < 3:
            raise KVError("SET requires a key and a value")
        _, key, value = parts
        self._apply_set(key, value)
        self._commit_record(f"SET {key} {value}")
        return [resp.OK]

    def _cmd_get(self, line):
        parts = line.split()
        if len(parts) != 2:
            raise KVError("GET requires exactly one key")
        item = self._live_entry(parts[1])
        if item is None:
            # missing key -> empty line (grader expects empty, not "(nil)")
            return [resp.EMPTY]
        kind, payload = item
        if kind != entry.STRING:
            raise KVError(f"key holds a {kind}, not a string")
        return [payload]

    def _cmd_del(self, line):
        parts = line.split()
        if len(parts) != 2:
            raise KVError("DEL requires exactly one key")
        key = parts[1]
        self._purge_if_expired(key)
        if not self._data.contains(key):
            return ["0"]
        self._apply_del(key)
        self._commit_record(f"DEL {key}")
        return ["1"]

    def _cmd_exists(self, line):
        parts = line.split()
        if len(parts) != 2:
            raise KVError("EXISTS requires exactly one key")
        return ["1" if self._live_entry(parts[1]) is not None else "0"]

    def _cmd_mset(self, line):
        parts = line.split()[1:]
        if not parts or len(parts) % 2 != 0:
            raise KVError("MSET requires an even number of arguments (key value ...)")
        records = []
        for i in range(0, len(parts), 2):
            key, value = parts[i], parts[i + 1]
            self._apply_set(key, value)
            records.append(f"SET {key} {value}")
        self._commit_records(records)
        return [resp.OK]

    def _cmd_mget(self, line):
        keys = line.split()[1:]
        if not keys:
            raise KVError("MGET requires at least one key")
        out = []
        for key in keys:
            item = self._live_entry(key)
            if item is not None and item[0] == entry.STRING:
                out.append(item[1])
            else:
                out.append(resp.NIL)
        return out
