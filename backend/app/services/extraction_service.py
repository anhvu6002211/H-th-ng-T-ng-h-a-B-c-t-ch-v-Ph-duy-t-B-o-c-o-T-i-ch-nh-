"""Gemini LLM extraction service — converts Markdown to structured JSON."""
import json
import logging
import re

import google.generativeai as genai

from app.config import settings

logger = logging.getLogger(__name__)

# Configure Gemini
genai.configure(api_key=settings.GEMINI_API_KEY)

EXTRACTION_PROMPT = """Bạn là chuyên gia trích xuất dữ liệu tài chính Việt Nam.
Đọc tài liệu sau và trả về **chỉ JSON**, không giải thích thêm.

Trả về JSON theo đúng schema sau:
{{
    "document_type": "quotation" hoặc "invoice" hoặc "unknown",
    "company_name": "Tên công ty (nếu có)",
    "tax_code": "Mã số thuế (10-13 số, nếu có)",
    "document_number": "Số hóa đơn/báo giá (nếu có)",
    "date": "YYYY-MM-DD (nếu có)",
    "total_amount": 0,
    "vat_rate": 0,
    "vat_amount": 0,
    "grand_total": 0,
    "currency": "VND",
    "buyer_name": "Tên người mua/công ty mua (nếu có)",
    "buyer_tax_code": "MST người mua (nếu có)",
    "payment_method": "Tiền mặt/Chuyển khoản/...",
    "line_items": [
        {{
            "no": 1,
            "description": "Mô tả sản phẩm/dịch vụ",
            "unit": "Cái/Bộ/...",
            "quantity": 0,
            "unit_price": 0,
            "amount": 0
        }}
    ],
    "notes": "Ghi chú đặc biệt (nếu có)",
    "confidence_score": 0.0
}}

Quy tắc:
- Nếu không tìm thấy trường nào, để giá trị null
- confidence_score từ 0.0 đến 1.0, đánh giá độ tin cậy của kết quả trích xuất
- Số tiền sử dụng đơn vị VND (không có dấu chấm phân cách)
- Ngày tháng định dạng YYYY-MM-DD

--- TÀI LIỆU ---
{markdown}
"""


def extract_with_gemini(markdown: str) -> dict:
    """
    Send markdown content to Gemini Flash and extract structured financial data.

    Args:
        markdown: Docling-extracted markdown from the PDF

    Returns:
        dict: Extracted financial data matching the schema above
    """
    try:
        model = genai.GenerativeModel("gemini-2.5-flash-preview-04-17")

        prompt = EXTRACTION_PROMPT.format(markdown=markdown[:15000])  # Limit context

        response = model.generate_content(
            prompt,
            generation_config=genai.types.GenerationConfig(
                temperature=0.1,     # Low temperature for factual extraction
                max_output_tokens=4096,
            ),
        )

        # Parse JSON from response
        text = response.text.strip()

        # Handle markdown code blocks in response
        if text.startswith("```"):
            text = re.sub(r"^```(?:json)?\n?", "", text)
            text = re.sub(r"\n?```$", "", text)

        data = json.loads(text)
        logger.info(f"✅ Gemini extraction successful. Type: {data.get('document_type')}, "
                     f"Confidence: {data.get('confidence_score')}")
        return data

    except json.JSONDecodeError as e:
        logger.error(f"❌ Gemini returned invalid JSON: {e}")
        logger.error(f"Raw response: {text[:500]}")
        return {
            "document_type": "unknown",
            "confidence_score": 0.0,
            "error": f"LLM returned invalid JSON: {str(e)}",
            "raw_response": text[:500],
        }

    except Exception as e:
        logger.error(f"❌ Gemini API error: {e}")
        return {
            "document_type": "unknown",
            "confidence_score": 0.0,
            "error": f"LLM API error: {str(e)}",
        }
