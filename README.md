# File Upload Service

## Setup

1. Create a virtual environment
```bash
python3 -m venv venv
source venv/bin/activate
```

2. Install dependencies
```bash
pip install -r requirements.txt
```

3. Run the application
```bash
uvicorn app.main:app --reload
```

## API Endpoints

- `POST /files/upload`: Upload a file
- `GET /files/`: List files for a user

- `POST /users/`: Create a new user

## Notes
- Currently uses SQLite for local storage
- Stores files in `uploaded_files` directory
- Uses MD5 for file hashing (consider using a more secure hash in production)
