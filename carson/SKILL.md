---
name: trello
description: Interact with Trello boards, lists, cards, checklists, and labels. Use this skill when the user mentions Trello, asks about their boards, cards, or wants to manage their Trello workspace. This skill provides read and write operations with rate limiting and confirmation-guarded writes.
allowed-tools: Read, Bash
---

# Trello API Skill

## Overview

This skill provides Claude Code with the ability to read and write Trello data on behalf of the user. It wraps the Trello REST API in a single-file Python CLI tool that handles rate limiting transparently.

## Prerequisites

Before using this skill, ensure the following environment variables are set:
- `TRELLO_API_KEY` - Your Trello API key
- `TRELLO_TOKEN` - Your Trello API token

## Usage

The skill is invoked via the `trello_api.py` script located in the `carson/scripts/` directory.

### Read Commands

(To be documented in subsequent user stories)

### Write Commands

(To be documented in subsequent user stories)

All write commands require the `--confirm` flag to execute. Without this flag, the command will exit with an error.

**IMPORTANT**: Claude should always confirm with the user before passing `--confirm` to any write operation.

## Workflow Patterns

(To be documented in subsequent user stories)

## Error Codes

- 0: Success
- 1: General HTTP error
- 2: Missing environment variables
- 3: 401 authentication error
- 4: 404 not found
- 5: 429 rate limit retries exhausted
- 6: Missing --confirm flag on write operation

## Output Tips

All commands output JSON to stdout. Errors are printed to stderr.
