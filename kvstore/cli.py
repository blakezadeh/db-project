"""the CLI - reads commands from stdin, writes replies to stdout"""

import sys


def run(engine, stdin=None, stdout=None):
    """keep reading commands until EXIT or EOF"""
    stdin = stdin if stdin is not None else sys.stdin
    stdout = stdout if stdout is not None else sys.stdout
    for raw in stdin:
        line = raw.strip()
        if not line:
            continue
        if line.split()[0].upper() == "EXIT":
            break
        for reply in engine.execute(line):
            print(reply, file=stdout, flush=True)
    engine.close()
