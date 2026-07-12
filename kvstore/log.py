"""append-only log for persistence.
every write gets appended to data.db as one text line and fsynced right
away"""

import os


class AppendLog:
    """the append-only log file, one record per line"""

    def __init__(self, path):
        self.path = path
        # "a" mode creates data.db on first run and never truncates it.
        # keeping the handle open the whole time so no context manager,
        # close() takes care of it at the end
        self._fh = open(path, "a", encoding="utf-8")  # noqa: SIM115

    def append(self, record):
        """append one record and force it to disk"""
        self._fh.write(record + "\n")
        self._fh.flush()
        os.fsync(self._fh.fileno())

    def append_many(self, records):
        """append a batch of records with one fsync (COMMIT uses this)"""
        if not records:
            return
        for record in records:
            self._fh.write(record + "\n")
        self._fh.flush()
        os.fsync(self._fh.fileno())

    def replay(self):
        """go through the log and yield every non-empty record"""
        if not os.path.exists(self.path):
            return
        with open(self.path, encoding="utf-8") as fh:
            for line in fh:
                line = line.rstrip("\n")
                if line:
                    yield line

    def truncate(self):
        """wipe the log for FLUSHDB, the file itself stays around"""
        self._fh.close()
        with open(self.path, "w", encoding="utf-8") as fh:
            fh.flush()
            os.fsync(fh.fileno())
        self._fh = open(self.path, "a", encoding="utf-8")  # noqa: SIM115

    def close(self):
        if not self._fh.closed:
            self._fh.close()
