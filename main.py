#!/usr/bin/env python3
"""entry point - runs the kv store against data.db in the current dir"""

from kvstore.supervisor import run_supervised


def main():
    run_supervised("data.db")


if __name__ == "__main__":
    main()
