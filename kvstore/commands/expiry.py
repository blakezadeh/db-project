"""EXPIRE / TTL"""

import math

from ..resp import KVError


class ExpiryCommands:
    """time-to-live commands"""

    def _cmd_expire(self, line):
        parts = line.split()
        if len(parts) != 3:
            raise KVError("EXPIRE requires a key and a number of seconds")
        key = parts[1]
        try:
            seconds = int(parts[2])
        except ValueError:
            raise KVError("EXPIRE seconds must be an integer") from None
        self._purge_if_expired(key)
        if not self._data.contains(key):
            return ["0"]
        timestamp = self._clock() + seconds
        self._apply_expireat(key, timestamp)
        self._commit_record(f"EXPIREAT {key} {timestamp!r}")
        return ["1"]

    def _cmd_ttl(self, line):
        parts = line.split()
        if len(parts) != 2:
            raise KVError("TTL requires exactly one key")
        key = parts[1]
        if self._live_entry(key) is None:
            return ["-2"]
        timestamp = self._expiry.get(key)
        if timestamp is None:
            return ["-1"]
        return [str(math.ceil(timestamp - self._clock()))]
