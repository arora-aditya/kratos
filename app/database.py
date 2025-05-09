from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session, declarative_base

# Create a single base for all models
Base = declarative_base()

# SQLite database URL
DATABASE_URL = "sqlite:///./app_database.db"

# Create engine
engine = create_engine(
    DATABASE_URL, 
    connect_args={"check_same_thread": False}  # Only for SQLite
)

# Create SessionLocal class
SessionLocal = sessionmaker(
    autocommit=False, 
    autoflush=False, 
    bind=engine
)

def init_db():
    """
    Initialize the database, creating tables if they don't exist
    """
    Base.metadata.create_all(bind=engine)

def get_db() -> Session:
    """
    Dependency that creates a new database session for each request
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
