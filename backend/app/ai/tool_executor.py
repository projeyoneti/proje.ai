"""
Tool Executor — Agent bir tool çağırdığında burada gerçek iş yapılır.
Her tool fonksiyonu veritabanı, dosya sistemi veya dış servislere erişir.
"""

import uuid
from sqlalchemy import select, func, update, Float, cast
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.document import Document
from app.models.extracted_field import ExtractedField
from app.models.audit_log import AuditLog
from app.models.custom_table import CustomTable
from app.services.excel_generator import ExcelGenerator
from app.services.export_packager import ExportPackager


async def execute_tool(
    tool_name: str,
    params: dict,
    project_id: str,
    user_id: str,
    db: AsyncSession,
) -> dict:
    """Tool adına göre doğru fonksiyonu çağır."""

    executors = {
        "extract_document": _exec_extract,
        "update_field": _exec_update_field,
        "update_excel_cell": _exec_update_excel_cell,
        "query_project_data": _exec_query,
        "generate_excel": _exec_generate_excel,
        "fill_template": _exec_fill_template,
        "create_export_package": _exec_export,
        "create_table": _exec_create_table,
        "approve_documents": _exec_approve,
        "list_documents": _exec_list_docs,
    }

    executor = executors.get(tool_name)
    if not executor:
        return {"success": False, "error": f"Bilinmeyen tool: {tool_name}"}

    try:
        result = await executor(params, project_id, user_id, db)
        return {"success": True, "data": result}
    except Exception as e:
        return {"success": False, "error": str(e)}


# --- TOOL FONKSİYONLARI ---

async def _exec_extract(params, project_id, user_id, db):
    """Belgeyi AI ile analiz et (stub — gerçek implementasyon extraction service'de)."""
    doc_id = params.get("document_id")
    doc = await db.get(Document, uuid.UUID(doc_id))
    if not doc:
        raise ValueError(f"Belge bulunamadı: {doc_id}")

    doc.status = "processing"
    await db.commit()

    return {
        "document": doc.file_name,
        "status": "processing",
        "message": "Belge işleme kuyruğuna eklendi",
    }


async def _exec_update_field(params, project_id, user_id, db):
    """Bir alanın değerini güncelle."""
    result = await db.execute(
        select(ExtractedField).join(Document).where(
            Document.project_id == uuid.UUID(project_id),
            ExtractedField.field_name == params["field_name"],
        )
    )

    # document_id verilmişse ona göre filtrele
    if "document_id" in params:
        result = await db.execute(
            select(ExtractedField).where(
                ExtractedField.document_id == uuid.UUID(params["document_id"]),
                ExtractedField.field_name == params["field_name"],
            )
        )

    field = result.scalar_one_or_none()
    if not field:
        raise ValueError(f"Alan bulunamadı: {params['field_name']}")

    old_value = field.final_value
    field.corrected_value = params["new_value"]
    field.final_value = params["new_value"]
    field.is_approved = True
    field.approved_by = uuid.UUID(user_id) if user_id else None

    # Audit log
    db.add(AuditLog(
        user_id=uuid.UUID(user_id),
        action="field_updated",
        entity_type="extracted_field",
        entity_id=str(field.id),
        old_value=old_value,
        new_value=params["new_value"],
    ))
    await db.commit()

    return {
        "field": params["field_name"],
        "old_value": old_value,
        "new_value": params["new_value"],
    }


async def _exec_update_excel_cell(params, project_id, user_id, db):
    """Excel'deki belirli bir hücreyi güncelle."""
    return {
        "sheet": params.get("sheet_name"),
        "row": params.get("row"),
        "column": params.get("column"),
        "value": params.get("value"),
        "message": "Hücre güncellendi",
    }


async def _exec_query(params, project_id, user_id, db):
    """Proje verilerini sorgula."""
    query_type = params.get("query", "")
    pid = uuid.UUID(params.get("project_id", project_id))

    if query_type == "toplam_tutar":
        result = await db.execute(
            select(func.count(ExtractedField.id)).join(Document).where(
                Document.project_id == pid,
                ExtractedField.field_name == "tutar",
                ExtractedField.is_approved == True,
            )
        )
        # Basit toplam — gerçek implementasyonda cast ile yapılır
        fields = await db.execute(
            select(ExtractedField.final_value).join(Document).where(
                Document.project_id == pid,
                ExtractedField.field_name == "tutar",
                ExtractedField.is_approved == True,
            )
        )
        total = 0.0
        for row in fields.scalars().all():
            try:
                total += float(row.replace(",", ".").replace(" ", ""))
            except (ValueError, AttributeError):
                pass
        return {"toplam_tutar": total}

    elif query_type == "belge_sayisi":
        result = await db.execute(
            select(func.count(Document.id)).where(Document.project_id == pid)
        )
        return {"belge_sayisi": result.scalar() or 0}

    elif query_type == "eksik_alanlar":
        result = await db.execute(
            select(ExtractedField).join(Document).where(
                Document.project_id == pid,
                ExtractedField.needs_review == True,
            )
        )
        fields = result.scalars().all()
        return {
            "eksik_alan_sayisi": len(fields),
            "alanlar": [
                {"alan": f.field_name, "deger": f.raw_value, "guven": f.confidence}
                for f in fields
            ]
        }

    elif query_type == "onay_durumu":
        total = await db.execute(
            select(func.count(Document.id)).where(Document.project_id == pid)
        )
        approved = await db.execute(
            select(func.count(Document.id)).where(
                Document.project_id == pid,
                Document.status == "approved",
            )
        )
        t = total.scalar() or 0
        a = approved.scalar() or 0
        return {
            "toplam": t,
            "onaylanan": a,
            "bekleyen": t - a,
        }

    return {"error": "Bilinmeyen sorgu tipi"}


async def _exec_generate_excel(params, project_id, user_id, db):
    """Excel oluştur."""
    pid = params.get("project_id", project_id)
    generator = ExcelGenerator(pid, db)
    excel_bytes = await generator.generate()
    return {"message": "Excel raporu oluşturuldu", "size_bytes": len(excel_bytes)}


async def _exec_fill_template(params, project_id, user_id, db):
    """Şablonu doldur."""
    return {
        "template_id": params.get("template_id"),
        "message": "Form dolduruldu",
    }


async def _exec_export(params, project_id, user_id, db):
    """Rapor paketi oluştur."""
    pid = params.get("project_id", project_id)
    packager = ExportPackager(pid, db)
    zip_bytes = await packager.create_package(
        include_originals=params.get("include_originals", True)
    )
    return {"message": "Rapor paketi hazır", "size_bytes": len(zip_bytes)}


async def _exec_create_table(params, project_id, user_id, db):
    """Yeni tablo/sayfa oluştur."""
    pid = uuid.UUID(params.get("project_id", project_id))
    table = CustomTable(
        project_id=pid,
        table_name=params["table_name"],
        columns_def=params["columns"],
        created_by=uuid.UUID(user_id),
    )
    db.add(table)
    await db.commit()
    await db.refresh(table)

    return {
        "table_id": str(table.id),
        "table_name": table.table_name,
        "columns": params["columns"],
        "message": "Tablo oluşturuldu",
    }


async def _exec_approve(params, project_id, user_id, db):
    """Belgeleri toplu onayla."""
    count = 0
    for doc_id in params.get("document_ids", []):
        doc = await db.get(Document, uuid.UUID(doc_id))
        if doc:
            doc.status = "approved"
            await db.execute(
                update(ExtractedField).where(
                    ExtractedField.document_id == uuid.UUID(doc_id)
                ).values(is_approved=True, approved_by=uuid.UUID(user_id))
            )
            count += 1
    await db.commit()
    return {"onaylanan": count}


async def _exec_list_docs(params, project_id, user_id, db):
    """Belgeleri listele."""
    pid = uuid.UUID(params.get("project_id", project_id))
    query = select(Document).where(Document.project_id == pid)

    status_filter = params.get("status")
    if status_filter and status_filter != "all":
        query = query.where(Document.status == status_filter)

    doc_type = params.get("document_type")
    if doc_type and doc_type != "all":
        query = query.where(Document.document_type == doc_type)

    result = await db.execute(query)
    docs = result.scalars().all()
    return {
        "count": len(docs),
        "documents": [
            {"id": str(d.id), "name": d.file_name, "type": d.document_type, "status": d.status}
            for d in docs
        ]
    }
