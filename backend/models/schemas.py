from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class DocumentUploadResponse(BaseModel):
    document_id: str
    filename: str


class CompareRequest(BaseModel):
    old_document_id: str
    new_document_id: str


class CompareResponse(BaseModel):
    analysis_id: str
    status: str


class LawMatch(BaseModel):
    law_name: str
    article: str
    text: str
    score: float


class ChangeResult(BaseModel):
    old: str
    new: str
    risk: str
    law: str
    explanation: str
    conflict: bool = False
    similarity_score: float | None = None
    law_matches: list[LawMatch] = Field(default_factory=list)


class AnalysisResponse(BaseModel):
    id: str
    status: str
    old_document_id: str
    new_document_id: str
    changes: list[ChangeResult] = Field(default_factory=list)
    error: str | None = None
    created_at: str
    updated_at: str
    metadata: dict[str, Any] = Field(default_factory=dict)

