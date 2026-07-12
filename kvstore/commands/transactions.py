"""BEGIN / COMMIT / ABORT"""

from .. import resp
from ..resp import KVError


class TransactionCommands:
    """transaction block commands"""

    def _cmd_begin(self, line):
        if len(line.split()) != 1:
            raise KVError("BEGIN takes no arguments")
        if self._in_txn:
            raise KVError("nested transactions are not supported")
        self._txn_snapshot = self._snapshot_state()
        self._txn_buffer = []
        self._in_txn = True
        return [resp.OK]

    def _cmd_commit(self, line):
        if len(line.split()) != 1:
            raise KVError("COMMIT takes no arguments")
        if not self._in_txn:
            raise KVError("no transaction in progress")
        self._log.append_many(self._txn_buffer)
        self._end_txn()
        return [resp.OK]

    def _cmd_abort(self, line):
        if len(line.split()) != 1:
            raise KVError("ABORT takes no arguments")
        if not self._in_txn:
            raise KVError("no transaction in progress")
        self._restore_state(self._txn_snapshot)
        self._end_txn()
        return [resp.OK]

    def _end_txn(self):
        self._in_txn = False
        self._txn_buffer = []
        self._txn_snapshot = None
