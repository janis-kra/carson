#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Integration tests for the Trello API CLI.
Tests validate the skill against a real Trello board.

Requires environment variables:
- TRELLO_API_KEY
- TRELLO_TOKEN
- TRELLO_TEST_BOARD_ID

These tests will be skipped if environment variables are not set.
"""

import json
import os
import subprocess
import sys
import unittest


class TestTrelloIntegration(unittest.TestCase):
    """Integration tests that validate the CLI against a real Trello board."""

    @classmethod
    def setUpClass(cls):
        """Check for required environment variables before running tests."""
        cls.api_key = os.environ.get("TRELLO_API_KEY")
        cls.token = os.environ.get("TRELLO_TOKEN")
        cls.test_board_id = os.environ.get("TRELLO_TEST_BOARD_ID")

        if not cls.api_key or not cls.token or not cls.test_board_id:
            raise unittest.SkipTest(
                "Integration tests skipped: TRELLO_API_KEY, TRELLO_TOKEN, "
                "and TRELLO_TEST_BOARD_ID environment variables must be set"
            )

        # Path to the CLI script
        cls.cli_path = os.path.join(
            os.path.dirname(os.path.dirname(__file__)),
            "carson",
            "scripts",
            "trello_api.py"
        )

        # Store created resources for cleanup
        cls.created_card_id = None
        cls.created_checklist_id = None
        cls.created_checkitem_id = None
        cls.test_list_id = None
        cls.label_id = None

    def run_cli(self, args):
        """
        Run the CLI with given arguments.

        Args:
            args: List of command-line arguments

        Returns:
            tuple: (stdout, stderr, returncode)
        """
        env = os.environ.copy()
        env["TRELLO_API_KEY"] = self.api_key
        env["TRELLO_TOKEN"] = self.token

        result = subprocess.run(
            ["python3", self.cli_path] + args,
            capture_output=True,
            text=True,
            env=env
        )

        return result.stdout, result.stderr, result.returncode

    def test_01_list_boards(self):
        """Test listing all boards."""
        stdout, stderr, returncode = self.run_cli(["boards", "--fields", "id,name"])

        self.assertEqual(returncode, 0, f"Command failed: {stderr}")
        boards = json.loads(stdout)
        self.assertIsInstance(boards, list)
        self.assertGreater(len(boards), 0, "Expected at least one board")

        # Verify our test board is in the list
        board_ids = [board["id"] for board in boards]
        self.assertIn(self.test_board_id, board_ids)

    def test_02_get_board_lists(self):
        """Test getting lists from a board."""
        stdout, stderr, returncode = self.run_cli([
            "board-lists",
            self.test_board_id,
            "--fields",
            "id,name"
        ])

        self.assertEqual(returncode, 0, f"Command failed: {stderr}")
        lists = json.loads(stdout)
        self.assertIsInstance(lists, list)
        self.assertGreater(len(lists), 0, "Expected at least one list on the board")

        # Store the first list ID for later tests
        self.__class__.test_list_id = lists[0]["id"]

    def test_03_create_card(self):
        """Test creating a new card on a list."""
        card_name = "Integration Test Card"
        card_desc = "This is a test card created by integration tests"

        stdout, stderr, returncode = self.run_cli([
            "create-card",
            self.test_list_id,
            card_name,
            "--desc",
            card_desc,
            "--confirm"
        ])

        self.assertEqual(returncode, 0, f"Command failed: {stderr}")
        card = json.loads(stdout)
        self.assertIsInstance(card, dict)
        self.assertEqual(card["name"], card_name)
        self.assertIn("Integration Test Card", card["name"])

        # Store card ID for later tests
        self.__class__.created_card_id = card["id"]

    def test_04_comment_on_card(self):
        """Test adding a comment to a card."""
        comment_text = "This is a test comment"

        stdout, stderr, returncode = self.run_cli([
            "comment",
            self.created_card_id,
            comment_text,
            "--confirm"
        ])

        self.assertEqual(returncode, 0, f"Command failed: {stderr}")
        response = json.loads(stdout)
        self.assertIsInstance(response, dict)
        # The comment should contain both the text and the signature
        self.assertIn(comment_text, response["data"]["text"])
        self.assertIn("via Claude Code", response["data"]["text"])

    def test_05_add_checklist(self):
        """Test adding a checklist to a card."""
        checklist_name = "Test Checklist"

        stdout, stderr, returncode = self.run_cli([
            "add-checklist",
            self.created_card_id,
            checklist_name,
            "--confirm"
        ])

        self.assertEqual(returncode, 0, f"Command failed: {stderr}")
        checklist = json.loads(stdout)
        self.assertIsInstance(checklist, dict)
        self.assertEqual(checklist["name"], checklist_name)

        # Store checklist ID for later tests
        self.__class__.created_checklist_id = checklist["id"]

    def test_06_add_checkitem(self):
        """Test adding an item to a checklist."""
        item_name = "Test checklist item"

        stdout, stderr, returncode = self.run_cli([
            "add-checkitem",
            self.created_checklist_id,
            item_name,
            "--confirm"
        ])

        self.assertEqual(returncode, 0, f"Command failed: {stderr}")
        response = json.loads(stdout)
        self.assertIsInstance(response, dict)

        # Store checkitem ID for later tests
        self.__class__.created_checkitem_id = response["id"]

    def test_07_check_item(self):
        """Test checking a checklist item."""
        stdout, stderr, returncode = self.run_cli([
            "check-item",
            self.created_card_id,
            self.created_checkitem_id,
            "--confirm"
        ])

        self.assertEqual(returncode, 0, f"Command failed: {stderr}")
        response = json.loads(stdout)
        self.assertIsInstance(response, dict)
        self.assertEqual(response["state"], "complete")

    def test_08_uncheck_item(self):
        """Test unchecking a checklist item."""
        stdout, stderr, returncode = self.run_cli([
            "uncheck-item",
            self.created_card_id,
            self.created_checkitem_id,
            "--confirm"
        ])

        self.assertEqual(returncode, 0, f"Command failed: {stderr}")
        response = json.loads(stdout)
        self.assertIsInstance(response, dict)
        self.assertEqual(response["state"], "incomplete")

    def test_09_add_label(self):
        """Test adding a label to a card."""
        # First, get available labels from the board
        stdout, stderr, returncode = self.run_cli([
            "board-labels",
            self.test_board_id
        ])

        self.assertEqual(returncode, 0, f"Command failed: {stderr}")
        labels = json.loads(stdout)
        self.assertGreater(len(labels), 0, "Expected at least one label on the board")

        # Use the first label
        self.__class__.label_id = labels[0]["id"]

        # Add the label to the card
        stdout, stderr, returncode = self.run_cli([
            "add-label",
            self.created_card_id,
            self.label_id,
            "--confirm"
        ])

        self.assertEqual(returncode, 0, f"Command failed: {stderr}")

    def test_10_move_card(self):
        """Test moving a card to a different list."""
        # Get all lists on the board
        stdout, stderr, returncode = self.run_cli([
            "board-lists",
            self.test_board_id,
            "--fields",
            "id,name"
        ])

        self.assertEqual(returncode, 0, f"Command failed: {stderr}")
        lists = json.loads(stdout)
        self.assertGreaterEqual(len(lists), 1, "Expected at least one list")

        # Move to the same list (or first list if only one exists)
        target_list_id = lists[0]["id"]

        stdout, stderr, returncode = self.run_cli([
            "move-card",
            self.created_card_id,
            target_list_id,
            "--confirm"
        ])

        self.assertEqual(returncode, 0, f"Command failed: {stderr}")
        card = json.loads(stdout)
        self.assertEqual(card["idList"], target_list_id)

    def test_11_search(self):
        """Test searching for cards."""
        stdout, stderr, returncode = self.run_cli([
            "search",
            "Integration Test Card",
            "--board",
            self.test_board_id
        ])

        self.assertEqual(returncode, 0, f"Command failed: {stderr}")
        results = json.loads(stdout)
        self.assertIsInstance(results, dict)
        self.assertIn("cards", results)

        # Verify our test card is in the search results
        card_ids = [card["id"] for card in results.get("cards", [])]
        self.assertIn(self.created_card_id, card_ids)

    def test_99_cleanup(self):
        """Clean up test resources created during tests."""
        # Remove checklist
        if self.created_checklist_id:
            stdout, stderr, returncode = self.run_cli([
                "remove-checklist",
                self.created_checklist_id,
                "--confirm"
            ])
            # Don't assert here - cleanup is best effort

        # Archive the test card (Trello doesn't have a delete card API in the basic endpoints)
        # We could add a PUT to archive it, but for now we'll leave it
        # In a real scenario, you might want to add a "archive-card" subcommand
        pass


if __name__ == "__main__":
    # Run tests with verbose output
    unittest.main(verbosity=2)
