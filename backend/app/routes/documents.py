"""Document upload — stores file + extracts text for KYC review.

Demo uses PyMuPDF; in prod we'd swap in Docling / Unstructured / OCR for image-only PDFs.
"""

from __future__ import annotations

import uuid
from pathlib import Path

import fitz  # pymupdf
from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from pydantic import BaseModel
from sqlmodel import select

from app.config import get_settings
from app.db import session_scope
from app.models import Document
from blueprint.audit import audit_log

router = APIRouter(prefix="/api/documents", tags=["documents"])


class DocumentView(BaseModel):
    id: int
    case_id: str
    kind: str
    filename: str
    has_text: bool
    uploaded_at: str

    @classmethod
    def from_orm_(cls, d: Document) -> "DocumentView":
        return cls(
            id=d.id or 0,
            case_id=d.case_id,
            kind=d.kind,
            filename=d.filename,
            has_text=bool(d.extracted_text),
            uploaded_at=d.uploaded_at.isoformat(),
        )


@router.post("", response_model=DocumentView, status_code=201)
async def upload(
    case_id: str = Form(...),
    kind: str = Form(...),
    file: UploadFile = File(...),
) -> DocumentView:
    settings = get_settings()
    case_dir: Path = settings.uploads_dir / case_id
    case_dir.mkdir(parents=True, exist_ok=True)

    safe_name = f"{uuid.uuid4().hex[:8]}-{file.filename}"
    target = case_dir / safe_name
    contents = await file.read()
    target.write_bytes(contents)

    extracted: str | None = None
    if target.suffix.lower() == ".pdf":
        try:
            with fitz.open(target) as doc:
                extracted = "\n\n".join(p.get_text() for p in doc)
        except Exception:  # noqa: BLE001
            extracted = None

    async with session_scope() as s:
        d = Document(
            case_id=case_id,
            kind=kind,
            filename=file.filename or safe_name,
            storage_path=str(target),
            extracted_text=extracted,
        )
        s.add(d)
        await audit_log.append(
            s,
            case_id=case_id,
            actor="analyst:upload",
            action="document.uploaded",
            payload={"kind": kind, "bytes": len(contents), "text_extracted": bool(extracted)},
        )
        await s.flush()
        return DocumentView.from_orm_(d)


@router.get("/by-case/{case_id}", response_model=list[DocumentView])
async def by_case(case_id: str) -> list[DocumentView]:
    async with session_scope() as s:
        rows = (
            await s.execute(
                select(Document).where(Document.case_id == case_id).order_by(Document.id.asc())  # type: ignore[arg-type]
            )
        ).scalars().all()
        return [DocumentView.from_orm_(d) for d in rows]


@router.get("/{doc_id}/text")
async def get_text(doc_id: int) -> dict:
    async with session_scope() as s:
        d = await s.get(Document, doc_id)
        if not d:
            raise HTTPException(404, "doc not found")
        return {"id": d.id, "kind": d.kind, "text": d.extracted_text or ""}
