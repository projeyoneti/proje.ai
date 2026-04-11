# BELGE İŞLEME & RAPORLAMA SİSTEMİ
# Sıfırdan Proje İnşa Planı

---

## BÖLÜM 1: SİSTEM NEDİR?

### Tek Cümleyle
Makbuz ve dekont yükle → AI verileri çıkarsın → Excel'e aktar → hazır formları doldur → rapor paketi indir.

### Fark: Ortada Bir AI Agent Var
Sistem klasik bir form uygulaması DEĞİL. Merkezde bir **AI agent** var.
Kullanıcı bu agent'a prompt yazarak her şeyi yönetiyor:

```
Kullanıcı: "Bu makbuzdaki tutarı 1500 olarak düzelt"
Agent:     → Excel'deki ilgili satırı günceller, audit log yazar

Kullanıcı: "Tüm makbuzların toplam tutarını hesapla"
Agent:     → Veritabanını sorgular, sonucu döndürür

Kullanıcı: "Form 9'u bu projenin verileriyle doldur"
Agent:     → Şablonu alır, placeholder'ları doldurur, PDF üretir

Kullanıcı: "Şu 3 belgeyi tekrar analiz et"
Agent:     → Vision AI'a gönderir, sonuçları günceller
```

### AI Provider Sistemi
Tek bir AI'a bağımlı değil. Kullanıcı seçebilir:

| Provider | Kullanım | Model |
|----------|----------|-------|
| Anthropic Claude | Vision çıkarım + agent | claude-sonnet-4 |
| OpenAI | Vision çıkarım + agent | gpt-4o |
| Google Gemini | Vision çıkarım + agent | gemini-2.5-pro |
| Qwen | Vision çıkarım | qwen-vl-max |
| Ollama (lokal) | Gizlilik gereken durumlar | llava, mistral |

Kullanıcı ayarlardan provider seçer. Sistem aynı prompt'u seçilen provider'a yönlendirir.

---

## BÖLÜM 2: MİMARİ ŞEMA

```
┌─────────────────────────────────────────────────────────────┐
│                        FRONTEND                              │
│                     (React + Vite)                           │
│                                                              │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌───────────────┐  │
│  │ Belge    │ │ Doğrulama│ │ Excel    │ │ AI Chat       │  │
│  │ Yükleme  │ │ Ekranı   │ │ Önizleme │ │ (Komut Paneli)│  │
│  └──────────┘ └──────────┘ └──────────┘ └───────────────┘  │
│                          │                                   │
└──────────────────────────┼───────────────────────────────────┘
                           │ HTTP / WebSocket
┌──────────────────────────┼───────────────────────────────────┐
│                      BACKEND (FastAPI)                        │
│                          │                                    │
│  ┌───────────────────────┼────────────────────────────┐      │
│  │              AI AGENT ROUTER                        │      │
│  │                       │                             │      │
│  │  Kullanıcı promptu → Agent anlıyor → Tool çağırıyor│      │
│  │                       │                             │      │
│  │  ┌─────────┐ ┌───────┴───────┐ ┌────────────┐     │      │
│  │  │ Provider│ │  Tool System  │ │  Memory /  │     │      │
│  │  │ Manager │ │               │ │  Context   │     │      │
│  │  │         │ │ - extract_doc │ │            │     │      │
│  │  │ Claude  │ │ - update_cell │ │ Önceki     │     │      │
│  │  │ OpenAI  │ │ - fill_form   │ │ komutları  │     │      │
│  │  │ Gemini  │ │ - gen_excel   │ │ hatırlar   │     │      │
│  │  │ Qwen    │ │ - query_data  │ │            │     │      │
│  │  │ Ollama  │ │ - create_table│ │            │     │      │
│  │  └─────────┘ └───────────────┘ └────────────┘     │      │
│  └────────────────────────────────────────────────────┘      │
│                          │                                    │
│  ┌───────────┐ ┌────────┴────────┐ ┌──────────────┐         │
│  │ Auth /    │ │ Celery Worker   │ │ Storage      │         │
│  │ RBAC     │ │ (async işler)   │ │ (MinIO/S3)   │         │
│  └───────────┘ └─────────────────┘ └──────────────┘         │
│                          │                                    │
│                    ┌─────┴─────┐                              │
│                    │PostgreSQL │                              │
│                    └───────────┘                              │
└──────────────────────────────────────────────────────────────┘
```

---

## BÖLÜM 3: AI AGENT SİSTEMİ (ÇEKİRDEK)

### 3.1 Provider Manager — Çoklu AI Desteği

```python
# backend/app/ai/provider_manager.py

"""
Her AI provider için tek bir arayüz.
Kullanıcı hangi provider'ı seçtiyse, sistem o provider'a yönlendirir.
"""

from abc import ABC, abstractmethod
from typing import Optional
import httpx, base64, json


class AIProvider(ABC):
    """Tüm provider'ların uyması gereken arayüz."""
    
    @abstractmethod
    async def chat(self, messages: list[dict], tools: list[dict] = None) -> dict:
        """Metin tabanlı sohbet / komut çalıştırma."""
        pass
    
    @abstractmethod
    async def vision(self, image_b64: str, prompt: str) -> dict:
        """Görsel analiz — makbuz/dekont okuma."""
        pass


class ClaudeProvider(AIProvider):
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://api.anthropic.com/v1/messages"
        self.model = "claude-sonnet-4-20250514"
    
    async def chat(self, messages, tools=None):
        payload = {
            "model": self.model,
            "max_tokens": 4096,
            "messages": messages,
        }
        if tools:
            payload["tools"] = tools
        
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                self.base_url,
                headers={
                    "x-api-key": self.api_key,
                    "anthropic-version": "2023-06-01",
                    "content-type": "application/json",
                },
                json=payload,
                timeout=120,
            )
            return resp.json()
    
    async def vision(self, image_b64, prompt):
        return await self.chat([{
            "role": "user",
            "content": [
                {"type": "image", "source": {
                    "type": "base64",
                    "media_type": "image/jpeg",
                    "data": image_b64,
                }},
                {"type": "text", "text": prompt},
            ]
        }])


class OpenAIProvider(AIProvider):
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://api.openai.com/v1/chat/completions"
        self.model = "gpt-4o"
    
    async def chat(self, messages, tools=None):
        payload = {"model": self.model, "messages": messages}
        if tools:
            payload["tools"] = [
                {"type": "function", "function": t} for t in tools
            ]
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                self.base_url,
                headers={"Authorization": f"Bearer {self.api_key}"},
                json=payload,
                timeout=120,
            )
            return resp.json()
    
    async def vision(self, image_b64, prompt):
        return await self.chat([{
            "role": "user",
            "content": [
                {"type": "image_url", "image_url": {
                    "url": f"data:image/jpeg;base64,{image_b64}"
                }},
                {"type": "text", "text": prompt},
            ]
        }])


class GeminiProvider(AIProvider):
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.model = "gemini-2.5-pro"
    
    async def chat(self, messages, tools=None):
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent?key={self.api_key}"
        # Gemini formatına dönüştür
        contents = []
        for msg in messages:
            role = "user" if msg["role"] == "user" else "model"
            if isinstance(msg["content"], str):
                contents.append({"role": role, "parts": [{"text": msg["content"]}]})
            else:
                parts = []
                for block in msg["content"]:
                    if block["type"] == "text":
                        parts.append({"text": block["text"]})
                    elif block["type"] == "image":
                        parts.append({"inline_data": {
                            "mime_type": "image/jpeg",
                            "data": block["source"]["data"]
                        }})
                contents.append({"role": role, "parts": parts})
        
        async with httpx.AsyncClient() as client:
            resp = await client.post(url, json={"contents": contents}, timeout=120)
            return resp.json()
    
    async def vision(self, image_b64, prompt):
        return await self.chat([{
            "role": "user",
            "content": [
                {"type": "image", "source": {"data": image_b64}},
                {"type": "text", "text": prompt},
            ]
        }])


class QwenProvider(AIProvider):
    """Alibaba Qwen VL — özellikle vision için güçlü."""
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions"
        self.model = "qwen-vl-max"
    
    async def chat(self, messages, tools=None):
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                self.base_url,
                headers={"Authorization": f"Bearer {self.api_key}"},
                json={"model": self.model, "messages": messages},
                timeout=120,
            )
            return resp.json()
    
    async def vision(self, image_b64, prompt):
        return await self.chat([{
            "role": "user",
            "content": [
                {"type": "image_url", "image_url": {
                    "url": f"data:image/jpeg;base64,{image_b64}"
                }},
                {"type": "text", "text": prompt},
            ]
        }])


class OllamaProvider(AIProvider):
    """Lokal çalışan model — gizlilik için."""
    def __init__(self, base_url: str = "http://localhost:11434"):
        self.base_url = base_url
        self.model = "llava"
    
    async def chat(self, messages, tools=None):
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{self.base_url}/api/chat",
                json={"model": self.model, "messages": messages, "stream": False},
                timeout=300,
            )
            return resp.json()
    
    async def vision(self, image_b64, prompt):
        return await self.chat([{
            "role": "user",
            "content": prompt,
            "images": [image_b64],
        }])


# --- FABRİKA ---

PROVIDERS = {
    "claude": ClaudeProvider,
    "openai": OpenAIProvider,
    "gemini": GeminiProvider,
    "qwen": QwenProvider,
    "ollama": OllamaProvider,
}

def get_provider(provider_name: str, config: dict) -> AIProvider:
    """Ayarlara göre doğru provider'ı döndür."""
    cls = PROVIDERS.get(provider_name)
    if not cls:
        raise ValueError(f"Bilinmeyen provider: {provider_name}")
    
    if provider_name == "ollama":
        return cls(base_url=config.get("ollama_url", "http://localhost:11434"))
    return cls(api_key=config[f"{provider_name}_api_key"])
```

### 3.2 Tool System — Agent'ın Yapabildiği İşler

```python
# backend/app/ai/tools.py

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
```

### 3.3 Agent Router — Prompt'u Anlayıp Tool Çağırma

```python
# backend/app/ai/agent.py

"""
Ana agent. Kullanıcıdan gelen prompt'u alır,
hangi tool'u çağıracağına karar verir, çalıştırır, sonucu döndürür.
"""

from app.ai.provider_manager import get_provider
from app.ai.tools import AGENT_TOOLS
from app.ai.tool_executor import execute_tool
from app.models.audit_log import AuditLog


SYSTEM_PROMPT = """Sen bir proje raporlama asistanısın. Türkçe konuşursun.

Görevlerin:
- Kullanıcının yüklediği makbuz ve dekontları analiz etmek
- Çıkarılan verileri düzenlemek
- Excel raporları oluşturmak
- Form şablonlarını doldurmak
- Proje verilerini sorgulamak

Her zaman:
- Türkçe yanıt ver
- Yapılan değişiklikleri özetle
- Hata varsa açıkla
- Onay gerektiren işlemlerde önce sor

Kullanıcının komutlarını anla ve uygun tool'u çağır.
"""


class AgentRouter:
    def __init__(self, provider_name: str, config: dict, db_session):
        self.provider = get_provider(provider_name, config)
        self.db = db_session
        self.conversation_history = []
    
    async def process_message(
        self, 
        user_message: str, 
        project_id: str,
        user_id: str,
    ) -> dict:
        """Kullanıcı mesajını işle, tool çağır, sonucu döndür."""
        
        # Mesajı geçmişe ekle
        self.conversation_history.append({
            "role": "user",
            "content": user_message,
        })
        
        # Provider'a gönder (tool tanımlarıyla birlikte)
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            # Proje bağlamını ekle
            {"role": "system", "content": await self._get_project_context(project_id)},
            *self.conversation_history,
        ]
        
        response = await self.provider.chat(
            messages=messages,
            tools=AGENT_TOOLS,
        )
        
        # Tool çağrısı var mı?
        tool_calls = self._extract_tool_calls(response)
        
        if tool_calls:
            results = []
            for tool_call in tool_calls:
                # Tool'u çalıştır
                result = await execute_tool(
                    tool_name=tool_call["name"],
                    params=tool_call["params"],
                    project_id=project_id,
                    user_id=user_id,
                    db=self.db,
                )
                results.append(result)
                
                # Audit log
                await self._log_action(
                    user_id=user_id,
                    action=f"tool:{tool_call['name']}",
                    details=tool_call["params"],
                )
            
            # Tool sonuçlarını agent'a geri gönder → kullanıcıya özet yaptır
            self.conversation_history.append({
                "role": "assistant",
                "content": json.dumps(results, ensure_ascii=False),
            })
            
            # Özet yanıt al
            summary_response = await self.provider.chat(
                messages=[
                    *messages,
                    {"role": "assistant", "content": json.dumps(results, ensure_ascii=False)},
                    {"role": "user", "content": "Yapılan işlemi kullanıcıya Türkçe özetle."},
                ]
            )
            
            return {
                "type": "tool_result",
                "message": self._extract_text(summary_response),
                "tool_results": results,
            }
        else:
            # Direkt metin yanıtı
            text = self._extract_text(response)
            self.conversation_history.append({
                "role": "assistant",
                "content": text,
            })
            return {
                "type": "text",
                "message": text,
            }
    
    async def _get_project_context(self, project_id: str) -> str:
        """Proje bağlamını agent'a ver."""
        project = await self.db.get(Project, project_id)
        doc_count = await self.db.execute(
            select(func.count(Document.id)).where(Document.project_id == project_id)
        )
        return f"""
Aktif proje: {project.name}
Proje ID: {project_id}
Tarih aralığı: {project.start_date} - {project.end_date}
Toplam belge: {doc_count.scalar()}
"""
    
    def _extract_tool_calls(self, response: dict) -> list:
        """Provider yanıtından tool çağrılarını çıkar."""
        # Claude formatı
        if "content" in response:
            return [
                {"name": block["name"], "params": block.get("input", {})}
                for block in response["content"]
                if block.get("type") == "tool_use"
            ]
        # OpenAI formatı
        if "choices" in response:
            msg = response["choices"][0].get("message", {})
            if "tool_calls" in msg:
                return [
                    {"name": tc["function"]["name"], 
                     "params": json.loads(tc["function"]["arguments"])}
                    for tc in msg["tool_calls"]
                ]
        return []
    
    def _extract_text(self, response: dict) -> str:
        """Provider yanıtından metin çıkar."""
        # Claude
        if "content" in response and isinstance(response["content"], list):
            return " ".join(
                b["text"] for b in response["content"] if b.get("type") == "text"
            )
        # OpenAI
        if "choices" in response:
            return response["choices"][0]["message"]["content"]
        # Gemini
        if "candidates" in response:
            return response["candidates"][0]["content"]["parts"][0]["text"]
        return str(response)
```

### 3.4 Tool Executor — Gerçek İşleri Yapan Katman

```python
# backend/app/ai/tool_executor.py

"""
Agent bir tool çağırdığında burada gerçek iş yapılır.
Her tool fonksiyonu veritabanı, dosya sistemi veya dış servislere erişir.
"""

from app.services.extraction import vision_extractor
from app.services.excel_generator import ExcelGenerator
from app.services.template_filler import TemplateFiller
from app.services.export_packager import ExportPackager


async def execute_tool(
    tool_name: str,
    params: dict,
    project_id: str,
    user_id: str,
    db,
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
    """Belgeyi vision AI ile analiz et."""
    doc = await db.get(Document, params["document_id"])
    provider = get_current_provider(user_id, db)  # Kullanıcının seçtiği provider
    
    fields = await vision_extractor.extract(
        file_path=doc.file_path,
        document_type=doc.document_type,
        provider=provider,
    )
    
    # Alanları DB'ye kaydet
    for field in fields:
        ef = ExtractedField(
            document_id=doc.id,
            field_name=field["field_name"],
            raw_value=field["value"],
            final_value=field["value"],
            confidence=field["confidence"],
            needs_review=field["confidence"] < 0.80,
        )
        db.add(ef)
    await db.commit()
    
    return {
        "document": doc.file_name,
        "fields_extracted": len(fields),
        "needs_review": sum(1 for f in fields if f["confidence"] < 0.80),
        "fields": fields,
    }


async def _exec_update_field(params, project_id, user_id, db):
    """Bir alanın değerini güncelle."""
    field = await db.execute(
        select(ExtractedField).where(
            ExtractedField.document_id == params["document_id"],
            ExtractedField.field_name == params["field_name"],
        )
    )
    field = field.scalar_one()
    
    old_value = field.final_value
    field.corrected_value = params["new_value"]
    field.final_value = params["new_value"]
    field.is_approved = True
    field.approved_by = user_id
    
    # Audit log
    db.add(AuditLog(
        user_id=user_id,
        action="field_updated",
        entity_type="extracted_field",
        entity_id=field.id,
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
    generator = ExcelGenerator(project_id, db)
    result = await generator.update_cell(
        sheet_name=params["sheet_name"],
        row=params["row"],
        column=params["column"],
        value=params["value"],
    )
    return result


async def _exec_query(params, project_id, user_id, db):
    """Proje verilerini sorgula."""
    query_type = params["query"]
    
    if query_type == "toplam_tutar":
        result = await db.execute(
            select(func.sum(
                cast(ExtractedField.final_value, Float)
            )).join(Document).where(
                Document.project_id == project_id,
                ExtractedField.field_name == "tutar",
                ExtractedField.is_approved == True,
            )
        )
        return {"toplam_tutar": result.scalar() or 0}
    
    elif query_type == "belge_sayisi":
        result = await db.execute(
            select(func.count(Document.id)).where(
                Document.project_id == project_id
            )
        )
        return {"belge_sayisi": result.scalar()}
    
    elif query_type == "eksik_alanlar":
        result = await db.execute(
            select(ExtractedField).join(Document).where(
                Document.project_id == project_id,
                ExtractedField.needs_review == True,
            )
        )
        fields = result.scalars().all()
        return {
            "eksik_alan_sayisi": len(fields),
            "alanlar": [
                {"belge": f.document.file_name, "alan": f.field_name, 
                 "deger": f.raw_value, "guven": f.confidence}
                for f in fields
            ]
        }
    
    elif query_type == "onay_durumu":
        total = await db.execute(
            select(func.count(Document.id)).where(Document.project_id == project_id)
        )
        approved = await db.execute(
            select(func.count(Document.id)).where(
                Document.project_id == project_id,
                Document.status == "approved",
            )
        )
        return {
            "toplam": total.scalar(),
            "onaylanan": approved.scalar(),
            "bekleyen": total.scalar() - approved.scalar(),
        }
    
    return {"error": "Bilinmeyen sorgu tipi"}


async def _exec_generate_excel(params, project_id, user_id, db):
    """Excel oluştur."""
    generator = ExcelGenerator(project_id, db)
    path = await generator.generate()
    return {"excel_path": path, "message": "Excel oluşturuldu"}


async def _exec_fill_template(params, project_id, user_id, db):
    """Şablonu doldur."""
    filler = TemplateFiller(db)
    path = await filler.fill(
        template_id=params["template_id"],
        project_id=project_id,
    )
    return {"output_path": path, "message": "Form dolduruldu"}


async def _exec_export(params, project_id, user_id, db):
    """Rapor paketi oluştur."""
    packager = ExportPackager(project_id, db)
    path = await packager.create_package(
        include_originals=params.get("include_originals", True)
    )
    return {"zip_path": path, "message": "Rapor paketi hazır"}


async def _exec_create_table(params, project_id, user_id, db):
    """Yeni tablo/sayfa oluştur."""
    generator = ExcelGenerator(project_id, db)
    result = await generator.create_custom_sheet(
        sheet_name=params["table_name"],
        columns=params["columns"],
    )
    return result


async def _exec_approve(params, project_id, user_id, db):
    """Belgeleri toplu onayla."""
    count = 0
    for doc_id in params["document_ids"]:
        doc = await db.get(Document, doc_id)
        doc.status = "approved"
        # Tüm alanları da onayla
        await db.execute(
            update(ExtractedField).where(
                ExtractedField.document_id == doc_id
            ).values(is_approved=True, approved_by=user_id)
        )
        count += 1
    await db.commit()
    return {"onaylanan": count}


async def _exec_list_docs(params, project_id, user_id, db):
    """Belgeleri listele."""
    query = select(Document).where(Document.project_id == project_id)
    if params.get("status") and params["status"] != "all":
        query = query.where(Document.status == params["status"])
    if params.get("document_type") and params["document_type"] != "all":
        query = query.where(Document.document_type == params["document_type"])
    
    result = await db.execute(query)
    docs = result.scalars().all()
    return {
        "count": len(docs),
        "documents": [
            {"id": str(d.id), "name": d.file_name, "type": d.document_type, "status": d.status}
            for d in docs
        ]
    }
```

---

## BÖLÜM 4: BACKEND API

### 4.1 Ana Uygulama

```python
# backend/app/main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="Proje Raporlama Sistemi", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Route'ları bağla
from app.api import auth, projects, documents, agent_chat, templates, exports, settings
app.include_router(auth.router, prefix="/api/auth", tags=["Auth"])
app.include_router(projects.router, prefix="/api/projects", tags=["Projeler"])
app.include_router(documents.router, prefix="/api/documents", tags=["Belgeler"])
app.include_router(agent_chat.router, prefix="/api/agent", tags=["AI Agent"])
app.include_router(templates.router, prefix="/api/templates", tags=["Şablonlar"])
app.include_router(exports.router, prefix="/api/exports", tags=["Dışa Aktarma"])
app.include_router(settings.router, prefix="/api/settings", tags=["Ayarlar"])
```

### 4.2 Agent Chat Endpoint (WebSocket)

```python
# backend/app/api/agent_chat.py
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends
from app.ai.agent import AgentRouter

router = APIRouter()

# Aktif agent oturumları
active_agents: dict[str, AgentRouter] = {}


@router.websocket("/ws/{project_id}")
async def agent_websocket(
    websocket: WebSocket,
    project_id: str,
    db = Depends(get_db),
):
    """
    Kullanıcı ile AI agent arasında gerçek zamanlı iletişim.
    
    Kullanıcı mesaj gönderir → Agent tool çağırır → Sonuç döner
    """
    await websocket.accept()
    user = await get_current_user_ws(websocket)
    
    # Kullanıcının provider tercihini al
    user_settings = await get_user_settings(user.id, db)
    provider_name = user_settings.get("ai_provider", "claude")
    provider_config = await get_provider_config(user.id, db)
    
    # Agent oluştur
    agent = AgentRouter(provider_name, provider_config, db)
    session_key = f"{user.id}:{project_id}"
    active_agents[session_key] = agent
    
    try:
        while True:
            # Kullanıcıdan mesaj al
            data = await websocket.receive_json()
            user_message = data.get("message", "")
            
            # "Düşünüyorum..." gönder
            await websocket.send_json({
                "type": "thinking",
                "message": "İşleniyor...",
            })
            
            # Agent'a gönder
            result = await agent.process_message(
                user_message=user_message,
                project_id=project_id,
                user_id=str(user.id),
            )
            
            # Sonucu gönder
            await websocket.send_json(result)
    
    except WebSocketDisconnect:
        del active_agents[session_key]


@router.post("/{project_id}/message")
async def agent_message(
    project_id: str,
    body: dict,
    user = Depends(get_current_user),
    db = Depends(get_db),
):
    """HTTP alternatifi — WebSocket kullanamayan istemciler için."""
    user_settings = await get_user_settings(user.id, db)
    provider_name = user_settings.get("ai_provider", "claude")
    provider_config = await get_provider_config(user.id, db)
    
    agent = AgentRouter(provider_name, provider_config, db)
    result = await agent.process_message(
        user_message=body["message"],
        project_id=project_id,
        user_id=str(user.id),
    )
    return result
```

### 4.3 Belge Yükleme

```python
# backend/app/api/documents.py
from fastapi import APIRouter, UploadFile, File, Depends
import hashlib

router = APIRouter()

@router.post("/projects/{project_id}/upload")
async def upload_document(
    project_id: str,
    files: list[UploadFile] = File(...),
    user = Depends(get_current_user),
    db = Depends(get_db),
):
    """Belge yükle → MinIO'ya kaydet → Async işleme başlat."""
    results = []
    
    for file in files:
        content = await file.read()
        
        # Duplicate check
        file_hash = hashlib.sha256(content).hexdigest()
        existing = await check_duplicate(file_hash, project_id, db)
        if existing:
            results.append({
                "file": file.filename,
                "status": "duplicate",
                "existing_id": str(existing.id),
            })
            continue
        
        # MinIO'ya yükle
        storage_path = await upload_to_storage(
            content=content,
            filename=file.filename,
            project_id=project_id,
        )
        
        # DB'ye kaydet
        doc = Document(
            project_id=project_id,
            file_path=storage_path,
            file_name=file.filename,
            file_type=file.content_type,
            file_hash=file_hash,
            status="uploaded",
            uploaded_by=user.id,
        )
        db.add(doc)
        await db.commit()
        
        # Async işleme başlat
        from app.workers.extraction_task import process_document
        process_document.delay(str(doc.id))
        
        results.append({
            "file": file.filename,
            "status": "processing",
            "document_id": str(doc.id),
        })
    
    return {"uploaded": results}
```

### 4.4 AI Provider Ayarları

```python
# backend/app/api/settings.py
from fastapi import APIRouter, Depends

router = APIRouter()

@router.get("/ai-providers")
async def list_providers():
    """Kullanılabilir AI provider listesi."""
    return {
        "providers": [
            {
                "id": "claude",
                "name": "Anthropic Claude",
                "models": ["claude-sonnet-4-20250514"],
                "supports_vision": True,
                "supports_tools": True,
            },
            {
                "id": "openai",
                "name": "OpenAI",
                "models": ["gpt-4o", "gpt-4o-mini"],
                "supports_vision": True,
                "supports_tools": True,
            },
            {
                "id": "gemini",
                "name": "Google Gemini",
                "models": ["gemini-2.5-pro", "gemini-2.5-flash"],
                "supports_vision": True,
                "supports_tools": True,
            },
            {
                "id": "qwen",
                "name": "Alibaba Qwen",
                "models": ["qwen-vl-max"],
                "supports_vision": True,
                "supports_tools": False,
            },
            {
                "id": "ollama",
                "name": "Ollama (Lokal)",
                "models": ["llava", "mistral"],
                "supports_vision": True,
                "supports_tools": False,
            },
        ]
    }

@router.put("/ai-provider")
async def set_provider(
    body: dict,
    user = Depends(get_current_user),
    db = Depends(get_db),
):
    """Kullanıcının AI provider tercihini kaydet."""
    settings = await get_or_create_user_settings(user.id, db)
    settings.ai_provider = body["provider"]
    settings.ai_api_key = encrypt(body.get("api_key", ""))  # Şifreli sakla
    await db.commit()
    return {"status": "ok", "provider": body["provider"]}
```

---

## BÖLÜM 5: FRONTEND

### 5.1 AI Chat Paneli (Ana Kontrol)

```tsx
// frontend/src/components/AgentChat.tsx

/*
  Bu panel her sayfanın sağ tarafında sabit durur.
  Kullanıcı buradan AI'a komut yazar.
  
  Örnek komutlar:
  - "Bu makbuzdaki tutarı 2000 yap"
  - "Toplam ne kadar harcama var?"
  - "Form 9'u doldur"
  - "Excel oluştur"
  - "Onaylanmamış belgeleri listele"
  - "Yeni bir tablo oluştur: Ad, Soyad, Tutar, Tarih"
*/

import { useState, useRef, useEffect } from 'react'

interface Message {
  role: 'user' | 'assistant' | 'system'
  content: string
  toolResults?: any[]
  timestamp: Date
}

export function AgentChat({ projectId }: { projectId: string }) {
  const [messages, setMessages] = useState<Message[]>([])
  const [input, setInput] = useState('')
  const [isThinking, setIsThinking] = useState(false)
  const ws = useRef<WebSocket | null>(null)
  const bottomRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    // WebSocket bağlantısı
    const token = localStorage.getItem('token')
    ws.current = new WebSocket(
      `ws://localhost:8000/api/agent/ws/${projectId}?token=${token}`
    )

    ws.current.onmessage = (event) => {
      const data = JSON.parse(event.data)

      if (data.type === 'thinking') {
        setIsThinking(true)
        return
      }

      setIsThinking(false)
      setMessages(prev => [...prev, {
        role: 'assistant',
        content: data.message,
        toolResults: data.tool_results,
        timestamp: new Date(),
      }])
    }

    return () => ws.current?.close()
  }, [projectId])

  const sendMessage = () => {
    if (!input.trim() || !ws.current) return

    setMessages(prev => [...prev, {
      role: 'user',
      content: input,
      timestamp: new Date(),
    }])

    ws.current.send(JSON.stringify({ message: input }))
    setInput('')
  }

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  return (
    <div className="agent-chat-panel">
      <div className="chat-header">
        <h3>🤖 AI Asistan</h3>
        <ProviderSelector projectId={projectId} />
      </div>

      <div className="chat-messages">
        {messages.map((msg, i) => (
          <div key={i} className={`message ${msg.role}`}>
            <div className="message-content">{msg.content}</div>
            {msg.toolResults && (
              <div className="tool-results">
                {msg.toolResults.map((tr, j) => (
                  <ToolResultCard key={j} result={tr} />
                ))}
              </div>
            )}
          </div>
        ))}
        {isThinking && <div className="thinking">Düşünüyor...</div>}
        <div ref={bottomRef} />
      </div>

      <div className="chat-input">
        <textarea
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
              e.preventDefault()
              sendMessage()
            }
          }}
          placeholder="Komut yazın... (örn: 'Toplam tutarı hesapla')"
        />
        <button onClick={sendMessage}>Gönder</button>
      </div>

      {/* Hazır komut butonları */}
      <div className="quick-commands">
        <button onClick={() => setInput('Onaylanmamış belgeleri listele')}>
          📋 Bekleyenler
        </button>
        <button onClick={() => setInput('Excel oluştur')}>
          📊 Excel
        </button>
        <button onClick={() => setInput('Toplam tutarı hesapla')}>
          💰 Toplam
        </button>
        <button onClick={() => setInput('Rapor paketi oluştur')}>
          📦 Paket
        </button>
      </div>
    </div>
  )
}
```

### 5.2 Provider Seçici

```tsx
// frontend/src/components/ProviderSelector.tsx

export function ProviderSelector({ projectId }: { projectId: string }) {
  const [providers, setProviders] = useState([])
  const [selected, setSelected] = useState('claude')

  useEffect(() => {
    fetch('/api/settings/ai-providers')
      .then(r => r.json())
      .then(data => setProviders(data.providers))
  }, [])

  const handleChange = async (providerId: string) => {
    setSelected(providerId)
    await fetch('/api/settings/ai-provider', {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ provider: providerId }),
    })
  }

  return (
    <select value={selected} onChange={(e) => handleChange(e.target.value)}>
      {providers.map(p => (
        <option key={p.id} value={p.id}>
          {p.name} {p.supports_vision ? '👁️' : ''} {p.supports_tools ? '🔧' : ''}
        </option>
      ))}
    </select>
  )
}
```

### 5.3 Doğrulama Ekranı

```tsx
// frontend/src/pages/ExtractionReview.tsx

/*
  Sol panel: Belge önizleme (makbuz/dekont görseli)
  Sağ panel: Çıkarılan alanlar (düzenlenebilir)
  Alt panel: AI Chat
  
  Her alanın yanında:
  - Confidence badge (yeşil %80+, sarı %50-80, kırmızı %50-)
  - Düzenle butonu
  - Onayla butonu
*/

export function ExtractionReview() {
  const { projectId } = useParams()
  const [documents, setDocuments] = useState([])
  const [currentDoc, setCurrentDoc] = useState(null)
  const [fields, setFields] = useState([])

  // Belge listesini yükle
  useEffect(() => {
    fetchDocuments(projectId).then(setDocuments)
  }, [projectId])

  // Seçilen belgenin alanlarını yükle
  useEffect(() => {
    if (currentDoc) {
      fetchFields(currentDoc.id).then(setFields)
    }
  }, [currentDoc])

  const handleFieldUpdate = async (fieldId: string, newValue: string) => {
    await fetch(`/api/fields/${fieldId}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ corrected_value: newValue }),
    })
    // Alanları yenile
    fetchFields(currentDoc.id).then(setFields)
  }

  return (
    <div className="review-layout">
      {/* Belge listesi - sol sidebar */}
      <div className="doc-list-sidebar">
        <h3>Belgeler</h3>
        {documents.map(doc => (
          <div
            key={doc.id}
            className={`doc-item ${doc.status}`}
            onClick={() => setCurrentDoc(doc)}
          >
            <span>{doc.file_name}</span>
            <StatusBadge status={doc.status} />
          </div>
        ))}
      </div>

      {/* Belge önizleme - orta */}
      <div className="doc-preview">
        {currentDoc && (
          <img
            src={`/api/documents/${currentDoc.id}/preview`}
            alt="Belge önizleme"
          />
        )}
      </div>

      {/* Çıkarılan alanlar - sağ */}
      <div className="fields-panel">
        <h3>Çıkarılan Veriler</h3>
        {fields.map(field => (
          <FieldRow
            key={field.id}
            field={field}
            onUpdate={(val) => handleFieldUpdate(field.id, val)}
          />
        ))}
        <div className="actions">
          <button className="btn-approve-all">Tümünü Onayla ✅</button>
          <button className="btn-flag">İncelemeye Al ⚠️</button>
        </div>
      </div>

      {/* AI Chat - alt */}
      <AgentChat projectId={projectId} />
    </div>
  )
}

function FieldRow({ field, onUpdate }) {
  const [editing, setEditing] = useState(false)
  const [value, setValue] = useState(field.final_value || field.raw_value)

  const confidenceColor =
    field.confidence >= 0.80 ? 'green' :
    field.confidence >= 0.50 ? 'orange' : 'red'

  return (
    <div className={`field-row ${field.needs_review ? 'needs-review' : ''}`}>
      <label>{FIELD_LABELS[field.field_name]}</label>
      
      {editing ? (
        <input
          value={value}
          onChange={(e) => setValue(e.target.value)}
          onBlur={() => { onUpdate(value); setEditing(false) }}
          autoFocus
        />
      ) : (
        <span onClick={() => setEditing(true)}>{value || '—'}</span>
      )}
      
      <span className={`confidence ${confidenceColor}`}>
        %{Math.round(field.confidence * 100)}
      </span>
      
      {field.needs_review && <span className="review-flag">⚠️</span>}
    </div>
  )
}

const FIELD_LABELS = {
  ad: 'Ad',
  soyad: 'Soyad',
  tutar: 'Tutar',
  tarih: 'Tarih',
  makbuz_no: 'Makbuz No',
  aciklama: 'Açıklama',
  iban: 'IBAN',
  referans_no: 'Referans No',
  para_birimi: 'Para Birimi',
  imza_var: 'İmza',
}
```

### 5.4 Sayfa Yapısı

```
/login                           → Giriş ekranı
/projects                        → Proje listesi
/projects/:id                    → Proje dashboard (özet)
/projects/:id/upload             → Belge yükleme (sürükle-bırak)
/projects/:id/review             → Doğrulama ekranı (yukarıdaki)
/projects/:id/data               → Excel önizleme + düzenleme
/projects/:id/templates          → Form seçme ve doldurma
/projects/:id/export             → Rapor paketi indirme
/settings                        → AI provider ayarları
/settings/api-keys               → API anahtarları (şifreli)
/admin/users                     → Kullanıcı yönetimi
/admin/templates                 → Şablon yönetimi
```

---

## BÖLÜM 6: VERİTABANI ŞEMASI

```sql
-- Önceki plana ek olarak:

-- Kullanıcı ayarları (AI provider tercihi)
CREATE TABLE user_settings (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID UNIQUE REFERENCES users(id),
    ai_provider VARCHAR(50) DEFAULT 'claude',
    ai_model VARCHAR(100),
    encrypted_api_key TEXT,              -- AES-256 ile şifreli
    settings_json JSONB DEFAULT '{}',    -- Diğer tercihler
    updated_at TIMESTAMPTZ DEFAULT now()
);

-- Agent konuşma geçmişi
CREATE TABLE agent_conversations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID REFERENCES projects(id),
    user_id UUID REFERENCES users(id),
    role VARCHAR(20) NOT NULL,           -- user, assistant, system
    content TEXT NOT NULL,
    tool_calls JSONB,                    -- Çağrılan tool'lar
    tool_results JSONB,                  -- Tool sonuçları
    provider VARCHAR(50),                -- Hangi AI kullanıldı
    created_at TIMESTAMPTZ DEFAULT now()
);

-- Özel tablolar (agent'ın oluşturduğu)
CREATE TABLE custom_tables (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id UUID REFERENCES projects(id),
    table_name VARCHAR(255) NOT NULL,
    columns_def JSONB NOT NULL,          -- [{"name": "Ad", "type": "text"}, ...]
    data JSONB DEFAULT '[]',             -- Satır verileri
    created_by UUID REFERENCES users(id),
    created_at TIMESTAMPTZ DEFAULT now(),
    updated_at TIMESTAMPTZ DEFAULT now()
);
```

---

## BÖLÜM 7: KURULUM ADIM ADIM

### 7.1 Ön Gereksinimler
```
- Python 3.11+
- Node.js 20+
- Docker & Docker Compose
- Git
```

### 7.2 Kurulum

```bash
# 1. Repo'yu klonla
git clone <repo-url>
cd project-reporter

# 2. Ortam değişkenleri
cp .env.example .env
# .env'yi düzenle: API anahtarları, DB bilgileri

# 3. Docker servislerini başlat (DB, Redis, MinIO)
docker-compose up -d db redis minio

# 4. Backend
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
alembic upgrade head          # DB migration
uvicorn app.main:app --reload # Geliştirme sunucusu

# 5. Celery worker (ayrı terminal)
cd backend
celery -A app.workers.celery_app worker -l info

# 6. Frontend (ayrı terminal)
cd frontend
npm install
npm run dev

# 7. MinIO bucket oluştur
mc alias set local http://localhost:9000 minioadmin minioadmin
mc mb local/project-documents
```

### 7.3 .env.example

```env
# === Veritabanı ===
DATABASE_URL=postgresql+asyncpg://user:pass@localhost:5432/project_reporter

# === Redis ===
REDIS_URL=redis://localhost:6379/0

# === MinIO ===
MINIO_ENDPOINT=localhost:9000
MINIO_ACCESS_KEY=minioadmin
MINIO_SECRET_KEY=minioadmin
MINIO_BUCKET=project-documents

# === AI Provider API Anahtarları ===
# En az birini doldur
ANTHROPIC_API_KEY=sk-ant-...
OPENAI_API_KEY=sk-...
GEMINI_API_KEY=AI...
QWEN_API_KEY=sk-...
OLLAMA_URL=http://localhost:11434

# === JWT ===
JWT_SECRET=rastgele-uzun-bir-anahtar-buraya
JWT_ALGORITHM=HS256
JWT_EXPIRE_MINUTES=480

# === Uygulama ===
APP_ENV=development
CONFIDENCE_THRESHOLD=0.80
MAX_UPLOAD_MB=25
ENCRYPTION_KEY=32-byte-aes-key-buraya

# === Frontend ===
VITE_API_URL=http://localhost:8000
VITE_WS_URL=ws://localhost:8000
```

---

## BÖLÜM 8: KULLANICI SENARYOLARI

### Senaryo 1: Makbuz Yükleme ve Veri Çıkarma
```
1. Kullanıcı /projects/xxx/upload sayfasına gider
2. 10 adet el yazısı makbuz fotoğrafı sürükle-bırak ile yükler
3. Sistem her makbuzu async olarak işler:
   - Görsel ön işleme (eğrilik, gürültü düzeltme)
   - Claude/GPT/Gemini Vision ile alan çıkarma
   - Confidence score hesaplama
4. İşlem bitince kullanıcıya bildirim gelir
5. /projects/xxx/review sayfasında her belgeyi inceler
6. Düşük confidence alanları düzeltir
7. "Tümünü Onayla" der
```

### Senaryo 2: AI ile Veri Düzenleme
```
Kullanıcı chat paneline yazar:
> "3 numaralı makbuzdaki tutarı 2.500 olarak düzelt"

Agent:
- update_field tool'unu çağırır
- document_id: 3. belge, field_name: tutar, new_value: 2500
- Audit log yazar
- "3 numaralı makbuzdaki tutar 1.800'den 2.500'e güncellendi ✅" döndürür
```

### Senaryo 3: Excel + Form + Paket
```
Kullanıcı chat paneline yazar:
> "Excel oluştur ve Form 9'u doldur, sonra paketi hazırla"

Agent sırayla:
1. generate_excel → Excel oluşturur
2. fill_template → Form 9'u proje verileriyle doldurur
3. create_export_package → Hepsini zip'ler
4. "Rapor paketi hazır! İndirmek için tıklayın: [link]" döndürür
```

### Senaryo 4: Sorgulama
```
Kullanıcı: "Kaç belge onay bekliyor ve toplam tutar ne?"

Agent:
- query_project_data çağırır (onay_durumu)
- query_project_data çağırır (toplam_tutar)
- "12 belgeden 8'i onaylandı, 4'ü bekliyor. Toplam onaylı tutar: 45.320,00 TL" döndürür
```

---

## BÖLÜM 9: GELİŞTİRME SIRASI (SPRINT PLANI)

### Sprint 1 (Hafta 1-2): Temel İskelet
```
□ Proje yapısını oluştur (klasörler, Docker)
□ PostgreSQL şeması + Alembic migration
□ FastAPI boilerplate (main.py, config, database)
□ JWT auth sistemi (login, register, RBAC)
□ MinIO bağlantısı + dosya yükleme
□ React Vite projesi + routing
□ Login sayfası
□ Proje CRUD (liste, oluştur, düzenle)
```

### Sprint 2 (Hafta 3-4): AI Provider + Vision Çıkarım
```
□ Provider Manager (Claude, OpenAI, Gemini, Qwen, Ollama)
□ Görsel ön işleme (OpenCV)
□ Belge sınıflandırma (makbuz/dekont/fatura)
□ Makbuz alanları çıkarma (vision prompt)
□ Dekont alanları çıkarma
□ Confidence scoring
□ Celery async processing
□ Provider ayarları sayfası
□ API key şifreli saklama
```

### Sprint 3 (Hafta 5-6): Doğrulama Ekranı
```
□ Belge önizleme paneli
□ Alan düzenleme formu
□ Confidence badge
□ Onayla / düzelt / incelemeye al
□ Doğrulama kuralları (tutar, tarih, isim)
□ Duplicate detection
□ Audit log kayıtları
```

### Sprint 4 (Hafta 7-8): AI Agent + Chat
```
□ Tool tanımları
□ Agent Router (prompt → tool çağrısı)
□ Tool Executor (iş mantığı)
□ WebSocket bağlantısı
□ Chat paneli (frontend)
□ Hazır komut butonları
□ Agent konuşma geçmişi
□ Hata yönetimi (tool başarısız olursa)
```

### Sprint 5 (Hafta 9-10): Raporlama
```
□ Excel üretim modülü (openpyxl)
□ Şablon yükleme
□ Placeholder keşfi
□ DOCX şablon doldurma
□ PDF form doldurma
□ Zip paketleme
□ İndirme endpoint'leri
□ Export sayfası
```

### Sprint 6 (Hafta 11-12): Cilalama
```
□ Hata yönetimi iyileştirme
□ Testler (unit + integration)
□ Performans optimizasyonu
□ Responsive tasarım
□ Türkçe i18n
□ Deployment (Docker production)
□ Kullanıcı dokümantasyonu
```

---

## BÖLÜM 10: requirements.txt

```
# Backend
fastapi==0.115.0
uvicorn[standard]==0.30.0
sqlalchemy[asyncio]==2.0.35
asyncpg==0.30.0
alembic==1.13.0
pydantic==2.9.0
python-jose[cryptography]==3.3.0
passlib[bcrypt]==1.7.4
python-multipart==0.0.12
celery==5.4.0
redis==5.2.0
minio==7.2.0
httpx==0.27.0
openpyxl==3.1.5
python-docx==1.1.2
pypdf==4.3.0
reportlab==4.2.0
opencv-python-headless==4.10.0
Pillow==10.4.0
pytesseract==0.3.13
pdfplumber==0.11.0
websockets==13.0
cryptography==43.0.0  # API key şifreleme
```

```
# Frontend package.json (dependencies)
react: ^18.3
react-dom: ^18.3
react-router-dom: ^6.26
typescript: ^5.5
@tanstack/react-query: ^5.56
axios: ^1.7
lucide-react: ^0.445
tailwindcss: ^3.4
```
