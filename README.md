# Kratos — AI File Organization Backend

Kratos is a local-first AI file organization backend that indexes local folders, tracks files by content hash (handling new files, moves, and content updates), summarizes PDFs, and suggests target directories using LLMs.

## Architecture

This repository contains the **backend service** built with:

- **FastAPI** — REST API for file uploads, local folder synchronization, folder management, and user management
- **SQLite + SQLAlchemy** — Local metadata persistence (`app_database.db`) with unique path constraints per user/folder
- **DSPy** — LLM-powered PDF summarization and directory classification (`app/ai/magic.py`), lazily initialized on first AI call so the service and test suite run cleanly without an API key configured

## API Endpoints

### Files (`/files`)

| Method | Path | Description |
| --- | --- | --- |
| `POST` | `/files/upload` | Upload a file (`file`, `user_id`, `folder_id`), store it in `uploaded_files/`, and summarize PDFs |
| `GET` | `/files` | List files for a user (`?user_id=1`) with AI-suggested target directory |
| `GET` | `/files/check-hash/{file_hash}` | Check whether a file with a given MD5 hash already exists for a user (`?user_id=1`) |
| `POST` | `/files/sync` | Sync a single local file inside a registered folder (creates, moves, or updates content) |
| `POST` | `/files/bulk-sync` | Bulk sync multiple local files inside registered folders |

### Folders (`/folders`)

| Method | Path | Description |
| --- | --- | --- |
| `POST` | `/folders` | Register a local folder (`folder_name`, `folder_path`, `user_id`) |
| `GET` | `/folders` | List registered folders for a user (`?user_id=1`) with file counts |
| `POST` | `/folders/{folder_id}/link_files` | Link a list of file IDs to a folder |
| `DELETE` | `/folders/{folder_id}` | Delete an empty folder by ID |

### Users (`/users`)

| Method | Path | Description |
| --- | --- | --- |
| `POST` | `/users` | Create a new user (`username`) |

## Setup

### Prerequisites

- Python 3.11 or 3.12
- [`uv`](https://docs.astral.sh/uv/) package manager

### Installation & Running

1. Copy `.env.example` to `.env` and fill in your model and API key:

   ```bash
   cp .env.example .env
   ```

   Environment variables:
   - `DSPY_MODEL` — Model name passed to DSPy (default: `gpt-3.5-turbo`)
   - `OPENAI_API_KEY` — API key for LLM summarization and organization
   - `ALLOWED_ORIGINS` *(optional)* — Comma-separated CORS origins (default: `http://localhost:3000,http://localhost:5173`)

2. Install dependencies:

   ```bash
   uv sync
   ```

3. Start the API server:

   ```bash
   uv run uvicorn app.main:app --reload
   ```

   Interactive OpenAPI docs are available at `http://127.0.0.1:8000/docs`.

## Testing

All AI calls are automatically mocked in `tests/conftest.py`, so tests run offline without making external API requests:

```bash
uv run pytest tests/ -v
```

## Security Note

Kratos is designed as a **local-only, single-user** desktop backend:

- **No authentication or multi-tenant isolation:** Endpoints accept `user_id` directly and are intended to bind to `localhost` only. Do not expose this service directly to the public internet without adding authentication and authorization.
- **Registered-folder containment:** `/files/sync` and `/files/bulk-sync` resolve symlinks and reject any file path outside the user's registered `Folder.folder_path` directories (`403 Forbidden`).
- **Filename sanitization:** `/files/upload` strips directory components and rejects invalid/dot filenames.
- **CORS:** Restricted by default to `http://localhost:3000` and `http://localhost:5173` with credentials disabled (configurable via `ALLOWED_ORIGINS`).
- **Hashing:** Uses MD5 for fast local change/move detection, not for cryptographic integrity.

## License

MIT — see [LICENSE](LICENSE).
