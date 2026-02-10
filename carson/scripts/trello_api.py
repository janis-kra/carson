#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Trello API CLI - A single-file Python CLI for interacting with the Trello REST API.
Provides read and write operations with rate limiting and confirmation-guarded writes.
"""

import argparse
import os
import sys
from urllib.parse import urlencode


class TrelloClient:
    """HTTP client for the Trello REST API with auth and URL building."""

    BASE_URL = "https://api.trello.com/1"

    def __init__(self):
        """Initialize the client and read credentials from environment variables."""
        self.api_key = os.environ.get("TRELLO_API_KEY")
        self.token = os.environ.get("TRELLO_TOKEN")

        if not self.api_key or not self.token:
            print("Error: Missing required environment variables", file=sys.stderr)
            print("Please set TRELLO_API_KEY and TRELLO_TOKEN", file=sys.stderr)
            sys.exit(2)

    def _build_url(self, path, params=None):
        """
        Build a full Trello API URL with authentication parameters.

        Args:
            path: API endpoint path (e.g., "/boards/123")
            params: Optional dict of additional query parameters

        Returns:
            Complete URL string with auth and query params
        """
        # Start with auth params
        query_params = {
            "key": self.api_key,
            "token": self.token
        }

        # Add any additional params
        if params:
            query_params.update(params)

        # Build the full URL
        url = f"{self.BASE_URL}{path}?{urlencode(query_params)}"
        return url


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
