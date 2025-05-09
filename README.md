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

## Running Tests

To run the tests, follow these steps:

1. Ensure you have a virtual environment activated
2. Install test dependencies:
   ```
   pip install -r requirements.txt
   ```
3. Run tests using pytest:
   ```
   pytest tests/
   ```


## API Endpoints

- `POST /files/upload`: Upload a file
- `GET /files/`: List files for a user

- `POST /users/`: Create a new user

## Notes
- Currently uses SQLite for local storage
- Stores files in `uploaded_files` directory
- Uses MD5 for file hashing (consider using a more secure hash in production)
