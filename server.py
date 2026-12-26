"""Command-line entry point for the local benchmark server."""
import argparse
import uvicorn
from app.config import settings


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=settings.port)
    args = parser.parse_args()
    uvicorn.run("app.main:app", host=settings.host, port=args.port, log_level="info", access_log=False)

if __name__ == "__main__":
    main()
