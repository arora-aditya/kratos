from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.database import init_db
from app.routers import file_router, user_router, folder_router
# Import models to ensure they're registered with SQLAlchemy metadata
from app.models import User, Folder, File, Rule, ActionLog


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


# Initialize FastAPI app
app = FastAPI(
    title="File Upload Service",
    description="A simple file upload and management service",
    version="0.1.0",
    lifespan=lifespan,
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows all origins
    allow_credentials=True,
    allow_methods=["*"],  # Allows all methods
    allow_headers=["*"],  # Allows all headers
)

# Include routers
app.include_router(file_router.router, prefix="/files", tags=["files"])
app.include_router(user_router.router, prefix="/users", tags=["users"])
app.include_router(folder_router.router, prefix="/folders", tags=["folders"])
