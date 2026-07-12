"""INCR / DECR"""

from ..resp import KVError


class CounterCommands:
    """numeric counter commands"""

    def _cmd_incr(self, line):
        return self._step(line, "INCR", 1)

    def _cmd_decr(self, line):
        return self._step(line, "DECR", -1)

    def _step(self, line, op, delta):
        parts = line.split()
        if len(parts) != 2:
            raise KVError(f"{op} requires exactly one key")
        key = parts[1]
        self._purge_if_expired(key)
        value = self._apply_incr(key, delta)
        self._commit_record(f"{op} {key}")
        return [str(value)]
