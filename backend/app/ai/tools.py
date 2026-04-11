"""
Agent'ın çağırabileceği tüm araçlar (tool'lar).
Kullanıcı prompt yazınca agent hangi tool'u çağıracağına karar verir.
"""

AGENT_TOOLS = [
    {
        "name": "extract_document",
        "description": "Yüklenen bir belgeyi (makbuz veya dekont) analiz edip alanları çıkarır. El yazısı makbuzlarda görsel analiz kullanır.",
        "parameters": {
            "type": "object",
            "properties": {
                "document_id": {"type": "string", "description": "Belge ID'si"},
                "force_reprocess": {"type": "boolean", "description": "Daha önce işlenmişse tekrar işle"},
            },
            "required": ["document_id"]
        }
    },
    {
        "name": "update_field",
        "description": "Çıkarılan bir alanın değerini günceller. Örnek: tutarı düzelt, ismi değiştir.",
        "parameters": {
            "type": "object",
            "properties": {
                "document_id": {"type": "string"},
                "field_name": {"type": "string", "description": "Alan adı: ad, soyad, tutar, tarih, makbuz_no, iban, aciklama, referans_no"},
                "new_value": {"type": "string", "description": "Yeni değer"},
            },
            "required": ["document_id", "field_name", "new_value"]
        }
    },
    {
        "name": "update_excel_cell",
        "description": "Excel raporundaki belirli bir hücreyi günceller.",
        "parameters": {
            "type": "object",
            "properties": {
                "project_id": {"type": "string"},
                "sheet_name": {"type": "string", "description": "Sayfa adı: Makbuzlar, Dekontlar, Özet"},
                "row": {"type": "integer"},
                "column": {"type": "integer"},
                "value": {"type": "string"},
            },
            "required": ["project_id", "sheet_name", "row", "column", "value"]
        }
    },
    {
        "name": "query_project_data",
        "description": "Proje verilerini sorgular. Toplam tutar, belge sayısı, eksik alanlar gibi bilgileri döndürür.",
        "parameters": {
            "type": "object",
            "properties": {
                "project_id": {"type": "string"},
                "query": {"type": "string", "description": "Ne sorgulanacak: toplam_tutar, belge_sayisi, eksik_alanlar, onay_durumu, yararlanici_listesi"},
            },
            "required": ["project_id", "query"]
        }
    },
    {
        "name": "generate_excel",
        "description": "Projenin onaylı verilerinden Excel raporu oluşturur.",
        "parameters": {
            "type": "object",
            "properties": {
                "project_id": {"type": "string"},
                "include_summary": {"type": "boolean", "description": "Özet sayfası eklensin mi"},
            },
            "required": ["project_id"]
        }
    },
    {
        "name": "fill_template",
        "description": "Hazır form şablonunu projenin verileriyle doldurur.",
        "parameters": {
            "type": "object",
            "properties": {
                "project_id": {"type": "string"},
                "template_id": {"type": "string"},
                "custom_data": {"type": "object", "description": "Ek veri (opsiyonel)"},
            },
            "required": ["project_id", "template_id"]
        }
    },
    {
        "name": "create_export_package",
        "description": "Projenin tüm çıktılarını (Excel + formlar + belgeler) zip olarak paketler.",
        "parameters": {
            "type": "object",
            "properties": {
                "project_id": {"type": "string"},
                "include_originals": {"type": "boolean", "description": "Orijinal belgeleri dahil et"},
            },
            "required": ["project_id"]
        }
    },
    {
        "name": "create_table",
        "description": "Verilen yapıda yeni bir tablo/sayfa oluşturur.",
        "parameters": {
            "type": "object",
            "properties": {
                "project_id": {"type": "string"},
                "table_name": {"type": "string"},
                "columns": {
                    "type": "array",
                    "items": {"type": "object", "properties": {
                        "name": {"type": "string"},
                        "type": {"type": "string", "enum": ["text", "number", "date", "currency"]}
                    }}
                },
            },
            "required": ["project_id", "table_name", "columns"]
        }
    },
    {
        "name": "approve_documents",
        "description": "Belirtilen belgeleri toplu olarak onaylar.",
        "parameters": {
            "type": "object",
            "properties": {
                "document_ids": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["document_ids"]
        }
    },
    {
        "name": "list_documents",
        "description": "Projedeki belgeleri listeler. Filtreleme yapılabilir.",
        "parameters": {
            "type": "object",
            "properties": {
                "project_id": {"type": "string"},
                "status": {"type": "string", "enum": ["all", "pending", "extracted", "approved", "rejected"]},
                "document_type": {"type": "string", "enum": ["all", "makbuz", "dekont", "fatura"]},
            },
            "required": ["project_id"]
        }
    },
]
