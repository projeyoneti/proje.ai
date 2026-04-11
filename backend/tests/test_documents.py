"""
Document ve export route API testleri.
"""

import uuid
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.auth import get_current_user
from app.database import get_db
from app.models.user import User
from app.models.project import Project
from app.models.document import Document


def _override_user(user_id: str):
    uid = uuid.UUID(user_id)
    mock_user = User(
        id=uid,
        email="docuser@test.com",
        full_name="Doc User",
        role="user",
        is_active=True,
    )
    async def _get_user():
        return mock_user
    return _get_user


@pytest.mark.asyncio
async def test_list_documents_empty(auth_client, test_session: AsyncSession):
    """Yeni projede belge listesi boş döner."""
    ac, user_id = auth_client
    from app.main import app

    project_id = uuid.uuid4()
    test_session.add(Project(
        id=project_id,
        name="Empty Project",
        owner_id=uuid.UUID(user_id),
    ))
    await test_session.commit()

    app.dependency_overrides[get_current_user] = _override_user(user_id)

    r = await ac.get(f"/api/documents/projects/{project_id}/documents")
    assert r.status_code == 200
    data = r.json()
    assert data["documents"] == []

    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_list_documents_with_items(auth_client, test_session: AsyncSession):
    """Belgeler listelenir ve sıralama doğru."""
    ac, user_id = auth_client
    from app.main import app

    project_id = uuid.uuid4()
    test_session.add(Project(
        id=project_id,
        name="Doc Project",
        owner_id=uuid.UUID(user_id),
    ))
    await test_session.commit()

    doc1 = Document(
        id=uuid.uuid4(),
        project_id=project_id,
        file_name="test1.pdf",
        file_path="docs/test1.pdf",
        file_type="application/pdf",
        file_hash="abc123",
        file_size=1024,
        status="extracted",
        document_type="makbuz",
    )
    doc2 = Document(
        id=uuid.uuid4(),
        project_id=project_id,
        file_name="test2.pdf",
        file_path="docs/test2.pdf",
        file_type="application/pdf",
        file_hash="def456",
        file_size=2048,
        status="uploaded",
        document_type="fatura",
    )
    test_session.add_all([doc1, doc2])
    await test_session.commit()

    app.dependency_overrides[get_current_user] = _override_user(user_id)

    r = await ac.get(f"/api/documents/projects/{project_id}/documents")
    assert r.status_code == 200
    data = r.json()
    assert len(data["documents"]) == 2
    filenames = [d["file_name"] for d in data["documents"]]
    assert "test1.pdf" in filenames
    assert "test2.pdf" in filenames

    # Status filtresi
    r = await ac.get(f"/api/documents/projects/{project_id}/documents?status=uploaded")
    assert r.status_code == 200
    assert len(r.json()["documents"]) == 1

    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_project_not_found_documents(auth_client, test_session: AsyncSession):
    """Var olmayan proje 403 döner (ownership check)."""
    ac, user_id = auth_client
    fake_project_id = str(uuid.uuid4())
    r = await ac.get(f"/api/documents/projects/{fake_project_id}/documents")
    assert r.status_code == 403


@pytest.mark.asyncio
async def test_excel_export_not_found_project(auth_client, test_session: AsyncSession):
    """Var olmayan proje export endpoint'inde 403 döner."""
    ac, user_id = auth_client
    fake_project_id = str(uuid.uuid4())
    r = await ac.get(f"/api/exports/projects/{fake_project_id}/excel")
    assert r.status_code == 403


@pytest.mark.asyncio
async def test_export_package_not_found_project(auth_client, test_session: AsyncSession):
    """Var olmayan proje paket export'unda 403 döner."""
    ac, user_id = auth_client
    fake_project_id = str(uuid.uuid4())
    r = await ac.get(f"/api/exports/projects/{fake_project_id}/package")
    assert r.status_code == 403
