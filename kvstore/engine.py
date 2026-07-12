"""the storage engine - holds state, dispatches commands, replays the log."""

import time

from . import entry, resp
from .commands.admin import AdminCommands
from .commands.basic import BasicCommands
from .commands.counters import CounterCommands
from .commands.expiry import ExpiryCommands
from .commands.hashes import HashCommands
from .commands.lists import ListCommands
from .commands.ranges import RangeCommands
from .commands.transactions import TransactionCommands
from .index import SortedIndex
from .log import AppendLog
from .resp import KVError


class Engine(
    BasicCommands,
    ExpiryCommands,
    RangeCommands,
    TransactionCommands,
    HashCommands,
    ListCommands,
    CounterCommands,
    AdminCommands,
):
    """the persistent key-value store engine"""

    def __init__(self, path="data.db", clock=time.time):
        self._data = SortedIndex()  # key -> (kind, payload)
        self._expiry = SortedIndex()  # key -> absolute expiry timestamp
        self._clock = clock
        self._in_txn = False
        self._txn_buffer = []
        self._txn_snapshot = None
        self._log = AppendLog(path)  # this creates data.db on first run
        self._replay()

    # ------------------------------------------------------------------
    # dispatch
    # ------------------------------------------------------------------

    def execute(self, line):
        """run one command line, returns the reply as a list of output lines"""
        tokens = line.split()
        if not tokens:
            return []
        name = tokens[0].upper()
        if not name.isalpha():
            return [resp.err(f"unknown command '{tokens[0]}'")]
        handler = getattr(self, "_cmd_" + name.lower(), None)
        if handler is None:
            return [resp.err(f"unknown command '{tokens[0]}'")]
        try:
            return handler(line)
        except KVError as exc:
            return [resp.err(str(exc))]

    # ------------------------------------------------------------------
    # apply helpers - shared by the command handlers AND log replay
    # ------------------------------------------------------------------

    def _apply_set(self, key, value):
        self._data.set(key, (entry.STRING, value))
        self._expiry.delete(key)  # SET wipes any TTL the key had

    def _apply_del(self, key):
        existed = self._data.delete(key)
        self._expiry.delete(key)
        return existed

    def _apply_expireat(self, key, timestamp):
        if self._data.contains(key):
            self._expiry.set(key, timestamp)

    def _apply_hset(self, key, field, value):
        payload = self._hash_payload(key, create=True)
        created = not payload.contains(field)
        payload.set(field, value)
        return created

    def _apply_push(self, key, value, left):
        payload = self._list_payload(key)
        if payload is None:
            item = entry.new_list()
            self._data.set(key, item)
            payload = item[1]
        if left:
            payload.insert(0, value)
        else:
            payload.append(value)
        return len(payload)

    def _apply_pop(self, key, left):
        payload = self._list_payload(key)
        if not payload:
            return None  # missing or empty list, nothing to pop
        return payload.pop(0 if left else -1)

    def _apply_incr(self, key, delta):
        item = self._data.get(key)
        if item is None:
            base = 0
        else:
            kind, payload = item
            if kind != entry.STRING:
                raise KVError(f"key holds a {kind}, not a string")
            try:
                base = int(payload)
            except ValueError:
                raise KVError("value is not an integer") from None
        value = base + delta
        # set directly instead of _apply_set so we dont clear the TTL
        self._data.set(key, (entry.STRING, str(value)))
        return value

    # ------------------------------------------------------------------
    # expiration
    # ------------------------------------------------------------------

    def _purge_if_expired(self, key):
        """lazily delete an expired key. also log the purge as a DEL so
        the log stays an exact record of whats in memory"""
        timestamp = self._expiry.get(key)
        if timestamp is None or self._clock() < timestamp:
            return False
        self._apply_del(key)
        if not self._replaying:
            self._commit_record(f"DEL {key}")
        return True

    def _live_entry(self, key):
        """get the entry at key, or None if its missing or expired"""
        self._purge_if_expired(key)
        return self._data.get(key)

    # ------------------------------------------------------------------
    # persistence
    # ------------------------------------------------------------------

    def _commit_record(self, record):
        """write one log record to disk, or buffer it if were in a transaction"""
        if self._in_txn:
            self._txn_buffer.append(record)
        else:
            self._log.append(record)

    def _commit_records(self, records):
        if self._in_txn:
            self._txn_buffer.extend(records)
        else:
            self._log.append_many(records)

    _replaying = False

    def _replay(self):
        """rebuild the in-memory indexes by replaying the append-only log"""
        self._replaying = True
        try:
            for record in self._log.replay():
                self._replay_record(record)
        finally:
            self._replaying = False

    def _replay_record(self, record):
        tokens = record.split()
        op = tokens[0] if tokens else ""
        try:
            if op == "SET":
                _, key, value = record.split(maxsplit=2)
                self._apply_set(key, value)
            elif op == "DEL":
                self._apply_del(tokens[1])
            elif op == "EXPIREAT":
                self._apply_expireat(tokens[1], float(tokens[2]))
            elif op == "HSET":
                _, key, field, value = record.split(maxsplit=3)
                self._apply_hset(key, field, value)
            elif op in ("LPUSH", "RPUSH"):
                _, key, value = record.split(maxsplit=2)
                self._apply_push(key, value, left=(op == "LPUSH"))
            elif op in ("LPOP", "RPOP"):
                self._apply_pop(tokens[1], left=(op == "LPOP"))
            elif op == "INCR":
                self._apply_incr(tokens[1], 1)
            elif op == "DECR":
                self._apply_incr(tokens[1], -1)
            # anything else (like a half-written line from a crash) just gets skipped
        except (KVError, ValueError, IndexError):
            pass  # better to skip a corrupt record than fail the whole startup

    # ------------------------------------------------------------------
    # transaction snapshots
    # ------------------------------------------------------------------

    def _snapshot_state(self):
        return (
            self._data.clone(value_copy=entry.copy_entry),
            self._expiry.clone(),
        )

    def _restore_state(self, snapshot):
        self._data, self._expiry = snapshot

    def close(self):
        self._log.close()
