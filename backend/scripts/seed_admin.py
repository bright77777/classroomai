"""Seed default users for ClassroomAI."""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy import select

from app.database import AsyncSessionLocal
from app.models.user import User, UserRole
from app.utils.security import hash_password


SEED_USERS = [
    {
        "email": "admin@classroomai.local",
        "password": "ClassroomAI2024!",
        "full_name": "Administrateur Système",
        "role": UserRole.admin,
    },
    {
        "email": "enseignant@classroomai.local",
        "password": "Test1234!",
        "full_name": "Jean Dupont",
        "role": UserRole.enseignant,
    },
    {
        "email": "conseiller@classroomai.local",
        "password": "Test1234!",
        "full_name": "Marie Martin",
        "role": UserRole.conseiller_orientation,
    },
    {
        "email": "psy@classroomai.local",
        "password": "Test1234!",
        "full_name": "Dr. Sophie Bernard",
        "role": UserRole.psychologue,
    },
]


async def seed() -> None:
    async with AsyncSessionLocal() as db:
        for entry in SEED_USERS:
            existing = await db.execute(
                select(User).where(User.email == entry["email"])
            )
            if existing.scalar_one_or_none():
                print(f"[skip] {entry['email']} existe déjà")
                continue

            user = User(
                email=entry["email"],
                hashed_password=hash_password(entry["password"]),
                full_name=entry["full_name"],
                role=entry["role"],
                is_active=True,
            )
            db.add(user)
            print(f"[create] {entry['email']} ({entry['role'].value})")

        await db.commit()
    print("Seed terminé.")


if __name__ == "__main__":
    asyncio.run(seed())
