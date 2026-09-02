from __future__ import annotations

from functools import lru_cache

from backend.database import repository
from backend.services.diff_service import DiffService
from backend.services.llm_service import LLMService
from backend.services.parser_service import ParserService
from backend.services.retrieval_service import RetrievalService, get_retrieval_service


class AnalysisService:
    def __init__(self, retrieval_service: RetrievalService):
        self.parser_service = ParserService()
        self.retrieval_service = retrieval_service
        self.diff_service = DiffService(retrieval_service.embedding_provider)
        self.llm_service = LLMService()

    def run_analysis(self, analysis_id: str) -> None:
        analysis = repository.get_analysis(analysis_id)
        if not analysis:
            return

        repository.update_analysis(analysis_id, status="processing", metadata={"stage": "loading_documents"})
        old_document = repository.get_document(analysis["old_document_id"])
        new_document = repository.get_document(analysis["new_document_id"])
        if not old_document or not new_document:
            raise ValueError("One or both documents were not found.")

        old_text = self.parser_service.parse_document(old_document["file_path"])
        new_text = self.parser_service.parse_document(new_document["file_path"])

        repository.update_analysis(analysis_id, status="processing", metadata={"stage": "splitting_sections"})
        old_sections = self.parser_service.split_into_points(old_text)
        new_sections = self.parser_service.split_into_points(new_text)

        repository.update_analysis(analysis_id, status="processing", metadata={"stage": "building_diff"})
        changes = self.diff_service.compare_sections(old_sections, new_sections)

        repository.update_analysis(analysis_id, status="processing", metadata={"stage": "running_ai_analysis"})
        enriched_changes: list[dict] = []
        for change in changes:
            reference_text = change["new"] or change["old"]
            retrieved = self.retrieval_service.find_relevant_laws(reference_text)
            llm_result = self.llm_service.analyze_change(
                old_text=change["old"],
                new_text=change["new"],
                laws=retrieved,
            )

            enriched_changes.append(
                {
                    "old": change["old"],
                    "new": change["new"],
                    "risk": llm_result["risk"],
                    "law": llm_result["law_article"],
                    "explanation": llm_result["explanation"],
                    "conflict": llm_result["conflict"],
                    "similarity_score": change["similarity_score"],
                    "law_matches": retrieved[0]["law_matches"] if retrieved else [],
                }
            )

        metadata = {
            "stage": "completed",
            "old_sections": len(old_sections),
            "new_sections": len(new_sections),
            "changes_found": len(enriched_changes),
            "embedding_mode": self.retrieval_service.embedding_provider.mode,
            "llm_mode": "openai" if self.llm_service.client else "heuristic",
        }
        repository.replace_changes(analysis_id, enriched_changes)
        repository.update_analysis(
            analysis_id,
            status="completed",
            result=enriched_changes,
            metadata=metadata,
            error=None,
        )


@lru_cache(maxsize=1)
def get_analysis_service() -> AnalysisService:
    return AnalysisService(get_retrieval_service())


def run_analysis_job(analysis_id: str) -> None:
    try:
        get_analysis_service().run_analysis(analysis_id)
    except Exception as exc:
        repository.update_analysis(
            analysis_id,
            status="failed",
            error=str(exc),
            metadata={"stage": "failed"},
        )
