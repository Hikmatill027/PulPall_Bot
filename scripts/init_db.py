import asyncio
import os
import sys

# Add the project root directory to sys.path
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.append(PROJECT_ROOT)

from database.crud import init_db

# Add the project root directory to sys.path
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.append(PROJECT_ROOT)

async def main():
    print("Initializing database and populating predefined categories...")
    await init_db()
    print("Database initialization complete.")

if __name__ == "__main__":
    asyncio.run(main())
    