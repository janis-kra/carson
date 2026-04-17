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

## Usage Syntax

```bash
python3 ~/.claude/skills/trello/scripts/trello_api.py <command> [arguments] [options]
```

All commands output JSON to stdout. Use `jq` or parse the JSON output to extract specific fields.

### Read Commands

| Command | Description | Example |
|---------|-------------|---------|
| `boards --fields <fields>` | List all boards for authenticated user | `boards --fields id,name` |
| `board <board_id> --fields <fields>` | Get details for a specific board | `board abc123 --fields name,lists` |
| `board-lists <board_id> --fields <fields>` | Get all lists on a board | `board-lists abc123` |
| `board-cards <board_id> --fields <fields>` | Get all cards on a board | `board-cards abc123 --fields name,id` |
| `board-members <board_id> --fields <fields>` | Get all members of a board | `board-members abc123` |
| `board-labels <board_id> --fields <fields>` | Get all labels on a board | `board-labels abc123` |
| `list-cards <list_id> --fields <fields>` | Get all cards on a list | `list-cards xyz789` |
| `card <card_id> --fields <fields>` | Get details for a specific card | `card def456 --fields name,desc,labels` |
| `card-checklists <card_id>` | Get all checklists on a card | `card-checklists def456` |
| `card-actions <card_id> --limit <n>` | Get activity history (default limit: 10) | `card-actions def456 --limit 20` |
| `card-attachments <card_id>` | Get all attachments on a card | `card-attachments def456` |
| `search <query> --board <board_id>` | Search for cards/boards by keyword | `search "bug fix" --board abc123` |

The `--fields` parameter accepts comma-separated field names (e.g., `id,name,desc,labels`).

### Write Commands

**CRITICAL**: All write commands require the `--confirm` flag. Claude must ALWAYS ask the user for confirmation before passing `--confirm` to any write operation.

| Command | Description | Example |
|---------|-------------|---------|
| `comment <card_id> <text> --confirm` | Post a comment on a card | `comment def456 "Updated status" --confirm` |
| `move-card <card_id> <list_id> --confirm` | Move a card to a different list | `move-card def456 xyz789 --confirm` |
| `create-card <list_id> <name> --desc <desc> --confirm` | Create a new card on a list | `create-card xyz789 "New Task" --desc "Details" --confirm` |
| `add-label <card_id> <label_id> --confirm` | Add a label to a card | `add-label def456 lbl123 --confirm` |
| `remove-label <card_id> <label_id> --confirm` | Remove a label from a card | `remove-label def456 lbl123 --confirm` |
| `add-member <card_id> <member_id> --confirm` | Add a member to a card | `add-member def456 mem789 --confirm` |
| `remove-member <card_id> <member_id> --confirm` | Remove a member from a card | `remove-member def456 mem789 --confirm` |
| `add-checklist <card_id> <name> --confirm` | Add a checklist to a card | `add-checklist def456 "Tasks" --confirm` |
| `remove-checklist <checklist_id> --confirm` | Remove a checklist | `remove-checklist chk123 --confirm` |
| `add-checkitem <checklist_id> <name> --confirm` | Add an item to a checklist | `add-checkitem chk123 "Subtask" --confirm` |
| `remove-checkitem <checklist_id> <item_id> --confirm` | Remove an item from a checklist | `remove-checkitem chk123 itm456 --confirm` |
| `check-item <card_id> <item_id> --confirm` | Mark a checklist item as complete | `check-item def456 itm456 --confirm` |
| `uncheck-item <card_id> <item_id> --confirm` | Mark a checklist item as incomplete | `uncheck-item def456 itm456 --confirm` |

All write operations append a transparency signature: `🤖 Generated with Carson Trello API Skill via Claude Code`

## Workflow Patterns

### Read Drill-Down Pattern
1. Start with `boards` to list all boards
2. Use `board-lists <board_id>` to get lists on a board
3. Use `list-cards <list_id>` to get cards on a specific list
4. Use `card <card_id>` to get full details on a specific card

### Move Card Flow
1. Identify source card: `card <card_id>`
2. Find target list: `board-lists <board_id>`
3. Confirm with user before moving
4. Execute: `move-card <card_id> <list_id> --confirm`

### Checklist Management
1. Get existing checklists: `card-checklists <card_id>`
2. Add checklist: `add-checklist <card_id> "Checklist Name" --confirm`
3. Add items: `add-checkitem <checklist_id> "Item name" --confirm`
4. Mark items complete: `check-item <card_id> <item_id> --confirm`

### Commenting
1. Identify the card: `card <card_id>`
2. Confirm with user what comment to post
3. Post comment: `comment <card_id> "Comment text" --confirm`

### Labeling
1. Get available labels: `board-labels <board_id>`
2. Confirm with user which label to add
3. Add label: `add-label <card_id> <label_id> --confirm`

### Member Assignment
1. Get board members: `board-members <board_id>`
2. Confirm with user which member to assign
3. Assign: `add-member <card_id> <member_id> --confirm`

### Card Creation
1. Identify target list: `board-lists <board_id>`
2. Confirm card details with user
3. Create card: `create-card <list_id> "Card Name" --desc "Description" --confirm`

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
