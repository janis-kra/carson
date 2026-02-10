# Carson

A Claude Code skill for interacting with Trello. Carson is a single-file Python CLI that wraps the Trello REST API with zero external dependencies, providing read and write operations with automatic rate limiting and confirmation-guarded writes.

## Prerequisites

- Python 3.8+
- A Trello account with an [API key and token](https://trello.com/power-ups/admin)
- [Claude Code](https://claude.ai/claude-code) CLI installed

## Installation

1. Clone the repository:

```bash
git clone <repository-url> carson
cd carson
```

2. Set your Trello credentials as environment variables (e.g. in your shell profile):

```bash
export TRELLO_API_KEY="your_api_key"
export TRELLO_TOKEN="your_token"
```

3. Symlink the skill into your Claude Code skills directory:

```bash
mkdir -p ~/.claude/skills
ln -s "$(pwd)/carson" ~/.claude/skills/trello
```

4. Verify the installation:

```bash
python3 carson/scripts/trello_api.py boards
```

This should return a JSON array of your Trello boards.

## Usage

### Standalone CLI

```bash
python3 carson/scripts/trello_api.py <command> [arguments] [options]
```

### As a Claude Code Skill

Once installed, ask Claude Code to interact with your Trello boards:

> "Show me my Trello boards"
> "Create a card on my project board"
> "Move that card to the Done list"

## Commands

### Read

| Command | Description |
|---|---|
| `boards` | List all boards |
| `board <id>` | Get board details |
| `board-lists <id>` | Get lists on a board |
| `board-cards <id>` | Get cards on a board |
| `board-members <id>` | Get board members |
| `board-labels <id>` | Get board labels |
| `list-cards <id>` | Get cards on a list |
| `card <id>` | Get card details |
| `card-checklists <id>` | Get checklists on a card |
| `card-actions <id> [--limit N]` | Get card activity |
| `card-attachments <id>` | Get card attachments |
| `search <query> [--board <id>]` | Search cards and boards |

### Write

All write commands require the `--confirm` flag to execute.

| Command | Description |
|---|---|
| `create-card <list_id> <name> [--desc TEXT] --confirm` | Create a card |
| `move-card <card_id> <list_id> --confirm` | Move a card to a list |
| `comment <card_id> <text> --confirm` | Add a comment |
| `add-label <card_id> <label_id> --confirm` | Add a label |
| `remove-label <card_id> <label_id> --confirm` | Remove a label |
| `add-checklist <card_id> <name> --confirm` | Add a checklist |
| `remove-checklist <checklist_id> --confirm` | Remove a checklist |
| `add-checkitem <checklist_id> <name> --confirm` | Add a checklist item |
| `remove-checkitem <checklist_id> <item_id> --confirm` | Remove a checklist item |
| `check-item <card_id> <item_id> --confirm` | Mark item complete |
| `uncheck-item <card_id> <item_id> --confirm` | Mark item incomplete |

## Running Tests

### Unit tests

```bash
python3 -m unittest tests.test_trello_api -v
```

### Integration tests

Integration tests run against the live Trello API and require an additional environment variable:

```bash
export TRELLO_TEST_BOARD_ID="your_test_board_id"
python3 -m unittest tests.test_integration -v
```

Tests will skip gracefully if the environment variables are not set.

## Project Structure

```
carson/
├── carson/
│   ├── SKILL.md              # Skill definition for Claude Code
│   └── scripts/
│       └── trello_api.py     # CLI implementation
├── tests/
│   ├── test_trello_api.py    # Unit tests
│   └── test_integration.py   # Integration tests
└── tasks/
    ├── prd-trello-skill.md   # Product requirements
    └── prd.json              # User story tracking
```
