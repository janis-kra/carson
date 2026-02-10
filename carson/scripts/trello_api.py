#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Trello API CLI - A single-file Python CLI for interacting with the Trello REST API.
Provides read and write operations with rate limiting and confirmation-guarded writes.
"""

import argparse
import sys


def main():
    """Main entrypoint for the Trello API CLI."""
    parser = argparse.ArgumentParser(
        description="Trello API CLI - Read and write Trello data",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )

    # Subcommands will be added in subsequent user stories
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return 0

    return 0


if __name__ == "__main__":
    sys.exit(main())
