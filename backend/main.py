from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .database import engine, Base
from . import models # Register models with Base.metadata

# Create tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="AL Authenticator API",
    description="AI-powered document forgery detection system backend.",
    version="1.0.0"
)

from .routers import auth, documents
from fastapi.staticfiles import StaticFiles

app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

app.include_router(auth.router)
app.include_router(documents.router)

# CORS configuration
origins = [
    "http://localhost:5173", # Vite default
    "http://localhost:3000",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def read_root():
    return {"status": "running", "version": "v1.2-deep-scan", "time": "10:45"}
