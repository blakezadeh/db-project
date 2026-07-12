"""FLUSHDB - delete all keys and empty the database file"""

from .. import resp
from ..resp import KVError


class AdminCommands:
    """management commands"""

    def _cmd_flushdb(self, line):
        if len(line.split()) != 1:
            raise KVError("FLUSHDB takes no arguments")
        if self._in_txn:
            raise KVError("FLUSHDB is not allowed inside a transaction")
        self._data.clear()
        self._expiry.clear()
        self._log.truncate()
        return [resp.OK]
