import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import select

from app.core.config import settings
from app.core.db import async_session_factory
from app.core.security import hash_password
from app.models.user import User


async def seed_admin() -> None:
    async with async_session_factory() as session:
        existing = await session.scalar(select(User).where(User.email == settings.admin_email))
        if existing:
            print(f"User {settings.admin_email} already exists, skipping.")
            return
        user = User(
            email=settings.admin_email,
            hashed_password=hash_password(settings.admin_password),
            role="admin",
        )
        session.add(user)
        await session.commit()
        print(f"Created admin user {settings.admin_email}")


if __name__ == "__main__":
    asyncio.run(seed_admin())
