"""Initialize the storage for the SEO Article Generator."""

import asyncio
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.config import get_settings
from app.db import setup_database


async def main():
    """Initialize the storage."""
    settings = get_settings()
    
    if settings.use_database and settings.database_url:
        print(f"Initializing PostgreSQL database...")
    else:
        print("Using in-memory storage (no database setup required)")

    try:
        await setup_database()
        print("Storage initialized successfully!")
    except Exception as e:
        print(f"Error initializing storage: {e}")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
