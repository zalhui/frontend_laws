from __future__ import annotations

import re
from pathlib import Path

import pdfplumber
from docx import Document


class ParserService:
    section_pattern = re.compile(
        r"(?m)(?=^(?:Статья\s+\d+[.\d]*\.?|Раздел\s+[IVXLC\d]+\.?|Глава\s+\d+[.\d]*\.?|"
        r"Пункт\s+\d+[.\d]*\.?|\d+(?:\.\d+)*[.)]))"
    )

    def parse_document(self, file_path: str) -> str:
        path = Path(file_path)
        suffix = path.suffix.lower()

        if suffix == ".pdf":
            return self._parse_pdf(path)
        if suffix == ".docx":
            return self._parse_docx(path)

        raise ValueError(f"Unsupported file type: {suffix}")

    def split_into_points(self, text: str) -> list[str]:
        cleaned = self._clean_text(text)
        if not cleaned:
            return []

        sections = [chunk.strip() for chunk in self.section_pattern.split(cleaned) if chunk.strip()]
        if len(sections) > 1:
            return sections

        paragraphs = [chunk.strip() for chunk in re.split(r"\n{2,}", cleaned) if chunk.strip()]
        if len(paragraphs) > 1:
            return paragraphs

        lines = [line.strip() for line in cleaned.splitlines() if line.strip()]
        return lines or [cleaned]

    def _parse_pdf(self, path: Path) -> str:
        pages: list[str] = []
        with pdfplumber.open(path) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text() or ""
                if page_text.strip():
                    pages.append(page_text)
        return self._clean_text("\n".join(pages))

    def _parse_docx(self, path: Path) -> str:
        document = Document(path)
        paragraphs = [paragraph.text for paragraph in document.paragraphs if paragraph.text.strip()]
        return self._clean_text("\n".join(paragraphs))

    def _clean_text(self, text: str) -> str:
        normalized = text.replace("\r\n", "\n").replace("\r", "\n")
        normalized = re.sub(r"[ \t]+", " ", normalized)
        normalized = re.sub(r"\n{3,}", "\n\n", normalized)
        return normalized.strip()

