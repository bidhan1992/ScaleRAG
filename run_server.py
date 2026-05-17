#!/usr/bin/env python3
"""Run the ScaleRAG FastAPI server."""
import os
import sys
from pathlib import Path

# Add current directory to path so uvicorn can find 'app'
sys.path.insert(0, str(Path(__file__).parent))


def find_free_port(start_port: int) -> int:
    import socket

    for port in range(start_port, start_port + 100):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                sock.bind(("127.0.0.1", port))
            except OSError:
                continue
            return port
    raise RuntimeError(f"No free port found starting from {start_port}")

if __name__ == "__main__":
    import uvicorn

    requested_port = int(os.getenv("PORT", "8000"))
    port = find_free_port(requested_port)
    if port != requested_port:
        print(f"Port {requested_port} is busy, using {port} instead.")
    
    uvicorn.run(
        "app.main:app",
        host="127.0.0.1",
        port=port,
        reload=False,
        access_log=False
    )
