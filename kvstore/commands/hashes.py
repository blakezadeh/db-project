"""HSET / HGET / HGETALL"""

from .. import entry, resp
from ..resp import KVError


class HashCommands:
    """hash map commands"""

    def _hash_payload(self, key, create=False):
        """get the hash index at key (or None). raises if key isnt a hash"""
        item = self._live_entry(key)
        if item is None:
            if not create:
                return None
            item = entry.new_hash()
            self._data.set(key, item)
        kind, payload = item
        if kind != entry.HASH:
            raise KVError(f"key holds a {kind}, not a hash")
        return payload

    def _cmd_hset(self, line):
        parts = line.split(maxsplit=3)
        if len(parts) < 4:
            raise KVError("HSET requires a hash, a field and a value")
        _, key, field, value = parts
        created = self._apply_hset(key, field, value)
        self._commit_record(f"HSET {key} {field} {value}")
        return ["1" if created else "0"]

    def _cmd_hget(self, line):
        parts = line.split()
        if len(parts) != 3:
            raise KVError("HGET requires a hash and a field")
        payload = self._hash_payload(parts[1])
        if payload is None:
            return [resp.NIL]
        value = payload.get(parts[2])
        return [value if value is not None else resp.NIL]

    def _cmd_hgetall(self, line):
        parts = line.split()
        if len(parts) != 2:
            raise KVError("HGETALL requires exactly one hash")
        payload = self._hash_payload(parts[1])
        if payload is None:
            return []
        out = []
        for field, value in payload.items():
            out.append(field)
            out.append(value)
        return out
