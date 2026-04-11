"""
Vision AI ile belge analizi — makbuz/dekont alanları çıkarma.
"""

import base64
from app.ai.provider_manager import AIProvider


# Makbuz çıkarım prompt'u
RECEIPT_PROMPT = """Bu bir el yazısı makbuz görüntüsüdür. Lütfen aşağıdaki alanları JSON formatında çıkar:

{
  "fields": [
    {"field_name": "ad", "value": "...", "confidence": 0.95},
    {"field_name": "soyad", "value": "...", "confidence": 0.90},
    {"field_name": "tutar", "value": "...", "confidence": 0.85},
    {"field_name": "tarih", "value": "...", "confidence": 0.80},
    {"field_name": "makbuz_no", "value": "...", "confidence": 0.90},
    {"field_name": "aciklama", "value": "...", "confidence": 0.75},
    {"field_name": "imza_var", "value": "evet/hayır", "confidence": 0.95}
  ]
}

Kurallar:
- Tutarı sayısal olarak yaz (örn: 1500.00)
- Tarihi GG.AA.YYYY formatında yaz
- Okunamayan alanlar için confidence düşük ver (0.0-1.0 arası)
- Boş alanlar için value: null yaz
- Sadece JSON döndür, başka metin ekleme
"""

# Dekont çıkarım prompt'u
BANK_STATEMENT_PROMPT = """Bu bir banka dekontudur. Lütfen aşağıdaki alanları JSON formatında çıkar:

{
  "fields": [
    {"field_name": "ad", "value": "...", "confidence": 0.95},
    {"field_name": "soyad", "value": "...", "confidence": 0.90},
    {"field_name": "tutar", "value": "...", "confidence": 0.95},
    {"field_name": "tarih", "value": "...", "confidence": 0.95},
    {"field_name": "referans_no", "value": "...", "confidence": 0.90},
    {"field_name": "iban", "value": "...", "confidence": 0.85},
    {"field_name": "aciklama", "value": "...", "confidence": 0.80},
    {"field_name": "para_birimi", "value": "TRY/USD/EUR", "confidence": 0.95}
  ]
}

Kurallar:
- Tutarı sayısal olarak yaz (örn: 2500.50)
- IBAN'ı boşluksuz yaz
- Tarihi GG.AA.YYYY formatında yaz
- Sadece JSON döndür
"""


class VisionExtractor:
    """Vision AI ile belge alanlarını çıkar."""

    async def extract(
        self,
        file_path: str,
        file_content: bytes,
        document_type: str,
        provider: AIProvider,
    ) -> list[dict]:
        """Belgeyi analiz et, alanları döndür."""

        # Görseli base64'e çevir
        image_b64 = base64.b64encode(file_content).decode("utf-8")

        # Belge tipine göre prompt seç
        if document_type == "dekont":
            prompt = BANK_STATEMENT_PROMPT
        else:
            prompt = RECEIPT_PROMPT

        # Vision API'ye gönder
        try:
            response = await provider.vision(image_b64, prompt)
            fields = self._parse_response(response)
            return fields
        except Exception as e:
            return [{
                "field_name": "error",
                "value": str(e),
                "confidence": 0.0,
            }]

    def _parse_response(self, response: dict) -> list[dict]:
        """AI yanıtından JSON alanlarını çıkar."""
        import json

        text = ""

        # Claude formatı
        if "content" in response and isinstance(response["content"], list):
            for block in response["content"]:
                if isinstance(block, dict) and block.get("type") == "text":
                    text = block["text"]
                    break

        # OpenAI formatı
        elif "choices" in response:
            try:
                text = response["choices"][0]["message"]["content"]
            except (KeyError, IndexError):
                pass

        # Gemini formatı
        elif "candidates" in response:
            try:
                text = response["candidates"][0]["content"]["parts"][0]["text"]
            except (KeyError, IndexError):
                pass

        # Ollama formatı
        elif "message" in response:
            text = response["message"].get("content", "")

        if not text:
            return []

        # JSON çıkar
        try:
            # JSON bloğunu bul
            if "```json" in text:
                text = text.split("```json")[1].split("```")[0]
            elif "```" in text:
                text = text.split("```")[1].split("```")[0]

            data = json.loads(text.strip())
            if isinstance(data, dict) and "fields" in data:
                return data["fields"]
            elif isinstance(data, list):
                return data
        except json.JSONDecodeError:
            pass

        return []


# Singleton
vision_extractor = VisionExtractor()
