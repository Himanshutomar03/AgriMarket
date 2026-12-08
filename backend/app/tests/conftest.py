"""Pytest configuration: set environment variables before any project modules import."""
import os

# Disable the APScheduler background job during test runs so that
# TestClient does not block waiting for the event loop to start.
os.environ.setdefault("TESTING", "1")
