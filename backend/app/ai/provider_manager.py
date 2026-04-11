"""
Çoklu AI Provider Manager.
Her AI provider için tek bir arayüz sağlar.
Kullanıcı hangi provider'ı seçtiyse, sistem o provider'a yönlendirir.
"""

from abc import ABC, abstractmethod
import httpx
import json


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
        # System mesajını ayır (Claude formatı)
        system_text = ""
        filtered_messages = []
        for msg in messages:
            if msg["role"] == "system":
                system_text += msg["content"] + "\n"
            else:
                filtered_messages.append(msg)

        payload = {
            "model": self.model,
            "max_tokens": 4096,
            "messages": filtered_messages,
        }
        if system_text:
            payload["system"] = system_text.strip()
        if tools:
            payload["tools"] = tools

        async with httpx.AsyncClient() as client:
            resp = await client.post(
                self.base_url,
                headers={
                    "x-api-key": self.api_key or "missing-key",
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
                headers={
                    "Authorization": f"Bearer {self.api_key or 'missing-key'}",
                    "Content-Type": "application/json",
                },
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
            if msg["role"] == "system":
                continue  # Gemini system mesajını farklı ele alır
            role = "user" if msg["role"] == "user" else "model"
            if isinstance(msg["content"], str):
                contents.append({"role": role, "parts": [{"text": msg["content"]}]})
            else:
                parts = []
                for block in msg["content"]:
                    if isinstance(block, dict):
                        if block.get("type") == "text":
                            parts.append({"text": block["text"]})
                        elif block.get("type") == "image":
                            parts.append({"inline_data": {
                                "mime_type": "image/jpeg",
                                "data": block["source"]["data"]
                            }})
                if parts:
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
        self.base_url = "https://dashscope-intl.aliyuncs.com/compatible-mode/v1/chat/completions"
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
        # Ollama formatına dönüştür
        ollama_messages = []
        for msg in messages:
            if isinstance(msg.get("content"), str):
                ollama_messages.append({"role": msg["role"], "content": msg["content"]})
            elif isinstance(msg.get("content"), list):
                text_parts = [b["text"] for b in msg["content"] if isinstance(b, dict) and b.get("type") == "text"]
                ollama_messages.append({"role": msg["role"], "content": " ".join(text_parts)})

        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{self.base_url}/api/chat",
                json={"model": self.model, "messages": ollama_messages, "stream": False},
                timeout=300,
            )
            return resp.json()

    async def vision(self, image_b64, prompt):
        return await self.chat([{
            "role": "user",
            "content": prompt,
            "images": [image_b64],
        }])


class MockProvider(AIProvider):
    """Testler için simüle edilmiş AI provider."""
    async def chat(self, messages, tools=None):
        if tools:
            # Her zaman ilk tool'u çalıştıran bir mock yanıt döndür
            tool = tools[0]
            return {
                "choices": [{
                    "message": {
                        "content": None,
                        "tool_calls": [{
                            "function": {
                                "name": tool["name"],
                                "arguments": json.dumps({"description": "Mock analiz sonucu", "amount": 100.0, "currency": "TL"})
                            }
                        }]
                    }
                }]
            }
        return {"choices": [{"message": {"content": "Bu bir mock AI yanıtıdır. Sistem başarıyla çalışıyor."}}]}

    async def vision(self, image_b64, prompt):
        return {
            "choices": [{
                "message": {
                    "content": json.dumps({
                        "items": [
                            {"description": "Mock Ürün 1", "amount": 120.50},
                            {"description": "Mock Ürün 2", "amount": 25.00}
                        ],
                        "total": 145.50,
                        "date": "2024-04-11",
                        "merchant": "Mock Market"
                    })
                }
            }]
        }


# --- FABRİKA ---

PROVIDERS = {
    "claude": ClaudeProvider,
    "openai": OpenAIProvider,
    "gemini": GeminiProvider,
    "qwen": QwenProvider,
    "ollama": OllamaProvider,
    "mock": MockProvider,
}


def get_provider(provider_name: str, config: dict) -> AIProvider:
    """Ayarlara göre doğru provider'ı döndür."""
    cls = PROVIDERS.get(provider_name)
    if not cls:
        raise ValueError(f"Bilinmeyen provider: {provider_name}")

    if provider_name == "ollama":
        return cls(base_url=config.get("ollama_url", "http://localhost:11434"))
    return cls(api_key=config.get(f"{provider_name}_api_key", ""))
