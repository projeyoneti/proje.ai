"""
Ana AI Agent Router.
Kullanıcıdan gelen prompt'u alır, hangi tool'u çağıracağına karar verir,
çalıştırır, sonucu döndürür.
"""

import json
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
        self.provider_name = provider_name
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
            {"role": "system", "content": f"Aktif proje ID: {project_id}"},
            *self.conversation_history,
        ]

        try:
            response = await self.provider.chat(
                messages=messages,
                tools=AGENT_TOOLS,
            )
        except Exception as e:
            return {
                "type": "error",
                "message": f"AI provider hatası: {str(e)}",
            }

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
                try:
                    self.db.add(AuditLog(
                        user_id=user_id,
                        action=f"tool:{tool_call['name']}",
                        entity_type="agent_tool",
                        details=tool_call["params"],
                    ))
                    await self.db.commit()
                except Exception:
                    pass  # Audit log hatası ana işlemi durdurmasın

            # Tool sonuçlarını geçmişe ekle
            result_text = json.dumps(results, ensure_ascii=False, default=str)
            self.conversation_history.append({
                "role": "assistant",
                "content": result_text,
            })

            # Özet yanıt al
            try:
                summary_response = await self.provider.chat(
                    messages=[
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": user_message},
                        {"role": "assistant", "content": result_text},
                        {"role": "user", "content": "Yapılan işlemi kullanıcıya kısa ve öz Türkçe olarak özetle."},
                    ]
                )
                summary = self._extract_text(summary_response)
            except Exception:
                summary = "İşlem tamamlandı."

            return {
                "type": "tool_result",
                "message": summary,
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

    def _extract_tool_calls(self, response: dict) -> list:
        """Provider yanıtından tool çağrılarını çıkar."""
        # Claude formatı
        if "content" in response and isinstance(response["content"], list):
            calls = [
                {"name": block["name"], "params": block.get("input", {})}
                for block in response["content"]
                if isinstance(block, dict) and block.get("type") == "tool_use"
            ]
            if calls:
                return calls

        # OpenAI formatı
        if "choices" in response:
            msg = response["choices"][0].get("message", {})
            if "tool_calls" in msg:
                return [
                    {"name": tc["function"]["name"],
                     "params": json.loads(tc["function"]["arguments"])}
                    for tc in msg["tool_calls"]
                ]

        # Gemini formatı
        if "candidates" in response:
            try:
                parts = response["candidates"][0]["content"]["parts"]
                calls = []
                for part in parts:
                    if "functionCall" in part:
                        fc = part["functionCall"]
                        calls.append({"name": fc["name"], "params": fc.get("args", {})})
                if calls:
                    return calls
            except (KeyError, IndexError):
                pass

        return []

    def _extract_text(self, response: dict) -> str:
        """Provider yanıtından metin çıkar."""
        # Claude
        if "content" in response and isinstance(response["content"], list):
            texts = [
                b["text"] for b in response["content"]
                if isinstance(b, dict) and b.get("type") == "text"
            ]
            if texts:
                return " ".join(texts)

        # OpenAI
        if "choices" in response:
            try:
                return response["choices"][0]["message"]["content"] or ""
            except (KeyError, IndexError):
                pass

        # Gemini
        if "candidates" in response:
            try:
                return response["candidates"][0]["content"]["parts"][0]["text"]
            except (KeyError, IndexError):
                pass

        # Ollama
        if "message" in response:
            return response["message"].get("content", "")

        return str(response)
