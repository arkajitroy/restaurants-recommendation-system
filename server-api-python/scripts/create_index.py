"""Create the Pinecone serverless index (idempotent).

Usage (from server-api-python/):
    uv run python scripts/create_index.py
"""

from __future__ import annotations

import sys
from pathlib import Path

# Allow `uv run python scripts/create_index.py` without installing the project.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pinecone import Pinecone, ServerlessSpec

from app.core.config import get_settings

CREATE_TIMEOUT_SECONDS = 300


def main() -> int:
    settings = get_settings()
    if settings.pinecone_api_key is None:
        print("PINECONE_API_KEY is not set", file=sys.stderr)
        return 1

    pc = Pinecone(api_key=settings.pinecone_api_key.get_secret_value())
    index_name = settings.pinecone_index

    if pc.indexes.exists(index_name):
        info = pc.indexes.describe(index_name)
        print(
            f"Index '{index_name}' already exists "
            f"(dimension={info.dimension}, metric={info.metric})."
        )
        if info.dimension != settings.embedding_dimension:
            print(
                f"Dimension mismatch: index={info.dimension}, "
                f"expected={settings.embedding_dimension}",
                file=sys.stderr,
            )
            return 1
        return 0

    print(
        f"Creating index '{index_name}' "
        f"(dimension={settings.embedding_dimension}, cosine, "
        f"{settings.pinecone_cloud}/{settings.pinecone_region})..."
    )
    pc.indexes.create(
        name=index_name,
        dimension=settings.embedding_dimension,
        metric="cosine",
        vector_type="dense",
        spec=ServerlessSpec(
            cloud=settings.pinecone_cloud,
            region=settings.pinecone_region,
        ),
        deletion_protection="disabled",
        timeout=CREATE_TIMEOUT_SECONDS,
    )
    print(f"Index '{index_name}' is ready.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
