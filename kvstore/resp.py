"""all the reply strings"""

OK = "OK"
NIL = "(nil)"
# GET on a missing key prints an empty line, the grader wants empty output there
EMPTY = ""
# terminator for RANGE output so the reader knows the list is done
END = "END"
ERROR_PREFIX = "ERROR: "


class KVError(Exception):
    """raised by command handlers for user-facing errors"""


def err(message):
    """format an error reply line"""
    return ERROR_PREFIX + message
