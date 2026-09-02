from __future__ import annotations

from fastapi import APIRouter, BackgroundTasks, HTTPException

from backend.database import repository
from backend.models.schemas import AnalysisResponse, CompareRequest, CompareResponse
from backend.services.analysis_service import run_analysis_job


router = APIRouter(prefix="/analysis", tags=["analysis"])


@router.post("/compare", response_model=CompareResponse)
async def compare_documents(
    payload: CompareRequest,
    background_tasks: BackgroundTasks,
) -> CompareResponse:
    old_document = repository.get_document(payload.old_document_id)
    new_document = repository.get_document(payload.new_document_id)
    if not old_document or not new_document:
        raise HTTPException(status_code=404, detail="One or both document IDs were not found.")

    analysis = repository.create_analysis(
        old_document_id=payload.old_document_id,
        new_document_id=payload.new_document_id,
    )
    background_tasks.add_task(run_analysis_job, analysis["id"])
    return CompareResponse(analysis_id=analysis["id"], status=analysis["status"])


@router.get("/{analysis_id}", response_model=AnalysisResponse)
async def get_analysis_result(analysis_id: str) -> AnalysisResponse:
    analysis = repository.get_analysis(analysis_id)
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found.")

    return AnalysisResponse(
        id=analysis["id"],
        status=analysis["status"],
        old_document_id=analysis["old_document_id"],
        new_document_id=analysis["new_document_id"],
        changes=analysis["changes"],
        error=analysis["error"],
        created_at=analysis["created_at"],
        updated_at=analysis["updated_at"],
        metadata=analysis["metadata"],
    )

