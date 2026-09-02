from __future__ import annotations

from difflib import SequenceMatcher

from backend.services.retrieval_service import EmbeddingProvider


class DiffService:
    def __init__(self, embedding_provider: EmbeddingProvider):
        self.embedding_provider = embedding_provider

    def compare_sections(self, old_sections: list[str], new_sections: list[str]) -> list[dict]:
        matcher = SequenceMatcher(
            a=[self._signature(chunk) for chunk in old_sections],
            b=[self._signature(chunk) for chunk in new_sections],
            autojunk=False,
        )

        changes: list[dict] = []
        for opcode, left_start, left_end, right_start, right_end in matcher.get_opcodes():
            if opcode == "equal":
                continue

            old_slice = old_sections[left_start:left_end]
            new_slice = new_sections[right_start:right_end]
            total = max(len(old_slice), len(new_slice))

            for index in range(total):
                old_text = old_slice[index] if index < len(old_slice) else ""
                new_text = new_slice[index] if index < len(new_slice) else ""
                if not old_text.strip() and not new_text.strip():
                    continue

                similarity = self.embedding_provider.similarity(old_text, new_text)
                if similarity > 0.995 and old_text.strip() == new_text.strip():
                    continue

                changes.append(
                    {
                        "old": old_text,
                        "new": new_text,
                        "similarity_score": round(similarity, 3),
                    }
                )

        return changes

    def _signature(self, chunk: str) -> str:
        return " ".join(chunk.lower().split())

