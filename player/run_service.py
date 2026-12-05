"""Starts one service on 127.0.0.1. Used by the launcher in developer mode and as the entry point when each service is
packed into the installer:  python run_service.py <name> <port>   (or, packed:  <name>.exe <port>)"""
import sys

import uvicorn


def run(app, port):
    uvicorn.run(app, host="127.0.0.1", port=int(port), log_level="info")


if __name__ == "__main__":
    # Developer mode: the current folder is the service's own folder, so `main` is that service's main.py.
    sys.path.insert(0, ".")
    from main import app  # noqa: E402

    run(app, sys.argv[-1])
