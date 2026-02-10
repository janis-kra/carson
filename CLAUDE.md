# Carson - Project Instructions

## Overview

Carson is a Claude Code skill wrapping the Trello REST API as a single-file Python CLI. Zero external dependencies, Python 3.8+ only stdlib.

## Key Files

- `carson/scripts/trello_api.py` — main CLI implementation
- `carson/SKILL.md` — skill definition for Claude Code (frontmatter requires: name, description, allowed-tools)
- `tests/test_trello_api.py` — unit tests (34 tests, all mocked, no live API calls)
- `tests/test_integration.py` — integration tests (requires live Trello credentials)
- `tasks/prd.json` — user story tracking (17 stories, all passing)

## Development Rules

- Never read or modify `.env` — it contains secrets
- No external dependencies — stdlib only (`urllib`, `json`, `argparse`, etc.)
- All write commands must require the `--confirm` flag (exit code 6 if missing)
- All CLI output goes to stdout as JSON (`json.dumps(result, indent=2)`); errors go to stderr
- Maintain Python 3.8 compatibility (no walrus operators, no match/case)
- Append SIGNATURE constant to all AI-generated content (comments, card descriptions)

## Code Patterns

- **Command handlers:** `def cmd_NAME(client, args):` — receives TrelloClient and parsed args
- **Subcommands:** `argparse` subparsers, routed via if/elif chain in `main()`
- **TrelloClient:** single instance created in `main()`, handles auth, URL building, throttling, retry
- **HTTP verbs:** `urllib.request.Request` with `method` parameter (GET/POST/PUT/DELETE)
- **URL building:** `urllib.parse.urlencode` for query params, base URL `https://api.trello.com/1`
- **Rate limiting:** `random.uniform(0.5, 2.0)` proactive sleep + exponential backoff (`min(2^attempt, 60) + jitter`) for 429s
- **JSON body encoding:** `json.dumps(body).encode("utf-8")` with Content-Type header
- **Exit codes:** 0=success, 1=general HTTP error, 2=missing env vars, 3=401 auth, 4=404, 5=429 exhausted, 6=missing --confirm

## Testing

```bash
# Unit tests
python3 -m unittest tests.test_trello_api -v

# Integration tests (requires TRELLO_API_KEY, TRELLO_TOKEN, TRELLO_TEST_BOARD_ID)
python3 -m unittest tests.test_integration -v

# Syntax check (when mypy/pyright not available)
python3 -m py_compile carson/scripts/trello_api.py
```

### Testing Gotchas

- Mock env vars with `@patch.dict(os.environ, {...})` — set them before calling `main()`
- Mock `urlopen` context managers need both `__enter__` and `__exit__` methods
- `HTTPError.read().decode()` must be called before exit to capture error messages
- Integration tests use `subprocess.run` with `capture_output=True` for stdout/stderr/returncode validation
- Integration test ordering matters — use numbered names (`test_01_`, `test_02_`) for execution order
- Integration cleanup is best-effort in `test_99_cleanup` — don't assert on cleanup failures
- Tests skip gracefully if env vars are not set

## Skill Installation

- Claude Code discovers skills from `~/.claude/skills/`
- Symlink: `~/.claude/skills/trello` -> project root
- Skill directory must contain `SKILL.md` with frontmatter and `scripts/` directory

## Commit Style

Follow conventional commits: `feat:`, `fix:`, `chore:`, `test:`, `docs:`.
