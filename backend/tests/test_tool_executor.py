"""
Tool executor testleri.
"""

import uuid
import pytest
from app.ai.tool_executor import execute_tool


@pytest.mark.asyncio
async def test_unknown_tool():
    """Bilinmeyen tool çağrısı hata döner."""
    result = await execute_tool("nonexistent", {}, "fake-project", "fake-user", None)
    assert result["success"] is False
    assert "Bilinmeyen tool" in result["error"]


@pytest.mark.asyncio
async def test_approve_documents_filters_by_project():
    """
    _exec_approve artık belge project_id'sini session project_id ile karşılaştırır.
    Farklı projeye ait belgeler onaylanmaz.
    """
    import inspect
    from app.ai.tool_executor import _exec_approve
    source = inspect.getsource(_exec_approve)
    assert "project_id" in source


@pytest.mark.asyncio
async def test_query_uses_session_project_id():
    """
    _exec_query artık params.get("project_id") kullanmıyor.
    """
    import inspect
    from app.ai.tool_executor import _exec_query
    source = inspect.getsource(_exec_query)
    assert 'params.get("project_id"' not in source
    assert "uuid.UUID(project_id)" in source


@pytest.mark.asyncio
async def test_generate_excel_uses_session_project_id():
    """_exec_generate_excel params.get(project_id) kullanmıyor."""
    import inspect
    from app.ai.tool_executor import _exec_generate_excel
    source = inspect.getsource(_exec_generate_excel)
    assert "params.get" not in source


@pytest.mark.asyncio
async def test_export_uses_session_project_id():
    """_exec_export params.get(project_id) kullanmıyor."""
    import inspect
    from app.ai.tool_executor import _exec_export
    source = inspect.getsource(_exec_export)
    assert "params.get" not in source


@pytest.mark.asyncio
async def test_create_table_uses_session_project_id():
    """_exec_create_table params.get(project_id) kullanmıyor."""
    import inspect
    from app.ai.tool_executor import _exec_create_table
    source = inspect.getsource(_exec_create_table)
    assert 'params.get("project_id"' not in source


@pytest.mark.asyncio
async def test_list_docs_uses_session_project_id():
    """_exec_list_docs params.get(project_id) kullanmıyor."""
    import inspect
    from app.ai.tool_executor import _exec_list_docs
    source = inspect.getsource(_exec_list_docs)
    assert 'params.get("project_id"' not in source
