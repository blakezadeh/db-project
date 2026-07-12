"""entry kinds and helpers.

every value in the main index is a (kind, payload) tuple:
  STRING -> payload is a str
  HASH   -> payload is another SortedIndex (field -> value)
  LIST   -> payload is a normal python list of str (arrays are allowed)
"""

from .index import SortedIndex

STRING = "string"
HASH = "hash"
LIST = "list"


def copy_entry(entry):
    """deep-copy an entry tuple, needed for transaction snapshots"""
    kind, payload = entry
    if kind == HASH:
        return (kind, payload.clone())
    if kind == LIST:
        return (kind, list(payload))
    return (kind, payload)


def new_hash():
    return (HASH, SortedIndex())


def new_list():
    return (LIST, [])
