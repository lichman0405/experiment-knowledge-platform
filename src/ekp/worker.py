"""Platform Worker entry point.

The worker runs background jobs from the same codebase as the API:
  - OCR processing
  - PDF parsing
  - Embedding computation
  - Agent pre-review

Usage:
    uv run platform-worker
    python -m platform.worker
"""


def main() -> None:
    """Run the worker process."""
    # In later phases this will:
    #   1. Connect to the job/outbox table.
    #   2. Poll for pending jobs.
    #   3. Dispatch to the correct handler.
    # For the baseline, this is a placeholder that prints its identity.
    print("[worker] platform-worker started (baseline — no job loop yet)")


if __name__ == "__main__":
    main()
