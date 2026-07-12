"""all the reply strings"""

OK = "OK"
NIL = "(nil)"
ERROR_PREFIX = "ERROR: "


class KVError(Exception):
    """raised by command handlers for user-facing errors"""


def err(message):
    """format an error reply line"""
    return ERROR_PREFIX + message
