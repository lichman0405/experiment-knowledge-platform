"""Platform API entry point.

Usage:
    uv run platform-api
    python -m platform.main
"""

import uvicorn

from ekp.api.app import create_app

app = create_app()


def main() -> None:
    """Run the API server."""
    uvicorn.run(
        "ekp.main:app",
        host="0.0.0.0",
        port=8000,
        reload=False,
    )


if __name__ == "__main__":
    main()
