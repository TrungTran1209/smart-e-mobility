"""Uvicorn entry point; importing this module never creates a database."""

from backend.app import create_app

app = create_app()
