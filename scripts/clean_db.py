#!/usr/bin/env python3
"""Script to clean all data from the database."""
import asyncio
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy import text


async def clean_database():
    """Delete all data from database tables."""
    engine = create_async_engine('sqlite+aiosqlite:///./app.db')
    async with engine.begin() as conn:
        # Delete in order to respect foreign key constraints
        await conn.execute(text('DELETE FROM tasks'))
        await conn.execute(text('DELETE FROM projects'))
        await conn.execute(text('DELETE FROM users'))
    await engine.dispose()
    print("Database cleaned successfully")


if __name__ == "__main__":
    asyncio.run(clean_database())

