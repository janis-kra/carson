#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Unit tests for Trello API CLI.
Tests the TrelloClient internals, argparse routing, and error handling.
All HTTP requests are mocked - no live API calls.
"""

import argparse
import json
import os
import sys
import unittest
from io import StringIO
from unittest.mock import MagicMock, Mock, patch, call
from urllib.error import HTTPError

# Import the module under test
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'carson', 'scripts'))
import trello_api


class TestTrelloClientInit(unittest.TestCase):
    """Tests for TrelloClient initialization and environment variable handling."""

    @patch.dict(os.environ, {'TRELLO_API_KEY': 'test_key', 'TRELLO_TOKEN': 'test_token'})
    def test_init_with_env_vars(self):
        """Test successful initialization with environment variables."""
        client = trello_api.TrelloClient()
        self.assertEqual(client.api_key, 'test_key')
        self.assertEqual(client.token, 'test_token')

    @patch.dict(os.environ, {}, clear=True)
    def test_init_missing_env_vars_exits_code_2(self):
        """Test that missing environment variables exits with code 2."""
        with self.assertRaises(SystemExit) as cm:
            trello_api.TrelloClient()
        self.assertEqual(cm.exception.code, 2)

    @patch.dict(os.environ, {'TRELLO_API_KEY': 'test_key'}, clear=True)
    def test_init_missing_token_exits_code_2(self):
        """Test that missing TRELLO_TOKEN exits with code 2."""
        with self.assertRaises(SystemExit) as cm:
            trello_api.TrelloClient()
        self.assertEqual(cm.exception.code, 2)

    @patch.dict(os.environ, {'TRELLO_TOKEN': 'test_token'}, clear=True)
    def test_init_missing_api_key_exits_code_2(self):
        """Test that missing TRELLO_API_KEY exits with code 2."""
        with self.assertRaises(SystemExit) as cm:
            trello_api.TrelloClient()
        self.assertEqual(cm.exception.code, 2)


class TestTrelloClientURLBuilding(unittest.TestCase):
    """Tests for URL building with various paths and parameters."""

    @patch.dict(os.environ, {'TRELLO_API_KEY': 'test_key', 'TRELLO_TOKEN': 'test_token'})
    def setUp(self):
        """Create a client for URL building tests."""
        self.client = trello_api.TrelloClient()

    def test_build_url_simple_path(self):
        """Test URL building with a simple path and no params."""
        url = self.client._build_url('/boards/123')
        self.assertIn('https://api.trello.com/1/boards/123', url)
        self.assertIn('key=test_key', url)
        self.assertIn('token=test_token', url)

    def test_build_url_with_params(self):
        """Test URL building with additional query parameters."""
        url = self.client._build_url('/boards/123', {'fields': 'id,name', 'limit': '10'})
        self.assertIn('https://api.trello.com/1/boards/123', url)
        self.assertIn('key=test_key', url)
        self.assertIn('token=test_token', url)
        self.assertIn('fields=id%2Cname', url)  # URL-encoded comma
        self.assertIn('limit=10', url)

    def test_build_url_encodes_special_chars(self):
        """Test that special characters in params are URL-encoded."""
        url = self.client._build_url('/search', {'query': 'test card & more'})
        self.assertIn('query=test+card+%26+more', url)

    def test_build_url_with_empty_params(self):
        """Test URL building with empty params dict."""
        url = self.client._build_url('/boards/123', {})
        self.assertIn('https://api.trello.com/1/boards/123', url)
        self.assertIn('key=test_key', url)
        self.assertIn('token=test_token', url)


class TestFieldsParsing(unittest.TestCase):
    """Tests for --fields argument parsing."""

    @patch.dict(os.environ, {'TRELLO_API_KEY': 'test_key', 'TRELLO_TOKEN': 'test_token'})
    @patch('trello_api.TrelloClient._request')
    def test_fields_comma_separated(self, mock_request):
        """Test that --fields accepts comma-separated values and passes them correctly."""
        mock_request.return_value = []
        client = trello_api.TrelloClient()

        # Create a mock args object
        args = argparse.Namespace(fields='id,name,desc', board_id='123')

        trello_api.cmd_board(client, args)

        # Verify _request was called with correct params
        mock_request.assert_called_once()
        call_args = mock_request.call_args
        self.assertEqual(call_args[0][0], '/boards/123')
        self.assertEqual(call_args[0][1], {'fields': 'id,name,desc'})

    @patch.dict(os.environ, {'TRELLO_API_KEY': 'test_key', 'TRELLO_TOKEN': 'test_token'})
    @patch('trello_api.TrelloClient._request')
    def test_fields_none(self, mock_request):
        """Test that --fields can be omitted."""
        mock_request.return_value = []
        client = trello_api.TrelloClient()

        args = argparse.Namespace(fields=None, board_id='123')

        trello_api.cmd_board(client, args)

        # Verify _request was called with empty params
        mock_request.assert_called_once()
        call_args = mock_request.call_args
        self.assertEqual(call_args[0][1], {})


class TestArgparseRouting(unittest.TestCase):
    """Tests that argparse routes to correct command handlers."""

    @patch.dict(os.environ, {'TRELLO_API_KEY': 'test_key', 'TRELLO_TOKEN': 'test_token'})
    @patch('trello_api.cmd_boards')
    @patch('trello_api.TrelloClient._request')
    def test_boards_command_routing(self, mock_request, mock_cmd):
        """Test that 'boards' command routes to cmd_boards."""
        mock_request.return_value = []
        with patch('sys.argv', ['trello_api.py', 'boards']):
            trello_api.main()
        mock_cmd.assert_called_once()

    @patch.dict(os.environ, {'TRELLO_API_KEY': 'test_key', 'TRELLO_TOKEN': 'test_token'})
    @patch('trello_api.cmd_board')
    @patch('trello_api.TrelloClient._request')
    def test_board_command_routing(self, mock_request, mock_cmd):
        """Test that 'board' command routes to cmd_board."""
        mock_request.return_value = {}
        with patch('sys.argv', ['trello_api.py', 'board', '123']):
            trello_api.main()
        mock_cmd.assert_called_once()

    @patch.dict(os.environ, {'TRELLO_API_KEY': 'test_key', 'TRELLO_TOKEN': 'test_token'})
    @patch('trello_api.cmd_search')
    @patch('trello_api.TrelloClient._request')
    def test_search_command_routing(self, mock_request, mock_cmd):
        """Test that 'search' command routes to cmd_search."""
        mock_request.return_value = {}
        with patch('sys.argv', ['trello_api.py', 'search', 'test']):
            trello_api.main()
        mock_cmd.assert_called_once()

    @patch.dict(os.environ, {'TRELLO_API_KEY': 'test_key', 'TRELLO_TOKEN': 'test_token'})
    @patch('trello_api.cmd_comment')
    @patch('trello_api.TrelloClient._request')
    def test_comment_command_routing(self, mock_request, mock_cmd):
        """Test that 'comment' command routes to cmd_comment."""
        mock_request.return_value = {}
        with patch('sys.argv', ['trello_api.py', 'comment', 'card123', 'test comment', '--confirm']):
            trello_api.main()
        mock_cmd.assert_called_once()

    @patch.dict(os.environ, {'TRELLO_API_KEY': 'test_key', 'TRELLO_TOKEN': 'test_token'})
    @patch('trello_api.cmd_move_card')
    @patch('trello_api.TrelloClient._request')
    def test_move_card_command_routing(self, mock_request, mock_cmd):
        """Test that 'move-card' command routes to cmd_move_card."""
        mock_request.return_value = {}
        with patch('sys.argv', ['trello_api.py', 'move-card', 'card123', 'list456', '--confirm']):
            trello_api.main()
        mock_cmd.assert_called_once()

    @patch.dict(os.environ, {'TRELLO_API_KEY': 'test_key', 'TRELLO_TOKEN': 'test_token'})
    @patch('trello_api.cmd_create_card')
    @patch('trello_api.TrelloClient._request')
    def test_create_card_command_routing(self, mock_request, mock_cmd):
        """Test that 'create-card' command routes to cmd_create_card."""
        mock_request.return_value = {}
        with patch('sys.argv', ['trello_api.py', 'create-card', 'list123', 'New Card', '--confirm']):
            trello_api.main()
        mock_cmd.assert_called_once()


class TestConfirmFlag(unittest.TestCase):
    """Tests for --confirm requirement on write operations."""

    @patch.dict(os.environ, {'TRELLO_API_KEY': 'test_key', 'TRELLO_TOKEN': 'test_token'})
    def setUp(self):
        """Set up for confirm flag tests."""
        self.client = trello_api.TrelloClient()

    def test_comment_without_confirm_exits_code_6(self):
        """Test that comment without --confirm exits with code 6."""
        args = argparse.Namespace(card_id='123', text='test', confirm=False)
        with self.assertRaises(SystemExit) as cm:
            trello_api.cmd_comment(self.client, args)
        self.assertEqual(cm.exception.code, 6)

    def test_move_card_without_confirm_exits_code_6(self):
        """Test that move-card without --confirm exits with code 6."""
        args = argparse.Namespace(card_id='123', list_id='456', confirm=False)
        with self.assertRaises(SystemExit) as cm:
            trello_api.cmd_move_card(self.client, args)
        self.assertEqual(cm.exception.code, 6)

    def test_create_card_without_confirm_exits_code_6(self):
        """Test that create-card without --confirm exits with code 6."""
        args = argparse.Namespace(list_id='123', name='Test', desc=None, confirm=False)
        with self.assertRaises(SystemExit) as cm:
            trello_api.cmd_create_card(self.client, args)
        self.assertEqual(cm.exception.code, 6)

    def test_add_label_without_confirm_exits_code_6(self):
        """Test that add-label without --confirm exits with code 6."""
        args = argparse.Namespace(card_id='123', label_id='456', confirm=False)
        with self.assertRaises(SystemExit) as cm:
            trello_api.cmd_add_label(self.client, args)
        self.assertEqual(cm.exception.code, 6)

    def test_remove_label_without_confirm_exits_code_6(self):
        """Test that remove-label without --confirm exits with code 6."""
        args = argparse.Namespace(card_id='123', label_id='456', confirm=False)
        with self.assertRaises(SystemExit) as cm:
            trello_api.cmd_remove_label(self.client, args)
        self.assertEqual(cm.exception.code, 6)

    def test_add_member_without_confirm_exits_code_6(self):
        """Test that add-member without --confirm exits with code 6."""
        args = argparse.Namespace(card_id='123', member_id='456', confirm=False)
        with self.assertRaises(SystemExit) as cm:
            trello_api.cmd_add_member(self.client, args)
        self.assertEqual(cm.exception.code, 6)

    def test_remove_member_without_confirm_exits_code_6(self):
        """Test that remove-member without --confirm exits with code 6."""
        args = argparse.Namespace(card_id='123', member_id='456', confirm=False)
        with self.assertRaises(SystemExit) as cm:
            trello_api.cmd_remove_member(self.client, args)
        self.assertEqual(cm.exception.code, 6)

    def test_add_checklist_without_confirm_exits_code_6(self):
        """Test that add-checklist without --confirm exits with code 6."""
        args = argparse.Namespace(card_id='123', name='Checklist', confirm=False)
        with self.assertRaises(SystemExit) as cm:
            trello_api.cmd_add_checklist(self.client, args)
        self.assertEqual(cm.exception.code, 6)

    def test_check_item_without_confirm_exits_code_6(self):
        """Test that check-item without --confirm exits with code 6."""
        args = argparse.Namespace(card_id='123', item_id='456', confirm=False)
        with self.assertRaises(SystemExit) as cm:
            trello_api.cmd_check_item(self.client, args)
        self.assertEqual(cm.exception.code, 6)

    def test_uncheck_item_without_confirm_exits_code_6(self):
        """Test that uncheck-item without --confirm exits with code 6."""
        args = argparse.Namespace(card_id='123', item_id='456', confirm=False)
        with self.assertRaises(SystemExit) as cm:
            trello_api.cmd_uncheck_item(self.client, args)
        self.assertEqual(cm.exception.code, 6)


class TestExponentialBackoff(unittest.TestCase):
    """Tests for exponential backoff timing logic on 429 errors."""

    @patch.dict(os.environ, {'TRELLO_API_KEY': 'test_key', 'TRELLO_TOKEN': 'test_token'})
    def setUp(self):
        """Set up for backoff tests."""
        self.client = trello_api.TrelloClient()

    @patch('time.sleep')
    @patch('trello_api.TrelloClient._throttle')
    @patch('urllib.request.urlopen')
    def test_backoff_on_429(self, mock_urlopen, mock_throttle, mock_sleep):
        """Test exponential backoff on 429 errors."""
        # Mock HTTP 429 error
        mock_response = Mock()
        mock_response.read.return_value = b'Rate limited'
        http_error = HTTPError('url', 429, 'Too Many Requests', {}, mock_response)

        # Create mock for successful response
        mock_success_response = Mock()
        mock_success_response.read.return_value = b'{"success": true}'
        mock_success_context = Mock()
        mock_success_context.__enter__ = Mock(return_value=mock_success_response)
        mock_success_context.__exit__ = Mock(return_value=False)

        # First 4 attempts raise 429, 5th succeeds
        mock_urlopen.side_effect = [
            http_error,
            http_error,
            http_error,
            http_error,
            mock_success_context,
        ]

        result = self.client._request('/test')

        # Verify sleep was called 4 times (for 4 retries)
        self.assertEqual(mock_sleep.call_count, 4)

        # Verify backoff timing increases (at least first value < second value)
        sleep_times = [call[0][0] for call in mock_sleep.call_args_list]
        self.assertGreater(sleep_times[1], sleep_times[0])
        self.assertEqual(result, {"success": True})

    @patch('time.sleep')
    @patch('trello_api.TrelloClient._throttle')
    @patch('urllib.request.urlopen')
    def test_backoff_exhausted_exits_code_5(self, mock_urlopen, mock_throttle, mock_sleep):
        """Test that exhausting retries on 429 exits with code 5."""
        # Mock HTTP 429 error
        mock_response = Mock()
        mock_response.read.return_value = b'Rate limited'
        http_error = HTTPError('url', 429, 'Too Many Requests', {}, mock_response)

        # All attempts raise 429
        mock_urlopen.side_effect = http_error

        with self.assertRaises(SystemExit) as cm:
            self.client._request('/test')
        self.assertEqual(cm.exception.code, 5)

    @patch('time.sleep')
    @patch('trello_api.TrelloClient._throttle')
    @patch('urllib.request.urlopen')
    def test_backoff_max_60_seconds(self, mock_urlopen, mock_throttle, mock_sleep):
        """Test that backoff is capped at 60 seconds."""
        # Mock HTTP 429 error
        mock_response = Mock()
        mock_response.read.return_value = b'Rate limited'
        http_error = HTTPError('url', 429, 'Too Many Requests', {}, mock_response)

        # All attempts raise 429
        mock_urlopen.side_effect = http_error

        with self.assertRaises(SystemExit):
            self.client._request('/test')

        # Check that all sleep times are <= 60 + jitter (max 90)
        sleep_times = [call[0][0] for call in mock_sleep.call_args_list]
        for sleep_time in sleep_times:
            self.assertLessEqual(sleep_time, 90)


class TestHTTPErrorCodes(unittest.TestCase):
    """Tests for specific HTTP error code handling."""

    @patch.dict(os.environ, {'TRELLO_API_KEY': 'test_key', 'TRELLO_TOKEN': 'test_token'})
    def setUp(self):
        """Set up for HTTP error tests."""
        self.client = trello_api.TrelloClient()

    @patch('trello_api.TrelloClient._throttle')
    @patch('urllib.request.urlopen')
    def test_401_exits_code_3(self, mock_urlopen, mock_throttle):
        """Test that 401 authentication error exits with code 3."""
        mock_response = Mock()
        mock_response.read.return_value = b'Unauthorized'
        http_error = HTTPError('url', 401, 'Unauthorized', {}, mock_response)
        mock_urlopen.side_effect = http_error

        with self.assertRaises(SystemExit) as cm:
            self.client._request('/test')
        self.assertEqual(cm.exception.code, 3)

    @patch('trello_api.TrelloClient._throttle')
    @patch('urllib.request.urlopen')
    def test_404_exits_code_4(self, mock_urlopen, mock_throttle):
        """Test that 404 not found error exits with code 4."""
        mock_response = Mock()
        mock_response.read.return_value = b'Not found'
        http_error = HTTPError('url', 404, 'Not Found', {}, mock_response)
        mock_urlopen.side_effect = http_error

        with self.assertRaises(SystemExit) as cm:
            self.client._request('/test')
        self.assertEqual(cm.exception.code, 4)

    @patch('trello_api.TrelloClient._throttle')
    @patch('urllib.request.urlopen')
    def test_other_http_error_exits_code_1(self, mock_urlopen, mock_throttle):
        """Test that other HTTP errors exit with code 1."""
        mock_response = Mock()
        mock_response.read.return_value = b'Bad request'
        http_error = HTTPError('url', 400, 'Bad Request', {}, mock_response)
        mock_urlopen.side_effect = http_error

        with self.assertRaises(SystemExit) as cm:
            self.client._request('/test')
        self.assertEqual(cm.exception.code, 1)


class TestJSONBodyEncoding(unittest.TestCase):
    """Tests for JSON body encoding on POST/PUT requests."""

    @patch.dict(os.environ, {'TRELLO_API_KEY': 'test_key', 'TRELLO_TOKEN': 'test_token'})
    def setUp(self):
        """Set up for JSON encoding tests."""
        self.client = trello_api.TrelloClient()

    @patch('trello_api.TrelloClient._throttle')
    @patch('urllib.request.urlopen')
    def test_post_json_encoding(self, mock_urlopen, mock_throttle):
        """Test that POST requests JSON-encode body and set Content-Type."""
        mock_response = Mock()
        mock_response.read.return_value = b'{"success": true}'
        mock_urlopen.return_value.__enter__ = Mock(return_value=mock_response)
        mock_urlopen.return_value.__exit__ = Mock(return_value=False)

        body = {'name': 'Test Card', 'desc': 'Description'}
        self.client._request('/cards', method='POST', body=body)

        # Verify Request was created with correct data
        request_arg = mock_urlopen.call_args[0][0]
        self.assertEqual(request_arg.data, json.dumps(body).encode('utf-8'))
        self.assertEqual(request_arg.get_header('Content-type'), 'application/json')

    @patch('trello_api.TrelloClient._throttle')
    @patch('urllib.request.urlopen')
    def test_put_json_encoding(self, mock_urlopen, mock_throttle):
        """Test that PUT requests JSON-encode body and set Content-Type."""
        mock_response = Mock()
        mock_response.read.return_value = b'{"success": true}'
        mock_urlopen.return_value.__enter__ = Mock(return_value=mock_response)
        mock_urlopen.return_value.__exit__ = Mock(return_value=False)

        body = {'idList': 'list123'}
        self.client._request('/cards/123', method='PUT', body=body)

        # Verify Request was created with correct data
        request_arg = mock_urlopen.call_args[0][0]
        self.assertEqual(request_arg.data, json.dumps(body).encode('utf-8'))
        self.assertEqual(request_arg.get_header('Content-type'), 'application/json')

    @patch('trello_api.TrelloClient._throttle')
    @patch('urllib.request.urlopen')
    def test_get_no_body(self, mock_urlopen, mock_throttle):
        """Test that GET requests don't add body."""
        mock_response = Mock()
        mock_response.read.return_value = b'{"success": true}'
        mock_urlopen.return_value.__enter__ = Mock(return_value=mock_response)
        mock_urlopen.return_value.__exit__ = Mock(return_value=False)

        self.client._request('/boards/123', method='GET')

        # Verify Request was created without data
        request_arg = mock_urlopen.call_args[0][0]
        self.assertIsNone(request_arg.data)

    @patch('trello_api.TrelloClient._throttle')
    @patch('urllib.request.urlopen')
    def test_delete_no_body(self, mock_urlopen, mock_throttle):
        """Test that DELETE requests don't add body."""
        mock_response = Mock()
        mock_response.read.return_value = b'{"success": true}'
        mock_urlopen.return_value.__enter__ = Mock(return_value=mock_response)
        mock_urlopen.return_value.__exit__ = Mock(return_value=False)

        self.client._request('/cards/123', method='DELETE')

        # Verify Request was created without data
        request_arg = mock_urlopen.call_args[0][0]
        self.assertIsNone(request_arg.data)


if __name__ == '__main__':
    unittest.main()
