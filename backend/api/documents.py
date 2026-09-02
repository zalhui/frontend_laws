from __future__ import annotations

from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, File, HTTPException, UploadFile

from backend.database import repository
from backend.database.db import UPLOAD_DIR
from backend.models.schemas import DocumentUploadResponse


router = APIRouter(prefix="/documents", tags=["documents"])

ALLOWED_EXTENSIONS = {".pdf", ".docx"}


@router.post("/upload", response_model=DocumentUploadResponse)
async def upload_document(file: UploadFile = File(...)) -> DocumentUploadResponse:
    filename = file.filename or "document"
    extension = Path(filename).suffix.lower()
    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail="Only .pdf and .docx files are supported.")

    safe_name = f"{uuid4()}{extension}"
    destination = UPLOAD_DIR / safe_name
    content = await file.read()
    destination.write_bytes(content)

    document = repository.create_document(
        filename=filename,
        file_path=str(destination),
        file_type=extension.lstrip("."),
    )
    return DocumentUploadResponse(document_id=document["id"], filename=document["filename"])

