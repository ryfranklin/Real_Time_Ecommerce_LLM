#!/usr/bin/env python3
"""Main entry point for running the application."""

import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

if __name__ == "__main__":
    import uvicorn

    from config import settings

    uvicorn.run(
        "interfaces.api_server:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=True,
    )
