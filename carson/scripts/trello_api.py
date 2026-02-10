#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Trello API CLI - A single-file Python CLI for interacting with the Trello REST API.
Provides read and write operations with rate limiting and confirmation-guarded writes.
"""

import argparse
import json
import os
import random
import sys
import time
import urllib.request
from urllib.error import HTTPError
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

    def _throttle(self):
        """Sleep for a random duration to proactively stay under rate limits."""
        sleep_time = random.uniform(0.5, 2.0)
        time.sleep(sleep_time)

    def _request(self, path, params=None, method="GET", body=None):
        """
        Make an HTTP request to the Trello API with retry logic.

        Args:
            path: API endpoint path
            params: Optional query parameters dict
            method: HTTP method (GET, POST, PUT, DELETE)
            body: Optional request body dict (will be JSON-encoded for POST/PUT)

        Returns:
            Parsed JSON response

        Exits with specific codes on errors:
            3: 401 authentication error
            4: 404 not found
            5: 429 rate limit retries exhausted
            1: other HTTP errors
        """
        # Proactive throttling
        self._throttle()

        url = self._build_url(path, params)

        # Prepare request
        req = urllib.request.Request(url, method=method)

        # Add JSON body for POST/PUT
        if body is not None and method in ("POST", "PUT"):
            req.add_header("Content-Type", "application/json")
            req.data = json.dumps(body).encode("utf-8")

        # Retry logic for 429 errors
        max_retries = 5
        for attempt in range(max_retries):
            try:
                with urllib.request.urlopen(req) as response:
                    return json.loads(response.read().decode("utf-8"))
            except HTTPError as e:
                if e.code == 401:
                    print(f"Error: Authentication failed (401)", file=sys.stderr)
                    print(f"Response: {e.read().decode('utf-8')}", file=sys.stderr)
                    sys.exit(3)
                elif e.code == 404:
                    print(f"Error: Resource not found (404)", file=sys.stderr)
                    print(f"Response: {e.read().decode('utf-8')}", file=sys.stderr)
                    sys.exit(4)
                elif e.code == 429:
                    if attempt < max_retries - 1:
                        # Exponential backoff with jitter
                        backoff = min(2 ** attempt, 60)
                        jitter = random.uniform(0, backoff * 0.5)
                        sleep_time = backoff + jitter
                        print(f"Rate limited (429), retrying in {sleep_time:.1f}s (attempt {attempt + 1}/{max_retries})", file=sys.stderr)
                        time.sleep(sleep_time)
                    else:
                        print(f"Error: Rate limit retries exhausted after {max_retries} attempts", file=sys.stderr)
                        sys.exit(5)
                else:
                    # Other HTTP errors
                    print(f"Error: HTTP {e.code}", file=sys.stderr)
                    print(f"Response: {e.read().decode('utf-8')}", file=sys.stderr)
                    sys.exit(1)
            except Exception as e:
                print(f"Error: {str(e)}", file=sys.stderr)
                sys.exit(1)

        # Should never reach here
        sys.exit(5)


# Command handlers
def cmd_boards(client, args):
    """List all boards for the authenticated user."""
    params = {}
    if args.fields:
        params['fields'] = args.fields
    result = client._request('/members/me/boards', params)
    print(json.dumps(result, indent=2))


def cmd_board(client, args):
    """Get details for a specific board."""
    params = {}
    if args.fields:
        params['fields'] = args.fields
    result = client._request(f'/boards/{args.board_id}', params)
    print(json.dumps(result, indent=2))


def cmd_board_lists(client, args):
    """Get all lists on a board."""
    params = {}
    if args.fields:
        params['fields'] = args.fields
    result = client._request(f'/boards/{args.board_id}/lists', params)
    print(json.dumps(result, indent=2))


def cmd_board_cards(client, args):
    """Get all cards on a board."""
    params = {}
    if args.fields:
        params['fields'] = args.fields
    result = client._request(f'/boards/{args.board_id}/cards', params)
    print(json.dumps(result, indent=2))


def cmd_board_members(client, args):
    """Get all members of a board."""
    params = {}
    if args.fields:
        params['fields'] = args.fields
    result = client._request(f'/boards/{args.board_id}/members', params)
    print(json.dumps(result, indent=2))


def cmd_board_labels(client, args):
    """Get all labels on a board."""
    params = {}
    if args.fields:
        params['fields'] = args.fields
    result = client._request(f'/boards/{args.board_id}/labels', params)
    print(json.dumps(result, indent=2))


def cmd_list_cards(client, args):
    """Get all cards on a list."""
    params = {}
    if args.fields:
        params['fields'] = args.fields
    result = client._request(f'/lists/{args.list_id}/cards', params)
    print(json.dumps(result, indent=2))


def cmd_card(client, args):
    """Get details for a specific card."""
    params = {}
    if args.fields:
        params['fields'] = args.fields
    result = client._request(f'/cards/{args.card_id}', params)
    print(json.dumps(result, indent=2))


def cmd_card_checklists(client, args):
    """Get all checklists on a card."""
    result = client._request(f'/cards/{args.card_id}/checklists')
    print(json.dumps(result, indent=2))


def cmd_card_actions(client, args):
    """Get actions (activity history) for a card."""
    params = {}
    if args.limit:
        params['limit'] = str(args.limit)
    result = client._request(f'/cards/{args.card_id}/actions', params)
    print(json.dumps(result, indent=2))


def cmd_card_attachments(client, args):
    """Get all attachments on a card."""
    result = client._request(f'/cards/{args.card_id}/attachments')
    print(json.dumps(result, indent=2))


def cmd_search(client, args):
    """Search for cards and boards by keyword."""
    params = {'query': args.query}
    if args.board:
        params['idBoards'] = args.board
    result = client._request('/search', params)
    print(json.dumps(result, indent=2))


def main():
    """Main entrypoint for the Trello API CLI."""
    parser = argparse.ArgumentParser(
        description="Trello API CLI - Read and write Trello data",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # boards subcommand
    parser_boards = subparsers.add_parser('boards', help='List all boards')
    parser_boards.add_argument('--fields', help='Comma-separated list of fields to return')

    # board subcommand
    parser_board = subparsers.add_parser('board', help='Get board details')
    parser_board.add_argument('board_id', help='Board ID')
    parser_board.add_argument('--fields', help='Comma-separated list of fields to return')

    # board-lists subcommand
    parser_board_lists = subparsers.add_parser('board-lists', help='Get lists on a board')
    parser_board_lists.add_argument('board_id', help='Board ID')
    parser_board_lists.add_argument('--fields', help='Comma-separated list of fields to return')

    # board-cards subcommand
    parser_board_cards = subparsers.add_parser('board-cards', help='Get cards on a board')
    parser_board_cards.add_argument('board_id', help='Board ID')
    parser_board_cards.add_argument('--fields', help='Comma-separated list of fields to return')

    # board-members subcommand
    parser_board_members = subparsers.add_parser('board-members', help='Get board members')
    parser_board_members.add_argument('board_id', help='Board ID')
    parser_board_members.add_argument('--fields', help='Comma-separated list of fields to return')

    # board-labels subcommand
    parser_board_labels = subparsers.add_parser('board-labels', help='Get board labels')
    parser_board_labels.add_argument('board_id', help='Board ID')
    parser_board_labels.add_argument('--fields', help='Comma-separated list of fields to return')

    # list-cards subcommand
    parser_list_cards = subparsers.add_parser('list-cards', help='Get cards on a list')
    parser_list_cards.add_argument('list_id', help='List ID')
    parser_list_cards.add_argument('--fields', help='Comma-separated list of fields to return')

    # card subcommand
    parser_card = subparsers.add_parser('card', help='Get card details')
    parser_card.add_argument('card_id', help='Card ID')
    parser_card.add_argument('--fields', help='Comma-separated list of fields to return')

    # card-checklists subcommand
    parser_card_checklists = subparsers.add_parser('card-checklists', help='Get checklists on a card')
    parser_card_checklists.add_argument('card_id', help='Card ID')

    # card-actions subcommand
    parser_card_actions = subparsers.add_parser('card-actions', help='Get card activity history')
    parser_card_actions.add_argument('card_id', help='Card ID')
    parser_card_actions.add_argument('--limit', type=int, default=10, help='Number of actions to return (default: 10)')

    # card-attachments subcommand
    parser_card_attachments = subparsers.add_parser('card-attachments', help='Get card attachments')
    parser_card_attachments.add_argument('card_id', help='Card ID')

    # search subcommand
    parser_search = subparsers.add_parser('search', help='Search for cards and boards')
    parser_search.add_argument('query', help='Search query')
    parser_search.add_argument('--board', help='Optional board ID to scope search')

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return 0

    # Initialize client
    client = TrelloClient()

    # Route to command handlers
    if args.command == 'boards':
        cmd_boards(client, args)
    elif args.command == 'board':
        cmd_board(client, args)
    elif args.command == 'board-lists':
        cmd_board_lists(client, args)
    elif args.command == 'board-cards':
        cmd_board_cards(client, args)
    elif args.command == 'board-members':
        cmd_board_members(client, args)
    elif args.command == 'board-labels':
        cmd_board_labels(client, args)
    elif args.command == 'list-cards':
        cmd_list_cards(client, args)
    elif args.command == 'card':
        cmd_card(client, args)
    elif args.command == 'card-checklists':
        cmd_card_checklists(client, args)
    elif args.command == 'card-actions':
        cmd_card_actions(client, args)
    elif args.command == 'card-attachments':
        cmd_card_attachments(client, args)
    elif args.command == 'search':
        cmd_search(client, args)
    else:
        parser.print_help()
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
