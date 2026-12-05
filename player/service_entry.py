"""Entry point for one packed service:  <name>.exe <port>

PyInstaller is run once per service with that service's folder on the path, so `main` here is that service's main.py.
Everything listens on 127.0.0.1 only."""
import sys

import uvicorn

from main import app

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=int(sys.argv[1]), log_config=None)
