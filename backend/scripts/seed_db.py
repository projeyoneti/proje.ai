import asyncio
from sqlalchemy import select
from app.database import AsyncSessionLocal, Base, engine
from app.models.user import User
from app.models.project import Project
from app.api.auth import hash_password

async def seed():
    async with AsyncSessionLocal() as session:
        # Check if user already exists
        result = await session.execute(select(User).where(User.email == "test@example.com"))
        user = result.scalar_one_or_none()
        
        if not user:
            print("Creating test user...")
            user = User(
                email="test@example.com",
                hashed_password=hash_password("testpass123"),
                full_name="Test Kullanıcı",
                is_active=True,
                role="admin"
            )
            session.add(user)
            await session.commit()
            await session.refresh(user)
        else:
            print("Test user already exists.")
            
        # Check if project exists
        result = await session.execute(select(Project).where(Project.name == "Örnek Proje 2024"))
        project = result.scalar_one_or_none()
        
        if not project:
            print("Creating example project...")
            project = Project(
                name="Örnek Proje 2024",
                description="DocuAgent sistemi için ilk test projesi.",
                status="active",
                owner_id=user.id
            )
            session.add(project)
            await session.commit()
        else:
            print("Example project already exists.")
            
    print("Seeding complete!")

if __name__ == "__main__":
    asyncio.run(seed())
