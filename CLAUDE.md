# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Slack Emoji Sync is a Python CLI tool for syncing custom emojis between Slack workspaces. It downloads emojis to local storage, then uploads them to destination workspaces. The tool supports both synchronous (safe, sequential) and asynchronous (fast, concurrent) operations with configurable concurrency levels.

## Development Commands

### Setup
```bash
# Install dependencies (Poetry)
poetry install

# Install dependencies (pip)
pip install -r requirements.txt
```

### Running the Application
```bash
# Entry point
python main.py [command]

# Or via Poetry
poetry run emoji-sync [command]

# Download emojis (sequential, safe)
python main.py download -sw workspace -st xoxp-token

# Download with concurrency (faster)
python main.py -c 10 download -sw workspace -st xoxp-token

# Upload emojis
python main.py upload -dw workspace -dt xoxp-token

# Full sync
python main.py sync -sw src -st xoxp-src -dw dest -dt xoxp-dest
```

### Testing
```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=emoji_bulk_migrator

# Run specific test file
pytest emoji_bulk_migrator_tests/test_sync.py -v

# Run single test
pytest emoji_bulk_migrator_tests/test_sync.py::test_compute_emojis_to_download -v
```

### Code Quality
```bash
# Run tests with verbose output
pytest -v --tb=short

# Generate coverage report
pytest --cov=emoji_bulk_migrator --cov-report=html
```

## Architecture

### Design Pattern: Functional Core, Imperative Shell

The codebase follows a functional programming approach where business logic is separated from I/O operations:

- **Functional Core** (`sync.py`): Pure functions handle business logic (computing diffs, sanitizing filenames)
- **Imperative Shell**: Protocol-based handlers perform I/O operations (API calls, file operations)

### Core Components

#### 1. Data Models (`models.py`)
- `Emoji`: Frozen dataclass representing a Slack emoji (name, url, extension)
- `SlackConfig`: Configuration for workspace connections (workspace, token, cookie)
- `SyncResult`: Result object tracking processed/skipped/failed counts and errors
- `ApiProtocol`: Enum for API modes (WEB_API vs HTTP)

#### 2. Protocols (`protocols.py`)
Defines contracts for dependency injection:
- `SlackApiHandler`: Interface for Slack operations (list_emojis, download_emoji, upload_emoji)
- `StorageHandler`: Interface for local storage (list_files, read_file, write_file, file_exists)

#### 3. Handler Implementations

**Sync Handlers:**
- `SlackWebApiHandler` (`slack_web_api.py`): Uses official Slack SDK, requires admin privileges
- `SlackHttpHandler` (`slack_http.py`): HTTP-based approach for non-admin users with session tokens

**Async Handler:**
- `AsyncSlackHandler` (`async_slack.py`): Concurrent operations with aiohttp
  - Uses semaphore-based throttling (configurable via `max_concurrent`)
  - Implements exponential backoff retry logic
  - Handles 429 rate limit responses with automatic retry
  - Provides `download_many()` and `upload_many()` for batch operations

**Storage:**
- `LocalStorageHandler` (`local_storage.py`): File system storage in `./emojis` directory

#### 4. Sync Logic (`sync.py`)
Pure functions for core business logic:
- `compute_emojis_to_download()`: Determines which remote emojis are missing locally
- `compute_emojis_to_upload()`: Determines which local files are missing on remote
- `sanitise_filename()`: Replaces invalid filename characters (`:`, `|`, `;`) with underscores
- `download_emojis()`: Orchestrates download using handlers
- `upload_emojis()`: Orchestrates upload using handlers
- `sync_emojis()`: Full two-way sync operation

#### 5. Async Operations (`async_sync.py`)
- `async_download_emojis()`: Concurrent download using AsyncSlackHandler
- `async_upload_emojis()`: Concurrent upload using AsyncSlackHandler

#### 6. CLI (`cli.py`)
Click-based command-line interface:
- Commands: `download`, `upload`, `sync`, `list`, `count`
- Global flags: `-c/--concurrency`, `--api-mode`, `--storage-path`, `-v/--verbose`
- Automatically switches between sync/async handlers based on concurrency setting

## Key Architectural Decisions

### Protocol-Based Design
Handlers implement protocols rather than inherit from base classes. This enables:
- Easy testing with mock objects
- Swapping implementations without changing core logic
- Clear contracts between components

### Immutability
Data models use `@dataclass(frozen=True)` to prevent accidental mutations and reduce bugs.

### Concurrency Control
- Concurrency level (`-c`) determines sync vs async execution:
  - `-c 1`: Sequential execution using sync handlers (safest for rate limits)
  - `-c 5+`: Concurrent execution using AsyncSlackHandler with semaphore throttling
- Async handler includes retry logic and rate limit handling

### Incremental Sync
The tool computes differences between local and remote before downloading/uploading:
- Only processes missing emojis (never re-downloads or re-uploads existing)
- Emoji aliases are skipped (not downloaded)
- Filename sanitization ensures consistency across platforms

## Testing Notes

- Test suite: 106 tests covering models, sync logic, handlers, async operations, and CLI
- Tests use `pytest` with `pytest-asyncio` for async test support
- Fixtures in `conftest.py` provide mock data for testing
- Coverage excludes `__init__.py` files and `if __name__ == "__main__"` blocks

## Important Behaviors

### Filename Sanitization
Special characters in emoji names (`:`, `|`, `;`) are replaced with underscores to ensure cross-platform compatibility.

### Rate Limiting
- Slack APIs have rate limits
- Use `-c 1` for sequential, safe processing
- Higher concurrency (5-10) is faster but may hit rate limits
- AsyncSlackHandler includes automatic retry with exponential backoff

### Authentication Modes
- **Web API mode** (`--api-mode web_api`): Official SDK, requires admin privileges, uses `xoxp-` tokens
- **HTTP mode** (`--api-mode http`): Session-based approach for non-admins, requires browser session token and cookie

### Environment Variables
The tool reads configuration from environment variables:
- `SOURCE_SLACK_WORKSPACE`, `SOURCE_SLACK_TOKEN`, `SOURCE_SLACK_COOKIE`
- `DEST_SLACK_WORKSPACE`, `DEST_SLACK_TOKEN`, `DEST_SLACK_COOKIE`
- `EMOJI_STORAGE_PATH`, `SLACK_API_MODE`, `EMOJI_SYNC_CONCURRENCY`
