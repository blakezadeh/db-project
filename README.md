# kv store

simple persistent key-value store for CSCE 4350 project 1. written in
python, no dependencies.

## run it

```sh
python3 main.py
```

type commands, get replies. everything gets saved to `data.db` so data
survives restarts.

```
SET name alice
OK
GET name
alice
```

## supported commands

SET, GET, DEL, EXISTS, MSET, MGET, EXPIRE, TTL, RANGE, BEGIN/COMMIT/ABORT,
HSET, HGET, HGETALL, LPUSH, RPUSH, LPOP, RPOP, LRANGE, INCR, DECR, FLUSHDB,
EXIT

## how it works

every write is appended to `data.db` and synced right away. on startup the
file gets replayed to rebuild the index (last write wins). the index is my
own sorted-array structure with binary search, no built-in dicts.

## tests

```sh
python3 -m unittest discover -s tests
```

ci runs ruff + the tests on every push.
