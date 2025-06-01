# File Upload Service

## Setup

### Prerequisites
- Python 3.11 or higher
- uv package manager (install from https://astral.sh/uv/install.sh)
- Environment variables (copy `.env.example` to `.env` and configure)

### Installation

1. Install dependencies using uv
```bash
uv sync
```

2. Run the application
```bash
uv run uvicorn app.main:app --reload
```

## Running Tests

To run the tests, follow these steps:

1. Ensure dependencies are installed:
   ```bash
   uv sync
   ```

2. Run tests using pytest:
   ```bash
   uv run pytest tests/
   ```


## API Endpoints

- `POST /files/upload`: Upload a file
- `GET /files/`: List files for a user

- `POST /users/`: Create a new user

## Notes
- Currently uses SQLite for local storage
- Stores files in `uploaded_files` directory
- Uses MD5 for file hashing (consider using a more secure hash in production)
