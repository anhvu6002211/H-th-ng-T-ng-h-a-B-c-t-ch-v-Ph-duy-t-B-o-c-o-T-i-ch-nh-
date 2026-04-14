"""Approval Rules Engine — evaluates extracted data and decides approval status."""
import logging
import re

logger = logging.getLogger(__name__)


def _is_valid_tax_code(tax_code: str | None) -> bool:
    """Validate Vietnamese tax code format (10 or 13 digits)."""
    if not tax_code:
        return False
    return bool(re.match(r"^\d{10}(\d{3})?$", tax_code.strip()))


# ── Rule Definitions ──────────────────────────────────────
# Rules are evaluated in priority order (highest priority wins).
# Each rule returns a dict with: status, reason, flag

RULES = [
    {
        "name": "critical_value",
        "priority": 10,
        "condition": lambda d: (d.get("grand_total") or d.get("total_amount") or 0) > 500_000_000,
        "result": {
            "status": "PENDING_DIRECTOR",
            "reason": "Giá trị cực cao (>500 triệu VND) — cần Giám đốc phê duyệt",
            "flag": "CRITICAL_VALUE",
        },
    },
    {
        "name": "high_value",
        "priority": 8,
        "condition": lambda d: (d.get("grand_total") or d.get("total_amount") or 0) > 100_000_000,
        "result": {
            "status": "PENDING_MANAGER",
            "reason": "Giá trị cao (>100 triệu VND) — cần Trưởng phòng phê duyệt",
            "flag": "HIGH_VALUE",
        },
    },
    {
        "name": "very_low_confidence",
        "priority": 7,
        "condition": lambda d: (d.get("confidence_score") or 0) < 0.5,
        "result": {
            "status": "NEEDS_REVIEW",
            "reason": "Độ tin cậy rất thấp (<50%) — cần kiểm tra thủ công toàn bộ",
            "flag": "VERY_LOW_CONFIDENCE",
        },
    },
    {
        "name": "low_confidence",
        "priority": 5,
        "condition": lambda d: (d.get("confidence_score") or 0) < 0.7,
        "result": {
            "status": "NEEDS_REVIEW",
            "reason": "Độ tin cậy thấp (<70%) — cần kiểm tra một số trường",
            "flag": "LOW_CONFIDENCE",
        },
    },
    {
        "name": "missing_tax_code",
        "priority": 4,
        "condition": lambda d: not _is_valid_tax_code(d.get("tax_code")),
        "result": {
            "status": "NEEDS_REVIEW",
            "reason": "Thiếu hoặc sai định dạng Mã số thuế",
            "flag": "MISSING_TAX_CODE",
        },
    },
    {
        "name": "missing_total",
        "priority": 3,
        "condition": lambda d: not d.get("grand_total") and not d.get("total_amount"),
        "result": {
            "status": "NEEDS_REVIEW",
            "reason": "Không tìm thấy tổng giá trị",
            "flag": "MISSING_TOTAL",
        },
    },
    {
        "name": "unknown_type",
        "priority": 2,
        "condition": lambda d: d.get("document_type") == "unknown",
        "result": {
            "status": "NEEDS_REVIEW",
            "reason": "Không xác định được loại tài liệu",
            "flag": "UNKNOWN_TYPE",
        },
    },
]


def evaluate_rules(extracted_data: dict) -> dict:
    """
    Evaluate all rules against extracted data.
    Returns the result of the highest-priority matching rule,
    or AUTO_APPROVED if no rules match.
    """
    if not extracted_data:
        return {
            "status": "NEEDS_REVIEW",
            "reason": "Không có dữ liệu trích xuất",
            "flag": "NO_DATA",
        }

    matched_rules = []
    for rule in RULES:
        try:
            if rule["condition"](extracted_data):
                matched_rules.append(rule)
                logger.info(f"⚠️ Rule matched: {rule['name']}")
        except Exception as e:
            logger.warning(f"Rule '{rule['name']}' evaluation error: {e}")

    if not matched_rules:
        logger.info("✅ All rules passed — auto-approved")
        return {
            "status": "AUTO_APPROVED",
            "reason": "Đạt tất cả tiêu chí — tự động phê duyệt",
            "flag": "OK",
        }

    # Return the highest priority rule
    highest = max(matched_rules, key=lambda r: r["priority"])
    logger.info(f"🔴 Highest priority rule: {highest['name']} (priority={highest['priority']})")

    return {
        **highest["result"],
        "matched_rules": [r["name"] for r in matched_rules],
    }
