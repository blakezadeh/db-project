#!/usr/bin/env python3
"""entry point - runs the kv store against data.db in the current dir"""

from kvstore.cli import run
from kvstore.engine import Engine


def main():
    run(Engine("data.db"))


if __name__ == "__main__":
    main()
