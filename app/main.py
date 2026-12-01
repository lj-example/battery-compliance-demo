"""Uvicorn entrypoint. Bind to 0.0.0.0 and $PORT on Render."""

import logging

from app.config import Settings
from app.factory import create_app

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
app = create_app(Settings.from_env())
