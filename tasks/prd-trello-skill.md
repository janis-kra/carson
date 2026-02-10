# PRD: Trello API Skill for Claude Code

## Introduction

Build a Claude Code skill that lets Claude read and write Trello data on behalf of the user. The skill auto-activates when Trello-related topics come up, wraps the Trello REST API in a single-file Python CLI (stdlib only), and handles rate limiting transparently. It lives in the `carson` repo and is installed via symlink to `~/.claude/skills/trello`.

## Goals

- Provide Claude with full read access to Trello boards, lists, cards, checklists, labels, and members
- Enable write operations: commenting, moving cards, creating cards, managing checklists, and labeling
- Respect Trello's rate limit (100 req/10s per token) with proactive throttling and reactive backoff
- Zero external dependencies — Python 3.8+ stdlib only
- Auto-activate when users mention Trello-related topics
- Require explicit `--confirm` flag on destructive/write operations so Claude must consciously opt in

## User Stories

### US-001: Project scaffolding
**Description:** As a developer, I want the project structure in place so that subsequent stories have files to work in.

**Acceptance Criteria:**
- [ ] `carson/scripts/` directory exists
- [ ] `carson/scripts/trello_api.py` created with shebang, encoding header, and empty `main()` entrypoint
- [ ] `carson/SKILL.md` created with frontmatter (name, description, allowed-tools) and placeholder body
- [ ] `python3 scripts/trello_api.py --help` runs without error (even if no subcommands yet)

---

### US-002: TrelloClient core — auth and URL building
**Description:** As a developer, I want a `TrelloClient` class that reads credentials from env vars and builds Trello API URLs so that all subcommands share one HTTP layer.

**Acceptance Criteria:**
- [ ] `TrelloClient.__init__` reads `TRELLO_API_KEY` and `TRELLO_TOKEN` from `os.environ`
- [ ] Missing env vars prints helpful message to stderr and exits with code 2
- [ ] `_build_url(path, params)` returns `https://api.trello.com/1{path}?key=...&token=...&{params}`
- [ ] Extra query params are URL-encoded correctly
- [ ] Python 3.8 compatible (no walrus operator, no match/case)

---

### US-003: TrelloClient core — throttling and retry
**Description:** As a developer, I want proactive throttling and exponential backoff so the skill stays under Trello's rate limit.

**Acceptance Criteria:**
- [ ] `_throttle()` sleeps random 0.5–2.0s before every request
- [ ] `_request(path, params, method, body)` supports GET, POST, PUT, DELETE via `urllib.request.Request`
- [ ] POST/PUT requests JSON-encode `body` and set `Content-Type: application/json`
- [ ] On HTTP 429: retries up to 5 times with backoff = min(2^attempt, 60) + jitter (0 to 50% of backoff)
- [ ] Distinct exit codes: 3=401 auth error, 4=404 not found, 5=429 retries exhausted
- [ ] Non-429 HTTP errors print status + response body to stderr and exit with code 1

---

### US-004: Read subcommands — boards and board details
**Description:** As a user, I want to list my boards and inspect a single board so Claude can answer questions about my Trello workspace.

**Acceptance Criteria:**
- [ ] `boards --fields` → GET /members/me/boards
- [ ] `board <board_id> --fields` → GET /boards/{id}
- [ ] `board-lists <board_id> --fields` → GET /boards/{id}/lists
- [ ] `board-cards <board_id> --fields` → GET /boards/{id}/cards
- [ ] `board-members <board_id> --fields` → GET /boards/{id}/members
- [ ] `board-labels <board_id> --fields` → GET /boards/{id}/labels
- [ ] `--fields` accepts comma-separated field names and passes them as `fields` query param
- [ ] All output is valid JSON to stdout

---

### US-005: Read subcommands — lists and cards
**Description:** As a user, I want to drill into lists and individual cards so Claude can give me detailed card info.

**Acceptance Criteria:**
- [ ] `list-cards <list_id> --fields` → GET /lists/{id}/cards
- [ ] `card <card_id> --fields` → GET /cards/{id}
- [ ] `card-checklists <card_id>` → GET /cards/{id}/checklists
- [ ] `card-actions <card_id> --limit` → GET /cards/{id}/actions (default limit 10)
- [ ] `card-attachments <card_id>` → GET /cards/{id}/attachments
- [ ] All output is valid JSON to stdout

---

### US-006: Search subcommand
**Description:** As a user, I want to search Trello by keyword so Claude can find cards/boards without knowing IDs.

**Acceptance Criteria:**
- [ ] `search <query> --board` → GET /search with `query` param
- [ ] `--board` optionally scopes search to a single board via `idBoards` param
- [ ] Returns JSON with `cards` and `boards` arrays

---

### US-007: Write subcommand — comment on card
**Description:** As a user, I want Claude to post comments on cards so it can leave status updates or notes.

**Acceptance Criteria:**
- [ ] `comment <card_id> <text> --confirm` → POST /cards/{id}/actions/comments with `text` body
- [ ] Without `--confirm` flag: prints warning to stderr and exits with code 6
- [ ] Returns the created comment JSON to stdout

---

### US-008: Write subcommand — move card
**Description:** As a user, I want Claude to move a card to a different list so it can update board status.

**Acceptance Criteria:**
- [ ] `move-card <card_id> <list_id> --confirm` → PUT /cards/{id} with `idList` in body
- [ ] Without `--confirm`: exits with code 6
- [ ] Returns updated card JSON to stdout

---

### US-009: Write subcommand — create card
**Description:** As a user, I want Claude to create new cards on a list so it can add tasks to my board.

**Acceptance Criteria:**
- [ ] `create-card <list_id> <name> --desc --confirm` → POST /lists/{id}/cards with `name` and optional `desc`
- [ ] Without `--confirm`: exits with code 6
- [ ] Returns created card JSON to stdout

---

### US-010: Write subcommands — labels
**Description:** As a user, I want Claude to add and remove labels on cards so it can categorize work.

**Acceptance Criteria:**
- [ ] `add-label <card_id> <label_id> --confirm` → POST /cards/{id}/idLabels with `value`
- [ ] `remove-label <card_id> <label_id> --confirm` → DELETE /cards/{id}/idLabels/{idLabel}
- [ ] Without `--confirm`: exits with code 6
- [ ] Returns response JSON to stdout

---

### US-011: Write subcommands — checklist management
**Description:** As a user, I want Claude to add/remove checklists and their items so it can manage task breakdowns.

**Acceptance Criteria:**
- [ ] `add-checklist <card_id> <name> --confirm` → POST /cards/{id}/checklists with `name`
- [ ] `remove-checklist <checklist_id> --confirm` → DELETE /checklists/{id}
- [ ] `add-checkitem <checklist_id> <name> --confirm` → POST /checklists/{id}/checkItems with `name`
- [ ] `remove-checkitem <checklist_id> <item_id> --confirm` → DELETE /checklists/{id}/checkItems/{idCheckItem}
- [ ] Without `--confirm`: exits with code 6

---

### US-012: Write subcommands — check/uncheck items
**Description:** As a user, I want Claude to check and uncheck checklist items so it can track progress.

**Acceptance Criteria:**
- [ ] `check-item <card_id> <item_id> --confirm` → PUT /cards/{id}/checkItem/{idCheckItem} with `state=complete`
- [ ] `uncheck-item <card_id> <item_id> --confirm` → PUT /cards/{id}/checkItem/{idCheckItem} with `state=incomplete`
- [ ] Without `--confirm`: exits with code 6

---

### US-013: Transparency signature on generated content
**Description:** As a Trello user, I want all comments and card descriptions created by the skill to include a signature so it's clear they were generated by an AI tool.

**Acceptance Criteria:**
- [ ] The `comment` subcommand appends `\n\n---\n🤖 Generated with Carson Trello API Skill via Claude Code` to the comment text before posting
- [ ] The `create-card` subcommand appends the same signature to the card description (or uses it as the description if `--desc` is not provided)
- [ ] The signature is a module-level constant (e.g. `SIGNATURE`) so it's easy to update in one place
- [ ] Unit tests verify the signature is appended to outgoing comment and description payloads

---

### US-014: SKILL.md — full skill definition
**Description:** As a Claude Code user, I want the SKILL.md to contain complete usage docs so Claude knows how to use every subcommand and follows proper workflows.

**Acceptance Criteria:**
- [ ] Frontmatter: `name: trello`, description with trigger phrases, `allowed-tools: Read, Bash`
- [ ] Body sections: overview, prerequisites, usage syntax, read commands table, write commands table, workflow patterns, error codes, output tips
- [ ] Workflow patterns cover: read drill-down, move card flow, checklist management, commenting, labeling, card creation
- [ ] Documents the `--confirm` requirement for all write operations
- [ ] Instructs Claude to always confirm with the user before passing `--confirm`

---

### US-015: Unit tests
**Description:** As a developer, I want unit tests covering the TrelloClient internals so I can refactor with confidence.

**Acceptance Criteria:**
- [ ] Test file: `tests/test_trello_api.py`
- [ ] Tests URL building with various paths and params
- [ ] Tests `--fields` parsing for comma-separated values
- [ ] Tests argparse subcommand routing (correct function called for each subcommand)
- [ ] Tests exit code 2 when env vars are missing
- [ ] Tests exit code 6 when `--confirm` is missing on write subcommands
- [ ] Tests exponential backoff timing logic (mocked sleep)
- [ ] Tests JSON body encoding for POST/PUT requests
- [ ] All tests pass with `python3 -m pytest tests/`
- [ ] No live API calls — all HTTP mocked via `unittest.mock`

---

### US-016: Integration tests
**Description:** As a developer, I want an integration test script that validates the skill against a real Trello board so I can verify end-to-end correctness.

**Acceptance Criteria:**
- [ ] Test file: `tests/test_integration.py`
- [ ] Requires `TRELLO_API_KEY`, `TRELLO_TOKEN`, and `TRELLO_TEST_BOARD_ID` env vars
- [ ] Tests: list boards, get board lists, create card, comment on card, add checklist, add checkitem, check item, uncheck item, add label, move card, search, cleanup (remove created card)
- [ ] Skips gracefully if env vars are not set (not a failure)
- [ ] Runs with `python3 -m pytest tests/test_integration.py -v`

---

### US-017: Installation and symlink
**Description:** As a user, I want to install the skill with a single command so Claude Code discovers it automatically.

**Acceptance Criteria:**
- [ ] Running `ln -s /Users/janiskrasemann/dev/workspace/enpit/carson ~/.claude/skills/trello` makes the skill available
- [ ] New Claude Code session recognizes the `trello` skill
- [ ] Asking "what boards do I have on Trello" triggers the skill

---

## Functional Requirements

- FR-1: Single Python file (`scripts/trello_api.py`), stdlib only, Python 3.8+ compatible
- FR-2: Credentials read from `TRELLO_API_KEY` and `TRELLO_TOKEN` environment variables
- FR-3: Proactive rate limiting: random 0.5–2.0s sleep before every API request
- FR-4: Reactive rate limiting: exponential backoff with jitter on HTTP 429 (up to 5 retries)
- FR-5: All write subcommands require `--confirm` flag; without it, exit code 6 with warning
- FR-6: 12 read subcommands (boards, board, board-lists, board-cards, board-members, board-labels, list-cards, card, card-checklists, card-actions, card-attachments, search)
- FR-7: 11 write subcommands (comment, move-card, create-card, add-label, remove-label, add-checklist, remove-checklist, add-checkitem, remove-checkitem, check-item, uncheck-item)
- FR-8: All output is JSON to stdout; all errors go to stderr
- FR-9: Distinct exit codes: 0=success, 1=general HTTP error, 2=missing env vars, 3=401 auth, 4=404 not found, 5=429 exhausted, 6=missing --confirm
- FR-10: SKILL.md instructs Claude to confirm with the user before passing `--confirm` to any write operation
- FR-11: `--fields` flag on read commands for sparse field retrieval
- FR-12: All comments and card descriptions created by the skill include a transparency signature: `🤖 Generated with Carson Trello API Skill via Claude Code`

## Non-Goals

- No card creation beyond basic name + description (no due dates, custom fields, or attachments)
- No board or list creation/deletion
- No member assignment or permission management
- No webhook or real-time event handling
- No caching layer — every invocation hits the API fresh
- No interactive/TUI mode — strictly CLI with JSON output
- No pip dependencies — stdlib only

## Technical Considerations

- `urllib.request.Request` with `method` kwarg for HTTP verb control (available since Python 3.4)
- JSON body sent as `data=json.dumps(body).encode()` with `Content-Type: application/json` header
- argparse subparsers for routing; each subcommand maps to a handler function
- `--fields` splits on comma and passes as `fields` query parameter to Trello API
- `--confirm` is a `store_true` flag added to every write subcommand's parser
- Tests use `unittest.mock.patch` to mock `urllib.request.urlopen` — no pytest plugins needed

## Success Metrics

- All 23 subcommands work correctly against the Trello API
- Unit tests pass with 100% coverage of argument parsing, URL building, and error paths
- Integration tests pass against a live test board
- Skill auto-activates in a fresh Claude Code session when Trello is mentioned
- Write operations are never executed without user confirmation (enforced by `--confirm` + SKILL.md guidance)

## Open Questions

- Should `create-card` support setting labels and list position at creation time, or keep it minimal (name + desc)?
- Should the integration test create and tear down its own test board, or require a pre-existing one?
