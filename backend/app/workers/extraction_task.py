"""Extraction task — the core Celery task that runs the Docling + Gemini pipeline."""
import json
import logging
import traceback

from celery import Task
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.config import settings
from app.workers.celery_app import celery_app

logger = logging.getLogger(__name__)

# ── Sync DB session for Celery (Celery doesn't support async) ─
sync_engine = create_engine(settings.DATABASE_URL_SYNC)
SyncSession = sessionmaker(bind=sync_engine)


class DoclingTask(Task):
    """
    Custom Task base that lazily loads the Docling converter once
    and reuses it across tasks to avoid re-loading the model every time.
    """
    _converter = None

    @property
    def converter(self):
        if self._converter is None:
            logger.info("🔄 Loading Docling DocumentConverter (first time)...")
            from docling.document_converter import DocumentConverter
            from docling.datamodel.pipeline_options import PdfPipelineOptions

            pipeline_options = PdfPipelineOptions()
            pipeline_options.do_ocr = True
            pipeline_options.do_table_structure = True

            self._converter = DocumentConverter()
            logger.info("✅ Docling DocumentConverter loaded successfully")
        return self._converter


@celery_app.task(
    base=DoclingTask,
    bind=True,
    name="extract_document",
    max_retries=2,
    default_retry_delay=30,
)
def extract_document(self, document_id: int, file_path: str):
    """
    Main extraction pipeline:
    1. Docling: PDF → Markdown
    2. Gemini LLM: Markdown → Structured JSON
    3. Rules Engine: Auto-evaluate approval
    4. Save results to DB
    """
    from app.models.document import Document, DocumentStatus
    from app.models.approval import Approval, ApprovalAction
    from app.rules.engine import evaluate_rules

    session = SyncSession()

    try:
        doc = session.query(Document).get(document_id)
        if not doc:
            logger.error(f"Document {document_id} not found")
            return {"error": "Document not found"}

        # ── Step 1: Docling Parse ─────────────────────────
        self.update_state(
            state="PROGRESS",
            meta={"step": "parsing", "progress": 10, "message": "Đang phân tích PDF..."}
        )

        logger.info(f"📄 Step 1: Parsing document {document_id} with Docling...")
        result = self.converter.convert(file_path)
        markdown = result.document.export_to_markdown()

        doc.raw_markdown = markdown
        doc.page_count = len(result.document.pages) if hasattr(result.document, 'pages') else 0
        session.commit()

        self.update_state(
            state="PROGRESS",
            meta={"step": "parsing", "progress": 40, "message": "Phân tích PDF hoàn tất"}
        )

        # ── Step 2: Gemini LLM Extract ────────────────────
        self.update_state(
            state="PROGRESS",
            meta={"step": "extracting", "progress": 50, "message": "Đang trích xuất dữ liệu bằng AI..."}
        )

        logger.info(f"🤖 Step 2: Extracting data with Gemini LLM...")
        from app.services.extraction_service import extract_with_gemini
        extracted_data = extract_with_gemini(markdown)

        doc.extracted_data = extracted_data
        doc.document_type = extracted_data.get("document_type", "unknown")
        doc.confidence_score = extracted_data.get("confidence_score", 0.0)
        session.commit()

        self.update_state(
            state="PROGRESS",
            meta={"step": "extracting", "progress": 80, "message": "Trích xuất dữ liệu hoàn tất"}
        )

        # ── Step 3: Rules Engine ──────────────────────────
        self.update_state(
            state="PROGRESS",
            meta={"step": "evaluating", "progress": 90, "message": "Đang đánh giá quy tắc phê duyệt..."}
        )

        logger.info(f"⚖️ Step 3: Evaluating approval rules...")
        rule_result = evaluate_rules(extracted_data)

        # Create auto-approval record
        approval = Approval(
            document_id=document_id,
            approver_id=None,
            action=(
                ApprovalAction.AUTO_APPROVED if rule_result["status"] == "AUTO_APPROVED"
                else ApprovalAction.AUTO_FLAGGED
            ),
            comment=rule_result["reason"],
            rule_result=rule_result,
        )
        session.add(approval)

        # Update document status based on rules
        status_map = {
            "AUTO_APPROVED": DocumentStatus.APPROVED,
            "REJECTED": DocumentStatus.REJECTED,
            "NEEDS_REVIEW": DocumentStatus.PENDING_REVIEW,
            "PENDING_MANAGER": DocumentStatus.PENDING_MANAGER,
            "PENDING_DIRECTOR": DocumentStatus.PENDING_DIRECTOR,
        }
        doc.status = status_map.get(rule_result["status"], DocumentStatus.PENDING_REVIEW)
        doc.approval_flag = rule_result.get("flag")
        session.commit()

        # ── Done ──────────────────────────────────────────
        self.update_state(
            state="PROGRESS",
            meta={"step": "completed", "progress": 100, "message": "Xử lý hoàn tất!"}
        )

        logger.info(f"✅ Document {document_id} processed successfully: {rule_result['status']}")
        return {
            "document_id": document_id,
            "status": rule_result["status"],
            "confidence": extracted_data.get("confidence_score", 0),
        }

    except Exception as exc:
        logger.error(f"❌ Error processing document {document_id}: {exc}")
        logger.error(traceback.format_exc())

        # Update document status to failed
        try:
            doc = session.query(Document).get(document_id)
            if doc:
                doc.status = DocumentStatus.EXTRACTION_FAILED
                doc.processing_error = str(exc)
                session.commit()
        except Exception:
            session.rollback()

        # Retry with exponential backoff
        raise self.retry(exc=exc)

    finally:
        session.close()
